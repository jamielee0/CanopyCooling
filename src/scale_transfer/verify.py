"""Independent numerical and provenance checks for the checkpoint packet."""
import json
import platform
from pathlib import Path
import numpy as np
import pandas as pd
import scipy
from scipy.optimize import curve_fit
import yaml
from .inventory import ROOT, EXEC, OUT, digest


def run():
    a=json.loads((EXEC/'input_audit.json').read_text())
    for p,h in a['inputs'].items():
        assert digest(ROOT/p)==h, f'Historical input changed: {p}'
    inv=pd.read_csv(OUT/'acquisition_inventory.csv')
    assert len(inv)==23 and inv.groupby('city').size().to_dict()=={'atlanta':5,'phoenix':18}
    assert int(inv.n_cells.sum())==11293120 and inv.predictor_design_rank_with_intercept.eq(8).all()
    assert not inv.proposed_noisy_interval_exclusion.any()
    assert not any(k in a['native_decoded_columns'] for k in ['LST_K','M_W_m2','emissivity'])
    counts=inv.groupby(['city','solar_time_class']).size().to_dict()
    assert counts=={('atlanta','afternoon'):2,('atlanta','morning'):3,
                   ('phoenix','afternoon'):9,('phoenix','midday'):2,('phoenix','morning'):7}
    b=pd.read_csv(OUT/'benchmark_input_values.csv')
    extracted=pd.read_csv(EXEC/'sources/wang_workbook_rows.csv')
    extracted=extracted[extracted.city.isin(['Sacramento','Baltimore'])].reset_index(drop=True)
    for c in ['city','day','excel_row']:assert b[c].tolist()==extracted[c].tolist()
    for c in ['Scale','R2','Temperature','Wind','Humidity','VPD','CE']:
        np.testing.assert_allclose(b[c],extracted[c],rtol=0,atol=1e-12)
    np.testing.assert_allclose(b.CE_K_per_10pp,10*b.CE,atol=1e-14)
    fit=pd.read_csv(OUT/'benchmark_fits.csv').set_index(['city','series'])
    discrepancies=[]
    for city,g in b.groupby('city'):
        groups=list(g.groupby('day'))+[('all_workbook_dates_pooled',g)]
        for name,q in groups:
            coef,_=curve_fit(lambda x,k,beta:k*x**beta,q.Scale,q.CE,p0=[.1,.1],maxfev=10000,
                             ftol=1e-12,xtol=1e-12,gtol=1e-12)
            target=fit.loc[(city,name)]
            np.testing.assert_allclose(coef,[target.k,target.beta],rtol=0,atol=1e-7)
            discrepancies.append(float(np.max(np.abs(coef-[target.k,target.beta]))))
    pooled=pd.read_csv(OUT/'benchmark_comparison.csv')
    dated=pd.read_csv(OUT/'benchmark_per_date_comparison.csv')
    assert pooled.matches_published_rounding.all() and dated.matches_published_rounding.all()
    geo=pd.read_csv(OUT/'native_geometry_audit.csv')
    mapped=geo[geo.status.eq('EXACT_NATIVE_JOIN_COMPLETE')]
    for r in mapped.itertuples():
        assert r.matched_native_cells==r.n_native_cells==r.finite_view_cells
        assert r.retained_at_25_deg+r.rejected_above_25_deg==r.finite_view_cells
        assert r.maximum_nearest_coordinate_distance_m<=1e-6
        assert digest(ROOT/r.joined_path)==r.joined_sha256
        with np.load(ROOT/r.joined_path,allow_pickle=False) as z:
            assert len(np.unique(z['cell_id']))==r.n_native_cells
            np.testing.assert_array_equal(z['keep_25_deg'],np.isfinite(z['view_zenith_abs_deg'])&(z['view_zenith_abs_deg']<=25))
    protocol=yaml.safe_load((EXEC/'analysis_protocol.yml').read_text())
    assert protocol['grid']['square_sides_m']==[70,210,420,840,1680,2520]
    assert protocol['models']['block_intercepts'] is False
    assert protocol['population']['new_validation_acquisitions']==[]
    assert yaml.safe_load((ROOT/'docs/v2/v6_2/protocol_v6_2.yml').read_text())
    results=dict(status='PASS_FOR_COMPLETED_CHECKPOINT_COMPONENTS',
        historical_input_files_unchanged=len(a['inputs']),native_frames_verified=23,
        independent_workbook_extraction_rows=240,independent_curve_fit_reconstructions=len(discrepancies),
        maximum_independent_parameter_difference=max(discrepancies),
        city_parameter_rounding_checks=6,per_date_parameter_rounding_checks=60,
        exact_geometry_joins_verified=len(mapped),missing_geometry_arrays=int(geo.status.eq('MISSING_PIXEL_ARRAY').sum()),
        scientific_ECOSTRESS_fits_started=False,checkpoint_1_review_complete=False,
        software=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__))
    (EXEC/'verification.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results,indent=2))


if __name__=='__main__':run()
