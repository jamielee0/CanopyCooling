"""Check predictor support after the prescribed view screen; no outcomes read."""
import json
import numpy as np
import pandas as pd
from .inventory import ROOT, OUT, EXEC, design_summary, PREDICTORS


def run():
    inventory=pd.read_csv(OUT/'acquisition_inventory.csv').set_index(['city','orbit'])
    geometry=pd.read_csv(OUT/'native_geometry_audit.csv')
    rows=[]
    for r in geometry.itertuples():
        source=inventory.loc[(r.city,r.orbit)]
        d=pd.read_parquet(ROOT/source.native_cell_path,columns=['cell_id',*PREDICTORS])
        with np.load(ROOT/r.joined_path,allow_pickle=False) as z:
            np.testing.assert_array_equal(d.cell_id.to_numpy(dtype=str),z['cell_id'])
            keep=z['keep_25_deg']
        q=d.loc[keep]
        rank,condition=design_summary(q)
        rows.append(dict(city=r.city,orbit=r.orbit,n_before=len(d),n_after=len(q),n_removed=len(d)-len(q),
            rank_after_view_screen=rank,expected_columns=8,standardized_condition_after_view_screen=condition,
            canopy_min_after=q.canopy_fraction.min(),canopy_max_after=q.canopy_fraction.max(),thermal_values_decoded=False))
    pd.DataFrame(rows).to_csv(OUT/'predictor_design_after_view_screen.csv',index=False)
    record=dict(acquisitions=len(rows),full_rank_after_view_screen=sum(r['rank_after_view_screen']==8 for r in rows),
        retained_cells=sum(r['n_after'] for r in rows),excluded_cells=sum(r['n_removed'] for r in rows),
        temperature_values_decoded=False)
    (EXEC/'post_view_predictor_audit.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record))


if __name__=='__main__':run()
