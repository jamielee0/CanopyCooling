"""Join archived geometry to exact native centers without thermal reads.

Uses the retained historical canonical-grid builder read-only. No download or
historical mutation is performed. Missing geometry remains missing.
"""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd
from pyproj import CRS
from .inventory import ROOT, EXEC, OUT, digest


def run():
    legacy=(ROOT/'data').resolve(strict=True).parent/'src'
    sys.path.insert(0,str(legacy))
    from urban_cooling_v2.step02_l1b_geometry import build_canonical_target_grids
    from urban_cooling_v2.domains import valid_analysis_geometry
    from run_v2_step02_l1b_geometry import _target_grid_fingerprint
    source=ROOT/'data/raw/v2/hitl/g3_sampling_design/candidate_domains_7.geojson'
    doc=json.loads(source.read_text())
    geometries={f['properties']['city']:valid_analysis_geometry(f['geometry'])
                for f in doc['features'] if f['properties']['city'] in ['phoenix','atlanta']}
    vpath=ROOT/'data/raw/v2/ecostress/view_candidate_manifest_latest.csv'
    dpath=ROOT/'data/processed/v2/task1/step2_quality_screening/domain_pixel_denominators.csv'
    den=pd.read_csv(dpath);den=den[den.city.isin(geometries)]
    grids=build_canonical_target_grids(pd.read_csv(vpath),domain_geometries_wgs84=geometries,
        asset_root=ROOT/'data/raw/v2/ecostress/enrichment_assets',denominator_table=den)
    fingerprints={c:_target_grid_fingerprint(g) for c,g in grids.items()}
    inventory=pd.read_csv(OUT/'acquisition_inventory.csv')
    records=[]
    cache=ROOT/'outputs/v6_2/scientific/scale_transfer_20261124/geometry'
    cache.mkdir(parents=True,exist_ok=True)
    for r in inventory.itertuples():
        if not r.geometry_array_available:
            records.append(dict(city=r.city,orbit=r.orbit,status='MISSING_PIXEL_ARRAY',n_native_cells=r.n_cells,
                matched_native_cells=0,finite_view_cells=0,retained_at_25_deg=0,
                note='zero is number verified, not evidence that all cells fail'))
            continue
        d=pd.read_parquet(ROOT/r.native_cell_path,columns=['cell_id','tile','native_crs','native_x','native_y'])
        with np.load(ROOT/r.geometry_array_path,allow_pickle=False) as z:
            assert str(z['target_grid_sha256'])==fingerprints[r.city], 'Canonical target fingerprint mismatch'
            assert list(z['tile_names'])==sorted(grids[r.city])
            sizes=np.array([grids[r.city][tile].size for tile in sorted(grids[r.city])])
            np.testing.assert_array_equal(sizes,z['tile_sizes'])
            offsets=dict(zip(z['tile_names'],z['tile_offsets']))
            values=np.full(int(z['n_domain_pixels']),np.nan)
            values[z['valid_target_index']]=z['view_zenith_abs_deg']
        view=np.full(len(d),np.nan);mapped=np.zeros(len(d),bool)
        maxdistance=0.
        for tile,g in d.groupby('tile'):
            target=grids[r.city][tile]
            assert g.native_crs.nunique()==1 and CRS(target.crs)==CRS(g.native_crs.iloc[0])
            distance,idx=target.tree.query(g[['native_x','native_y']].to_numpy())
            exact=distance<=1e-6
            maxdistance=max(maxdistance,float(distance.max()))
            positions=g.index.to_numpy()[exact]
            view[positions]=values[offsets[tile]+idx[exact]]
            mapped[positions]=True
        valid=np.isfinite(view);keep=valid&(view<=25)
        dest=cache/f'{r.city}_{r.orbit}_native_view.npz'
        np.savez_compressed(dest,cell_id=d.cell_id.to_numpy(dtype=str),view_zenith_abs_deg=view,
                            exact_coordinate_match=mapped,keep_25_deg=keep)
        records.append(dict(city=r.city,orbit=r.orbit,status='EXACT_NATIVE_JOIN_COMPLETE' if mapped.all() else 'PARTIAL_EXACT_NATIVE_JOIN',
            n_native_cells=len(d),matched_native_cells=int(mapped.sum()),finite_view_cells=int(valid.sum()),
            retained_at_25_deg=int(keep.sum()),rejected_above_25_deg=int((valid&~keep).sum()),
            unknown_view_cells=int((~valid).sum()),maximum_nearest_coordinate_distance_m=maxdistance,
            target_grid_sha256=fingerprints[r.city],source_geometry_sha256=r.geometry_array_sha256,
            joined_path=str(dest.relative_to(ROOT)),joined_sha256=digest(dest)))
        print(f'{r.city} {r.orbit}: {mapped.sum()}/{len(d)} exact center matches; {keep.sum()} at <=25 degrees',flush=True)
    result=pd.DataFrame(records);result.to_csv(OUT/'native_geometry_audit.csv',index=False)
    joined=result.set_index(['city','orbit'])
    for i,r in inventory.iterrows():
        item=joined.loc[(r.city,r.orbit)]
        inventory.loc[i,'geometry_native_mapping_verified']=item['status']=='EXACT_NATIVE_JOIN_COMPLETE'
        inventory.loc[i,'pixel_view_filter_status']=item['status']
        inventory.loc[i,'native_cells_with_verified_view']=item['finite_view_cells']
        inventory.loc[i,'native_cells_retained_at_25_deg']=item['retained_at_25_deg'] if item['status']=='EXACT_NATIVE_JOIN_COMPLETE' else np.nan
    inventory.to_csv(OUT/'acquisition_inventory.csv',index=False)
    paths=[source,vpath,dpath,legacy/'urban_cooling_v2/step02_l1b_geometry.py',legacy/'urban_cooling_v2/step02_raster.py',
           legacy/'urban_cooling_v2/domains.py',legacy/'run_v2_step02_l1b_geometry.py']
    complete=bool(result.status.eq('EXACT_NATIVE_JOIN_COMPLETE').all() and result.finite_view_cells.eq(result.n_native_cells).all())
    (EXEC/'geometry_audit.json').write_text(json.dumps(dict(status='COMPLETE_NATIVE_GEOMETRY' if complete else 'PARTIAL_INPUT_RECOVERY',
        exact_join_acquisitions=int(result.status.eq('EXACT_NATIVE_JOIN_COMPLETE').sum()),
        missing_pixel_arrays=int(result.status.eq('MISSING_PIXEL_ARRAY').sum()),
        thermal_columns_decoded=False,geometry_interpolation=False,coordinate_tolerance_m=1e-6,
        inputs={str(p):digest(p) for p in paths},canonical_target_fingerprints=fingerprints),indent=2)+'\n')


if __name__=='__main__':run()
