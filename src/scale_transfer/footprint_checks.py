"""Predictor-only area aggregation and literal all-scale common-support audit.

No temperature columns are read. Test the frozen draft's whole-square 90%
denominator and iterative support rule as written, including empty results.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import scipy.sparse as sp
import shapely
from pyproj import CRS, Transformer
from .inventory import ROOT, OUT, EXEC, PREDICTORS, digest, design_summary

CHECK=EXEC/'checkpoint1_checks'
CACHE=ROOT/'outputs/v6_2/scientific/scale_transfer_20261124/footprints'
SCALES=np.array([70,210,420,840,1680,2520])
FACTORS=SCALES//70


def projected_polygons(x,y,source_crs,target_crs,segments=4):
    """Densified native 70m footprints, projected without raster resampling."""
    fraction=np.arange(segments)/segments
    offsets=np.concatenate([np.column_stack([-35+70*fraction,np.full(segments,-35)]),
        np.column_stack([np.full(segments,35),-35+70*fraction]),
        np.column_stack([35-70*fraction,np.full(segments,35)]),
        np.column_stack([np.full(segments,-35),35-70*fraction])])
    xx=np.asarray(x)[:,None]+offsets[:,0];yy=np.asarray(y)[:,None]+offsets[:,1]
    t=Transformer.from_crs(source_crs,target_crs,always_xy=True)
    xx,yy=t.transform(xx,yy)
    return shapely.polygons(np.stack([xx,yy],axis=-1))


def area_mapping(catalog,target_epsg):
    """Sparse intersection areas: fixed 70m grid rows by owned native cells."""
    target=CRS.from_epsg(target_epsg);pieces=[];bounds=[];source_areas=np.zeros(len(catalog));projection_error=0.
    for crs,d in catalog.groupby('native_crs',sort=True):
        index=d.index.to_numpy();same=CRS(crs)==target
        if same:
            b=np.column_stack([d.native_x-35,d.native_y-35,d.native_x+35,d.native_y+35]);polys=None
            source_areas[index]=4900
        else:
            polys=projected_polygons(d.native_x.to_numpy(),d.native_y.to_numpy(),crs,target)
            b=shapely.bounds(polys);source_areas[index]=shapely.area(polys)
            # Independently double edge density on a deterministic spatial sample.
            sample=np.linspace(0,len(d)-1,min(1000,len(d))).astype(int)
            dense=projected_polygons(d.native_x.to_numpy()[sample],d.native_y.to_numpy()[sample],crs,target,segments=8)
            err=np.max(np.abs(shapely.area(dense)-source_areas[index[sample]])/source_areas[index[sample]])
            projection_error=max(projection_error,float(err));assert err<1e-7
        pieces.append((index,b,polys));bounds.append(b)
    allbounds=np.concatenate(bounds)
    lo=np.floor(allbounds[:,:2].min(axis=0)/5040).astype(int)*72
    hi=np.ceil(allbounds[:,2:].max(axis=0)/5040).astype(int)*72
    nx,ny=(hi-lo).tolist();ri=[];ci=[];vv=[]
    for index,b,polys in pieces:
        imin=np.floor(b[:,:2]/70).astype(int);imax=np.floor((b[:,2:]-1e-7)/70).astype(int)
        for dx in range(int((imax[:,0]-imin[:,0]).max())+1):
            for dy in range(int((imax[:,1]-imin[:,1]).max())+1):
                ix=imin[:,0]+dx;iy=imin[:,1]+dy;ok=(ix<=imax[:,0])&(iy<=imax[:,1])
                take=np.flatnonzero(ok);left=ix[ok]*70;bottom=iy[ok]*70
                if polys is None:
                    area=np.maximum(0,np.minimum(b[ok,2],left+70)-np.maximum(b[ok,0],left))*np.maximum(0,np.minimum(b[ok,3],bottom+70)-np.maximum(b[ok,1],bottom))
                else:
                    area=shapely.area(shapely.intersection(polys[ok],shapely.box(left,bottom,left+70,bottom+70)))
                positive=area>1e-8;take=take[positive]
                ri.append((iy[take]-lo[1])*nx+(ix[take]-lo[0]));ci.append(index[take]);vv.append(area[positive])
    matrix=sp.coo_matrix((np.concatenate(vv),(np.concatenate(ri),np.concatenate(ci))),shape=(ny*nx,len(catalog))).tocsr()
    recovered=np.asarray(matrix.sum(axis=0)).ravel()
    np.testing.assert_allclose(recovered,source_areas,rtol=1e-8,atol=1e-3)
    maxcell=float(np.asarray(matrix.sum(axis=1)).max())
    assert maxcell<=4900+.002, 'Overlapping native footprint ownership'
    meta=dict(epsg=target_epsg,shape=[ny,nx],grid_min_index=lo.tolist(),base_side_m=70,
        origin_m=[0,0],n_source_cells=len(catalog),source_projected_area_m2=float(source_areas.sum()),
        maximum_area_conservation_error_m2=float(np.max(np.abs(recovered-source_areas))),
        max_target_valid_area_m2=maxcell,projection_edge_density_relative_error=projection_error)
    return matrix,meta


def block_sum(a,k):
    ny,nx=a.shape
    assert ny%k==nx%k==0
    return a.reshape(ny//k,k,nx//k,k).sum(axis=(1,3))


def common_support(area,factors=FACTORS,threshold=.9):
    """Monotone fixed point of the literal whole-square valid-area rule."""
    if not np.isfinite(area).all() or area.min() < -1e-5 or area.max()>4900+.002:
        raise ValueError('Invalid area raster')
    mask=area>=threshold*4900-1e-6;history=[]
    while True:
        used=area*mask
        new=mask.copy()
        for k in factors:
            allowed=block_sum(used,int(k))>=threshold*(70*k)**2-1e-6
            new &= np.repeat(np.repeat(allowed,int(k),axis=0),int(k),axis=1)
        history.append(dict(iteration=len(history),retained_70m_units=int(mask.sum()),valid_area_m2=float(used.sum())))
        if np.array_equal(new,mask):break
        assert not np.any(new&~mask)
        mask=new
    return mask,history


def get_catalog(city,inventory):
    columns=['cell_id','native_crs','native_x','native_y']
    catalog=None
    for r in inventory[inventory.city.eq(city)].itertuples():
        d=pd.read_parquet(ROOT/r.native_cell_path,columns=columns).set_index('cell_id')
        if catalog is None:catalog=d
        else:
            shared=catalog.index.intersection(d.index)
            assert catalog.loc[shared,'native_crs'].equals(d.loc[shared,'native_crs'])
            np.testing.assert_array_equal(catalog.loc[shared,['native_x','native_y']],d.loc[shared,['native_x','native_y']])
            catalog=pd.concat([catalog,d.loc[~d.index.isin(catalog.index)]])
    return catalog.sort_index().reset_index()


def summarize_support(area,mask,history,identity):
    rows=[];used=area*mask
    for side,k in zip(SCALES,FACTORS):
        original=block_sum(area,int(k));summed=block_sum(used,int(k))
        accepted=summed>=.9*side**2-1e-6
        np.testing.assert_allclose(summed[accepted].sum(),used.sum(),rtol=1e-10,atol=1e-3)
        rows.append(dict(**identity,scale_m=int(side),units_passing_90_before_common=int((original>=.9*side**2-1e-6).sum()),
            units_on_common_support=int(accepted.sum()),valid_area_before_common_km2=float(area.sum()/1e6),
            common_valid_area_km2=float(used.sum()/1e6),retained_area_fraction=float(used.sum()/area.sum()) if area.sum() else 0.,
            fixed_point_iterations=len(history)-1,status='EMPTY_COMMON_SUPPORT' if not accepted.any() else 'COMMON_SUPPORT_AVAILABLE'))
    return rows


def run():
    CHECK.mkdir(exist_ok=True);CACHE.mkdir(parents=True,exist_ok=True)
    inventory=pd.read_csv(OUT/'acquisition_inventory.csv');geo=pd.read_csv(OUT/'native_geometry_audit.csv').set_index(['city','orbit'])
    assert len(inventory)==23 and inventory.geometry_native_mapping_verified.all()
    results=[];year_results=[];inputs={};metadata={};histories={};support_records=[]
    for city,epsg in [('phoenix',32612),('atlanta',32616)]:
        catalog=get_catalog(city,inventory);catalog.to_parquet(CACHE/f'{city}_source_cell_catalog.parquet',index=False)
        matrix,meta=area_mapping(catalog,epsg);metadata[city]=meta
        sp.save_npz(CACHE/f'{city}_area_mapping.npz',matrix)
        (CACHE/f'{city}_grid.json').write_text(json.dumps(meta,indent=2)+'\n')
        lookup=pd.Index(catalog.cell_id);year_keeps={}
        for r in inventory[inventory.city.eq(city)].itertuples():
            source=ROOT/r.native_cell_path;assert digest(source)==r.native_sha256
            d=pd.read_parquet(source,columns=['cell_id',*PREDICTORS]);pos=lookup.get_indexer(d.cell_id);assert (pos>=0).all()
            geometry=ROOT/geo.loc[(city,r.orbit),'joined_path']
            assert digest(geometry)==geo.loc[(city,r.orbit),'joined_sha256']
            with np.load(geometry,allow_pickle=False) as z:
                np.testing.assert_array_equal(d.cell_id.to_numpy(dtype=str),z['cell_id']);keep=z['keep_25_deg']
            active=np.zeros(len(catalog),bool);active[pos]=keep
            year_keeps[r.year]=active.copy() if r.year not in year_keeps else year_keeps[r.year]&active
            area=np.asarray(matrix@active.astype(float)).reshape(meta['shape'])
            mask,history=common_support(area);histories[f'{city}:{r.orbit}']=history
            rows=summarize_support(area,mask,history,dict(city=city,orbit=int(r.orbit),year=int(r.year)))
            # Aggregate only predictors; conditional rank can be audited even
            # when a whole-scale common support fails.
            values=np.zeros((len(catalog),len(PREDICTORS)));values[pos]=d[PREDICTORS].to_numpy()*keep[:,None]
            numerator=np.asarray(matrix@values).reshape(*meta['shape'],len(PREDICTORS))
            for row,k in zip(rows,FACTORS):
                per_area=block_sum(area,int(k));per_ok=per_area>=.9*(70*k)**2-1e-6
                means=np.column_stack([block_sum(numerator[:,:,j],int(k))[per_ok]/per_area[per_ok] for j in range(len(PREDICTORS))])
                row['separate_scale_predictor_rank']=design_summary(pd.DataFrame(means,columns=PREDICTORS))[0] if len(means)>=8 else 0
                row['separate_scale_canopy_min']=float(means[:,0].min()) if len(means) else None
                row['separate_scale_canopy_max']=float(means[:,0].max()) if len(means) else None
                den=block_sum(area*mask,int(k));ok=den>=.9*(70*k)**2-1e-6
                if ok.any():
                    mean=np.column_stack([block_sum(numerator[:,:,j]*mask,int(k))[ok]/den[ok] for j in range(len(PREDICTORS))])
                    row['common_support_predictor_rank']=design_summary(pd.DataFrame(mean,columns=PREDICTORS))[0] if len(mean)>=8 else 0
                    row['common_canopy_min']=float(mean[:,0].min());row['common_canopy_max']=float(mean[:,0].max())
                else:row['common_support_predictor_rank']=0
            results+=rows
            source_area=np.asarray(matrix.T@mask.ravel().astype(float)).ravel()*active
            np.testing.assert_allclose(source_area.sum(),(area*mask).sum(),rtol=1e-10,atol=1e-3)
            dest=CACHE/f'{city}_{r.orbit}_common_support.npz'
            np.savez_compressed(dest,keep_base_grid=mask,retained_area_per_source_cell_m2=source_area,source_active=active)
            support_records.append(dict(city=city,orbit=int(r.orbit),path=str(dest.relative_to(ROOT)),sha256=digest(dest),
                contributing_native_cells=int((source_area>1e-8).sum()),same_source_area_at_all_six_scales=True))
            inputs[str(source.relative_to(ROOT))]=r.native_sha256;inputs[str(geometry.relative_to(ROOT))]=digest(geometry)
            print(f'{city} {r.orbit}: {area.sum()/1e6:.2f} km2 input -> {(area*mask).sum()/1e6:.2f} km2 common; {history[-1]["retained_70m_units"]} fine units',flush=True)
        for year,active in year_keeps.items():
            area=np.asarray(matrix@active.astype(float)).reshape(meta['shape']);mask,history=common_support(area)
            year_results+=summarize_support(area,mask,history,dict(city=city,year=int(year),role='support_diagnostic_only_temporal_floor_not_met'))
    pd.DataFrame(results).to_csv(OUT/'common_footprint_checks.csv',index=False)
    pd.DataFrame(year_results).to_csv(OUT/'year_common_footprint_checks.csv',index=False)
    (CHECK/'footprint_checks.json').write_text(json.dumps(dict(status='AUDIT_COMPLETE',thermal_columns_decoded=False,
        inputs=inputs,grids=metadata,iteration_histories=histories,source_support_records=support_records,
        rule='literal draft: same source support at all six scales; 90 percent of whole square; fixed origin; no relaxation'),indent=2)+'\n')


if __name__=='__main__':run()
