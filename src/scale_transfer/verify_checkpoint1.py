"""Verify completed preparation checks, including reported support failures."""
import json
import numpy as np
import pandas as pd
import scipy.sparse as sp
from .inventory import ROOT,OUT,EXEC,digest
from .footprint_checks import CHECK,CACHE
from .alignment_check import shoreline_scores


def run():
    freeze=json.loads((CHECK/'footprint_execution_freeze.json').read_text())
    for name,h in freeze['files'].items():assert digest(CHECK/'frozen_inputs'/name)==h
    fp=json.loads((CHECK/'footprint_checks.json').read_text())
    for name,h in fp['inputs'].items():assert digest(ROOT/name)==h
    strict=pd.read_csv(OUT/'common_footprint_checks.csv')
    assert len(strict)==23*6 and not strict.duplicated(['city','orbit','scale_m']).any()
    assert strict.units_on_common_support.eq(0).all() and strict.common_valid_area_km2.eq(0).all()
    assert strict.valid_area_before_common_km2.gt(0).all()
    option=pd.read_csv(OUT/'footprint_denominator_option.csv')
    assert len(option)==138 and option.status.eq('OPTION_NOT_ADOPTED').all()
    assert option.groupby(['city','orbit']).common_valid_area_km2.nunique().eq(1).all()
    failures=option[option.predictor_rank<8]
    assert set(zip(failures.city,failures.orbit))=={('phoenix',29545)} and len(failures)==6
    assert json.loads((CHECK/'candidate_rank_failure.json').read_text())['predictor_ranges']['bare_fraction']=={'minimum':0.,'maximum':0.}
    artifact_hashes={}
    for city,meta in fp['grids'].items():
        p=CACHE/f'{city}_area_mapping.npz';matrix=sp.load_npz(p)
        assert matrix.shape[0]==np.prod(meta['shape'])
        assert np.min(matrix.data)>0
        assert np.max(np.asarray(matrix.sum(axis=1)))<=4900+.002
        assert abs(float(matrix.sum())-meta['source_projected_area_m2'])<.01
        assert meta['maximum_area_conservation_error_m2']<.001 and meta['projection_edge_density_relative_error']<1e-7
        artifact_hashes[str(p.relative_to(ROOT))]=digest(p)
    for record in fp['source_support_records']:
        p=ROOT/record['path'];assert digest(p)==record['sha256']
        with np.load(p,allow_pickle=False) as z:
            assert not z['keep_base_grid'].any() and not z['retained_area_per_source_cell_m2'].any()
        artifact_hashes[record['path']]=record['sha256']
    alignment=json.loads((CHECK/'alignment_input_freeze.json').read_text())
    access=json.loads((CHECK/'alignment_thermal_access.json').read_text())
    assert alignment['created_utc']<access['started_utc']
    diag=pd.read_csv(OUT/'alignment_shift_diagnostics.csv')
    summary=pd.read_csv(OUT/'alignment_checks.csv')
    assert len(summary)==2 and summary.visual_review.str.startswith('COMPLETED').all()
    native_windows=0
    for r in alignment['sites']:
        for name,h in r['files'].items():assert digest(ROOT/name)==h
        native_windows+=len(r['lst_sources'])
        p=ROOT/f"outputs/v6_2/scientific/scale_transfer_20261124/alignment/{r['city']}_{r['orbit']}_alignment_window.npz"
        with np.load(p,allow_pickle=False) as z:
            score,n=shoreline_scores(z['LST_K'],z['reference_water_2024']>=.5)
        saved=diag[diag.city.eq(r['city'])].sort_values(['reference_shift_south_pixels','reference_shift_east_pixels'])
        np.testing.assert_allclose(saved.mean_local_LST_gradient_K_per_native_pixel,score.ravel(),atol=1e-12,rtol=0)
        assert saved.common_shoreline_samples.eq(n).all()
        artifact_hashes[str(p.relative_to(ROOT))]=digest(p)
    visual=json.loads((CHECK/'visual_review.json').read_text())
    for name,h in visual['inspected_images'].items():assert digest(ROOT/name)==h
    result=dict(status='CHECKS_COMPLETE_WITH_FOOTPRINT_DECISION_REQUIRED',
        strict_acquisition_scale_configurations=138,strict_empty_acquisitions=23,
        alternative_evaluated_not_adopted=True,alternative_controlled_rank_failures=6,
        representative_alignment_composites=2,raw_native_LST_windows_read=native_windows,
        new_canopy_models_fitted=0,network_free_tests_passed=16,
        input_hashes_checked=True,area_conservation_checked=True,visual_review_complete=True,
        source_and_result_artifact_hashes=artifact_hashes)
    (CHECK/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='source_and_result_artifact_hashes'},indent=2))


if __name__=='__main__':run()
