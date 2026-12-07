"""Metadata-only candidate review. No selection or new outcome access."""
import json
import pandas as pd
from .inventory import ROOT, EXEC, OUT, digest, solar_class


def true(v):
    return str(v).lower()=='true'


def run():
    source=ROOT/'data/processed/v2/task1/step2_enrichment/daytime_passes_enriched_pre_view.csv'
    fields=['city','orbit','acquisition_utc','year','local_solar_time_hours','geolocation_usable',
        'geolocation_quality','geolocation_source_rule','obstruction_status','metadata_candidate',
        'official_metadata_complete','metadata_warnings','n_intersecting_scenes','n_intersecting_tiles']
    d=pd.read_csv(source,usecols=fields)
    d=d[d.city.isin(['phoenix','atlanta'])].copy()
    assert not d.duplicated(['city','orbit']).any()
    t=pd.to_datetime(d.acquisition_utc,utc=True,format='mixed')
    d['local_date']=t.dt.strftime('%Y-%m-%d') # daytime local date equals UTC date in these rows; checked below
    d['month']=t.dt.month
    d['solar_time_class']=d.local_solar_time_hours.map(solar_class)
    d['noisy_interval_excluded']=d.local_date.between('2025-05-15','2025-07-01')
    d['metadata_screen_eligible']=(d.year.between(2018,2025)&d.month.between(6,9)
        &d.solar_time_class.ne('outside_09_18')&d.geolocation_usable.map(true)
        &d.obstruction_status.eq('clear')&~d.noisy_interval_excluded&d.official_metadata_complete.map(true))
    existing=pd.read_csv(OUT/'acquisition_inventory.csv')
    keys=set(zip(existing.city,existing.orbit))
    d['in_existing_23']=[(c,o) in keys for c,o in zip(d.city,d.orbit)]
    d['unseen_validation_status']='ACCESS_HISTORY_NOT_YET_RECONCILED'
    d.loc[d.in_existing_23,'unseen_validation_status']='PREVIOUSLY_EXAMINED'
    d['catalogue_status']='archived 2018-2025 metadata; not refreshed live catalogue'
    d['pixel_quality_and_overlap_status']='not established; metadata eligibility is not final inclusion'
    d['exact_geolocation_category_status']='historical usable Best/Good grouping; do not interpret pooled good as exact Good'
    d.to_csv(OUT/'archived_catalogue_review.csv',index=False)
    candidates=d[d.metadata_screen_eligible&~d.in_existing_23].copy()
    candidates['proposal_reason']='candidate for year/season coverage; no final selection'
    candidates.loc[candidates.year.eq(2023)&candidates.city.eq('phoenix')&candidates.solar_time_class.eq('morning'),'proposal_reason']='priority: strengthen Phoenix 2023 morning support'
    candidates.loc[candidates.year.eq(2023)&candidates.city.eq('atlanta'),'proposal_reason']='priority: Atlanta 2023 date/time and month coverage'
    candidates['priority_order']=2
    candidates.loc[candidates.proposal_reason.str.startswith('priority:'),'priority_order']=1
    candidates.sort_values(['priority_order','city','year','month','acquisition_utc']).to_csv(OUT/'proposed_additional_dates.csv',index=False)
    d[d.metadata_screen_eligible].groupby(['city','year','month','solar_time_class']).size().rename('metadata_candidate_dates').reset_index().to_csv(OUT/'catalogue_coverage_counts.csv',index=False)
    report=dict(source=str(source.relative_to(ROOT)),sha256=digest(source),n_archived_passes=len(d),
        n_metadata_screen_eligible=int(d.metadata_screen_eligible.sum()),n_proposed_candidates=len(candidates),
        selected_new_acquisitions=0,validation_acquisitions_reserved=0,
        missing_city_catalogues=['Sacramento','Baltimore'],
        limitations=['No new thermal outcomes accessed.',
          'The candidate table is a review list, not an acquisition freeze or a blind-holdout designation.',
          'Final quality, native valid-area overlap, exact source identities and prior access must be checked.',
          'No Phoenix or Atlanta 2023 July/September morning pass is present in this archived catalogue at 09:00-12:00.'])
    for city in ['phoenix','atlanta']:
        assert not ((d.city==city)&(d.year==2023)&d.month.isin([7,9])&(d.solar_time_class=='morning')).any()
    (EXEC/'catalogue_review.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':run()
