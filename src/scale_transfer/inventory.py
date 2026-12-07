"""Nonthermal input audit for Checkpoint 1. Never decode thermal columns."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import rasterio

ROOT = Path(__file__).resolve().parents[2]
EXEC = ROOT/'docs/v2/v6_2/execution/scale_transfer_20261124'
OUT = ROOT/'deliverables/Scale_Transfer_Checkpoint1_20261124'
TABLE = ROOT/'deliverables/Advisor_Step1_Inputs_23Passes_v6_2_20261026/pass_inputs_23.csv'
PREDICTORS = ['canopy_fraction','impervious_fraction','low_vegetation_fraction',
              'bare_fraction','building_fraction','distance_to_water','elevation']
NONTHERMAL = ['cell_id','tile','native_crs','native_x','native_y','x','y',*PREDICTORS]
META = ['city','orbit','local_date','acquisition_utc','source_run_id',
        'geolocation_categories_by_scene','geolocation_worst_category','apparent_solar_hour',
        'shortwave_W_m2','air_temperature_K','VPD_kPa','geo_binding_acquisition_utc',
        'geo_binding_minus_model_time_seconds','n_cells','view_zenith_p95_deg']
MANIFESTS = ['docs/v2/v6_2/execution/phoenix_execution_manifest.json',
             'docs/v2/v6_2/execution/atlanta_execution_manifest.json',
             'docs/v2/v6_2/execution/advance_20260921/phoenix_execution_manifest.json',
             'docs/v2/v6_2/execution/rebalance_20260921/phoenix_execution_manifest.json']


def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(8*1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def solar_class(hour):
    if 9 <= hour < 12:return 'morning'
    if 12 <= hour < 14:return 'midday'
    if 14 <= hour < 18:return 'afternoon'
    return 'outside_09_18'


def current_path(old):
    """Explicit path relocation through the verified data symlink, not substitution."""
    if Path(old).is_relative_to(ROOT/'outputs/v6_2/scientific/scale_transfer_20261124'):
        return Path(old)
    if '/data/' not in old:raise ValueError('Unrecognized archived path')
    return ROOT/'data'/old.split('/data/',1)[1]


def design_summary(frame):
    x=frame[PREDICTORS].to_numpy(float)
    if not np.isfinite(x).all():raise ValueError('Nonfinite native predictor')
    std=x.std(axis=0)
    z=(x-x.mean(axis=0))/np.where(std>0,std,1)
    gram=np.column_stack([np.ones(len(z)),z])
    gram=gram.T@gram
    eigen=np.linalg.eigvalsh(gram)
    rank=int(np.sum(eigen>eigen[-1]*max(len(x),8)*np.finfo(float).eps))
    return rank, float(np.sqrt(eigen[-1]/eigen[0])) if eigen[0]>0 else np.inf


def run():
    scope=json.loads((EXEC/'scope.json').read_text())
    assert str((ROOT/'data').resolve(strict=True))==scope['data_link_expected']
    oldfreeze=json.loads((ROOT/'docs/v2/v6_2/execution/advisor_step1_20261026/execution_freeze.json').read_text())
    assert oldfreeze['data_link_target']==scope['data_link_expected']
    table=pd.read_csv(TABLE,usecols=META)
    assert len(table)==23 and not table.duplicated(['city','orbit']).any()
    historical={r['path']:r['sha256'] for r in json.loads((ROOT/'docs/v2/v6_2/execution/nonlinear_association_20260930/numeric_support_freeze.json').read_text())['passes']}
    for line in (ROOT/'docs/v2/v6_2/rebalance_checksums_20260921.sha256').read_text().splitlines():
        h,p=line.split('  ',1)
        if p.endswith('_paired_native_cells_SEALED.parquet'):historical[p]=h
    inputs={str(TABLE.relative_to(ROOT)):digest(TABLE)}
    manifests={}
    layers=[]
    for name in MANIFESTS:
        p=ROOT/name; m=json.loads(p.read_text());manifests[m['run_id']]=m;inputs[name]=digest(p)
        for role,values in m['context_paths'].items():
            for old in values if isinstance(values,list) else [values]:
                p=current_path(old); info=dict(city=m['city'],source_run_id=m['run_id'],role=role,
                    archived_path=old,current_path=str(p),exists=p.is_file(),path_resolution='same /data/ relative path under verified symlink')
                if p.is_file():
                    info['sha256']=digest(p);inputs[str(p.relative_to(ROOT))]=info['sha256']
                    with rasterio.open(p) as d:
                        info.update(crs=str(d.crs),width=d.width,height=d.height,
                                    pixel_width=d.transform.a,pixel_height=d.transform.e,nodata=d.nodata)
                layers.append(info)
        if m.get('building_source'):
            old=m['building_source']
            if isinstance(old,str) and '/data/' in old:
                p=current_path(old);exists=p.is_file()
                layers.append(dict(city=m['city'],source_run_id=m['run_id'],role='building_source',archived_path=old,
                    current_path=str(p),exists=exists,sha256=digest(p) if exists else ''))
                if exists:inputs[str(p.relative_to(ROOT))]=digest(p)
    geometry_roots=['outputs/v6_2/scientific/scale_transfer_20261124/recovered_geometry/pass_evidence',
                    'data/raw/v2/hitl/g3_sampling_design_revision2/geometry_azimuth_pass_evidence',
                    'data/raw/v2/v6_2/d1a_geometry_recovery/pass_evidence',
                    'data/raw/v2/ecostress/l1b_geo_geometry_D0047_archive_available/pass_evidence']
    rows=[];grid=[];schemas={};native_files=[]
    for r in table.to_dict('records'):
        city,orbit=r['city'],r['orbit'];run=r['source_run_id']
        name=f'outputs/v6_2/sealed_coefficients/{run}/{orbit}_paired_native_cells_SEALED.parquet'
        p=ROOT/name
        h=digest(p)
        assert name in historical and historical[name]==h, f'Historical native bytes changed: {name}'
        inputs[name]=h;native_files.append(name)
        parquet=pq.ParquetFile(p);schemas[name]=parquet.schema_arrow.names
        assert all(k in schemas[name] for k in [*NONTHERMAL,'LST_K'])
        d=pd.read_parquet(p,columns=NONTHERMAL)
        assert len(d)==parquet.metadata.num_rows==int(r['n_cells'])
        assert not d.cell_id.duplicated().any()
        assert not d.duplicated(['native_crs','native_x','native_y']).any()
        rank,condition=design_summary(d)
        for (tile,crs),q in d.groupby(['tile','native_crs']):
            grid.append(dict(city=city,orbit=orbit,tile=tile,native_crs=crs,n_cells=len(q),
                xmin=q.native_x.min(),xmax=q.native_x.max(),ymin=q.native_y.min(),ymax=q.native_y.max(),
                x_center_mod_70=float(np.mod(q.native_x.iloc[0],70)),
                y_center_mod_70=float(np.mod(q.native_y.iloc[0],70))))
        r.update(year=int(r['local_date'][:4]),month=int(r['local_date'][5:7]),solar_time_class=solar_class(r['apparent_solar_hour']),
            native_cell_path=name,native_sha256=h,native_hash_matches_archive=True,
            thermal_column_present=True,thermal_column_decoded=False,unique_native_cells=True,
            archived_native_area_km2=len(d)*70**2/1e6,
            area_definition='sum of owned nominal 70m native-cell areas before proposed view-angle filter; not new retained comparison area',
            canopy_min=float(d.canopy_fraction.min()),canopy_max=float(d.canopy_fraction.max()),
            canopy_q05=float(d.canopy_fraction.quantile(.05)),canopy_q95=float(d.canopy_fraction.quantile(.95)),
            predictor_design_rank_with_intercept=rank,expected_design_columns=8,standardized_design_condition=condition,
            city_projected_epsg=manifests[run]['city_epsg'],native_crs_set=';'.join(sorted(d.native_crs.unique())),
            canopy_product='USFS Science TCC v2025.6 annual layers 2019-2025',
            canopy_definition='median of 7 annual canopy fractions; all years valid and max-minus-min <=15 percentage points; complete stable coverage at native cell',
            canopy_reference_year='2019-2025 median, not acquisition-year canopy',
            controls_versions='impervious NLCD 2021; land cover Annual NLCD C1.1 2024; 3DEP elevation; archived building layer',
            outcome_access_status='previously examined; not blind validation',
            proposed_noisy_interval_exclusion='2025-05-15'<=r['local_date']<='2025-07-01',
            geolocation_qa_accepted=r['geolocation_worst_category'] in ['best','good'],
            view_angle_in_native_table=False,pixel_view_filter_status='NOT_YET_JOINED_TO_NATIVE_CELLS',
            new_comparison_footprint_status='NOT_YET_DEFINED_AFTER_VIEW_SCREEN',
            alignment_status='prior shift sensitivities exist; representative image alignment check still required')
        candidates=[ROOT/base/city/f'{value}.json' for base in geometry_roots for value in [str(orbit),f'{orbit:05d}']]
        evidence=next((p for p in candidates if p.is_file()),None)
        r.update(geometry_evidence='',geometry_array_path='',geometry_array_available=False,geometry_native_mapping_verified=False)
        if evidence:
            e=json.loads(evidence.read_text());inputs[str(evidence.relative_to(ROOT))]=digest(evidence)
            r['geometry_evidence']=str(evidence.relative_to(ROOT))
            s=e.get('summary',{})
            r['geometry_domain_view_fraction']=s.get('l1b_geometry_coverage_fraction',s.get('view_valid_fraction'))
            artifact=e.get('reconstruction_artifact',{})
            if artifact.get('path'):
                q=current_path(artifact['path'])
                if q.is_file():
                    ah=digest(q);assert ah==artifact['sha256'];inputs[str(q.relative_to(ROOT))]=ah
                    with np.load(q,allow_pickle=False) as z:
                        assert int(z['orbit'])==orbit and str(z['city'])==city
                        r.update(geometry_array_available=True,geometry_array_path=str(q.relative_to(ROOT)),
                            geometry_array_sha256=ah,geometry_array_target_cells=int(z['n_domain_pixels']),
                            geometry_array_finite_view_cells=int(np.isfinite(z['view_zenith_abs_deg']).sum()),
                            geometry_array_target_grid_sha256=str(z['target_grid_sha256']),
                            geometry_array_cells_above_25=int((z['view_zenith_abs_deg']>25).sum()))
        rows.append(r)
        print(f'Inventory {len(rows)}/23: {city} {orbit}; {len(d):,} cells; predictor rank {rank}/8',flush=True)
    result=pd.DataFrame(rows)
    result.to_csv(OUT/'acquisition_inventory.csv',index=False)
    pd.DataFrame(layers).drop_duplicates(['city','role','current_path']).to_csv(OUT/'input_layer_inventory.csv',index=False)
    pd.DataFrame(grid).to_csv(OUT/'native_grid_inventory.csv',index=False)
    result.groupby(['city','year','month','solar_time_class']).size().rename('n_distinct_dates').reset_index().to_csv(OUT/'coverage_by_year_month_time.csv',index=False)
    result.groupby(['city','year','solar_time_class']).size().rename('n_distinct_dates').reset_index().to_csv(OUT/'coverage_by_year_time.csv',index=False)
    summary=dict(record_date_local='2026-11-24',created_utc=datetime.now(timezone.utc).isoformat(),
        data_link_target=str((ROOT/'data').resolve()),n_acquisitions=len(result),n_native_cells=int(result.n_cells.sum()),
        native_hashes_verified_against_archive=len(result),input_metadata_columns=META,native_decoded_columns=NONTHERMAL,
        thermal_values_decoded=False,geometry_arrays_available=int(result.geometry_array_available.sum()),
        geometry_native_joins_verified=0,full_rank_native_predictor_designs=int((result.predictor_design_rank_with_intercept==8).sum()),
        note='Full rank at native scale does not establish full rank after aggregation. Cached geometry target cells have not been mapped to modeled native cells.',
        native_schemas=schemas,inputs=inputs)
    (EXEC/'input_audit.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    (EXEC/'input_checksums.sha256').write_text(''.join(f'{h}  {p}\n' for p,h in sorted(inputs.items())))
    print(json.dumps({k:v for k,v in summary.items() if k not in ['inputs','native_schemas','native_decoded_columns','input_metadata_columns']},indent=2))


if __name__=='__main__':run()
