"""Feasibility-only alternative denominator, for Checkpoint 1 discussion.

This is NOT the adopted protocol: 90% of the frozen observed-source-union area
inside each square, rather than 90% of the entire square. It preserves identical
used source areas across scales but admits partial geographic units explicitly.
"""
import json
import numpy as np
import pandas as pd
import scipy.sparse as sp
from .inventory import ROOT,OUT,EXEC,digest,PREDICTORS,design_summary
from .footprint_checks import CACHE,CHECK,FACTORS,SCALES,block_sum


def candidate_support(area,reference,threshold=.9):
    if np.any(area>reference+.002):raise ValueError('Available area exceeds frozen reference')
    mask=(reference>1e-8)&(area>=threshold*reference-1e-6);history=[]
    while True:
        new=mask.copy();used=area*mask
        for k in FACTORS:
            denom=block_sum(reference,int(k));numer=block_sum(used,int(k))
            allowed=(denom>1e-8)&(numer>=threshold*denom-1e-6)
            new&=np.repeat(np.repeat(allowed,int(k),axis=0),int(k),axis=1)
        history.append(dict(iteration=len(history),units=int(mask.sum()),area_km2=float(used.sum()/1e6)))
        if np.array_equal(new,mask):return mask,history
        assert not np.any(new&~mask);mask=new


def run():
    freeze=CHECK/'candidate_denominator_scope.json'
    spec=dict(status='DIAGNOSTIC_OPTION_NOT_ADOPTED',reason='literal all-scale whole-square draft retains zero support in every acquisition',
        denominator='projected area of the union of all previously processed native source cells in that city, frozen across the existing 23 dates',
        consequences=['partial geographic units are admitted; this does not satisfy 90 percent whole-square coverage',
          'population is the previously observed source union, not the whole city or an independently constructed complete land mask',
          'future validation cannot use unseen outcomes to redefine the reference support'],
        threshold=.9,outcome_values_used=False,changes_to_production_protocol=False)
    if not freeze.exists():freeze.write_text(json.dumps(spec,indent=2)+'\n')
    else:assert json.loads(freeze.read_text())==spec
    rows=[];histories={}
    inventory=pd.read_csv(OUT/'acquisition_inventory.csv').set_index(['city','orbit'])
    for city in ['phoenix','atlanta']:
        meta=json.loads((CACHE/f'{city}_grid.json').read_text());matrix=sp.load_npz(CACHE/f'{city}_area_mapping.npz')
        reference=np.asarray(matrix@np.ones(matrix.shape[1])).reshape(meta['shape'])
        catalog=pd.read_parquet(CACHE/f'{city}_source_cell_catalog.parquet');lookup=pd.Index(catalog.cell_id)
        for p in sorted(CACHE.glob(f'{city}_*_common_support.npz')):
            orbit=int(p.name.split('_')[1])
            with np.load(p,allow_pickle=False) as z:active=z['source_active']
            area=np.asarray(matrix@active.astype(float)).reshape(meta['shape'])
            mask,history=candidate_support(area,reference);histories[f'{city}:{orbit}']=history
            source=inventory.loc[(city,orbit)]
            assert digest(ROOT/source.native_cell_path)==source.native_sha256
            d=pd.read_parquet(ROOT/source.native_cell_path,columns=['cell_id',*PREDICTORS])
            pos=lookup.get_indexer(d.cell_id);assert (pos>=0).all()
            values=np.zeros((len(catalog),len(PREDICTORS)));values[pos]=d[PREDICTORS].to_numpy()*active[pos,None]
            numerator=np.asarray(matrix@values).reshape(*meta['shape'],len(PREDICTORS))
            for side,k in zip(SCALES,FACTORS):
                den=block_sum(reference,int(k));num=block_sum(area*mask,int(k))
                accepted=(den>1e-8)&(num>=.9*den-1e-6)
                np.testing.assert_allclose(num[accepted].sum(),(area*mask).sum(),rtol=1e-10,atol=1e-3)
                fractions=den[accepted]/side**2
                means=np.column_stack([block_sum(numerator[:,:,j]*mask,int(k))[accepted]/num[accepted] for j in range(len(PREDICTORS))])
                rank=design_summary(pd.DataFrame(means,columns=PREDICTORS))[0] if len(means)>=8 else 0
                rows.append(dict(city=city,orbit=orbit,scale_m=int(side),status='OPTION_NOT_ADOPTED',
                    retained_units=int(accepted.sum()),common_valid_area_km2=float((area*mask).sum()/1e6),
                    original_valid_area_km2=float(area.sum()/1e6),retained_area_fraction=float((area*mask).sum()/area.sum()),
                    reference_fraction_of_whole_square_min=float(fractions.min()) if len(fractions) else None,
                    reference_fraction_of_whole_square_median=float(np.median(fractions)) if len(fractions) else None,
                    reference_fraction_of_whole_square_max=float(fractions.max()) if len(fractions) else None,
                    predictor_rank=rank,expected_design_columns=8,
                    canopy_min=float(means[:,0].min()) if len(means) else None,
                    canopy_max=float(means[:,0].max()) if len(means) else None,
                    accepted_units_with_reference_area_below_90_percent_of_whole_square=int((fractions<.9-1e-8).sum())))
            print(f'Candidate only: {city} {orbit}: {(area*mask).sum()/1e6:.2f} km2; {mask.sum()} fine units',flush=True)
    pd.DataFrame(rows).to_csv(OUT/'footprint_denominator_option.csv',index=False)
    (CHECK/'candidate_denominator_results.json').write_text(json.dumps(dict(**spec,iteration_histories=histories),indent=2)+'\n')


if __name__=='__main__':run()
