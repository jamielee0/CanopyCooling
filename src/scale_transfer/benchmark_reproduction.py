"""Reconstruct Wang Fig. 2 A/B from the released workbook, without network.

Run with the scientific environment recorded in the packet README.
The workbook is parsed by named headers: Wind/Humidity order differs by sheet.
"""
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import hashlib
import json
import os
os.environ.setdefault('MPLCONFIGDIR', '/private/tmp/scale_transfer_mpl')
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/'docs/v2/v6_2/execution/scale_transfer_20261124/sources'
OUT = ROOT/'deliverables/Scale_Transfer_Checkpoint1_20261124'
NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
PUBLISHED = {'Sacramento': {'k': .106, 'beta': .066, 'r_squared': .125},
             'Baltimore': {'k': .088, 'beta': .102, 'r_squared': .544}}


def read_workbook(path):
    """Read supplied tabular values and retain exact worksheet row provenance."""
    records = []
    with ZipFile(path) as z:
        strings = []
        if 'xl/sharedStrings.xml' in z.namelist():
            strings = [''.join(si.itertext()) for si in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        rel = {e.attrib['Id']: e.attrib['Target'] for e in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        for sheet in ET.fromstring(z.read('xl/workbook.xml')).find('s:sheets', NS):
            rid = sheet.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']
            target = rel[rid]
            name = target.lstrip('/') if target.startswith('/') else 'xl/'+target
            rows = ET.fromstring(z.read(name)).find('s:sheetData', NS)
            headers = None
            for row in rows:
                values = {}
                for c in row:
                    col = ''.join(x for x in c.attrib['r'] if x.isalpha())
                    v = c.find('s:v', NS)
                    if c.attrib.get('t') == 'inlineStr':
                        value = ''.join(c.find('s:is', NS).itertext())
                    elif v is None:
                        value = None
                    elif c.attrib.get('t') == 's':
                        value = strings[int(v.text)]
                    else:
                        value = float(v.text)
                    values[col] = value
                if headers is None:
                    headers = values
                elif any(v is not None for v in values.values()):
                    records.append({'city': sheet.attrib['name'], 'excel_row': int(row.attrib['r']),
                                    **{headers[k]: v for k, v in values.items() if k in headers}})
    return pd.DataFrame(records)


def power_fit(scale, ce):
    """Unweighted nonlinear least squares in original CE units.

    Fit A*(S/840)**beta for numerical scaling, then report k=A/840**beta.
    A is nonnegative; beta unrestricted. Negative CE observations are retained.
    All-nonpositive outcomes give a zero-amplitude fit and unidentified exponent.
    """
    x, y = np.asarray(scale, float), np.asarray(ce, float)
    if len(x) < 3 or len(np.unique(x)) < 3 or not np.isfinite(x).all() or not np.isfinite(y).all() or (x <= 0).any():
        raise ValueError('At least three finite distinct positive scales required')
    if (y <= 0).all():
        return dict(k=0., beta=np.nan, amplitude_at_840=0., fitted=np.zeros_like(y),
                    r_squared=np.nan, rmse=float(np.sqrt(np.mean(y*y))), status='ZERO_AMPLITUDE_EXPONENT_UNIDENTIFIED')
    def residual(p):
        with np.errstate(over='ignore'):
            return p[0]*np.exp(p[1]*np.log(x/840.))-y
    fit = least_squares(residual, [max(float(np.mean(y)), 1e-8), .1],
                        bounds=([0., -np.inf], [np.inf, np.inf]),
                        ftol=1e-13, xtol=1e-13, gtol=1e-13, max_nfev=10000)
    if not fit.success:
        raise ValueError('Power-law optimizer did not converge')
    a, b = fit.x
    pred = residual(fit.x)+y
    ss = np.sum((y-y.mean())**2)
    return dict(k=float(a/840.**b), beta=float(b), amplitude_at_840=float(a), fitted=pred,
                r_squared=float(1-np.sum((y-pred)**2)/ss) if ss else np.nan,
                rmse=float(np.sqrt(np.mean((y-pred)**2))), status='CONVERGED')


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    path = SOURCE/'ScaleeffectofCE_data_sharing_J.Wang.xlsx'
    meta = json.loads((SOURCE/'figshare_metadata.json').read_text())
    assert hashlib.md5(path.read_bytes()).hexdigest() == meta['files'][0]['computed_md5']
    df = read_workbook(path)
    rows = df[df.city.isin(PUBLISHED)].copy()
    assert len(rows) == 240 and not rows.duplicated(['city', 'day', 'Scale']).any()
    assert rows.CE.notna().all()
    rows['CE_K_per_10pp'] = 10*rows.CE
    rows.to_csv(OUT/'benchmark_input_values.csv', index=False)
    fits, checks, fitted_rows = [], [], []
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.5), constrained_layout=True)
    colors = plt.get_cmap('viridis')
    for col, (city, g) in enumerate(rows.groupby('city', sort=False)):
        xgrid = np.linspace(120, 2760, 300)
        days = list(g.groupby('day', sort=True))
        for i, (day, d) in enumerate(days):
            fit = power_fit(d.Scale, d.CE)
            record = {k:v for k,v in fit.items() if k != 'fitted'}
            fits.append(dict(city=city, series=day, n=len(d), **record))
            for (_, source), pred in zip(d.iterrows(), fit['fitted']):
                fitted_rows.append(dict(city=city, day=day, excel_row=source.excel_row,
                    scale_m=source.Scale, observed_CE_per_1pp=source.CE, fitted_CE_per_1pp=pred,
                    residual_per_1pp=source.CE-pred))
            color=colors(i/max(len(days)-1,1))
            axes[0,col].scatter(d.Scale, d.CE, s=16, color=color)
            axes[0,col].plot(xgrid, fit['k']*xgrid**fit['beta'], lw=1, color=color,
                             label=day.removeprefix('Day'))
        fit = power_fit(g.Scale, g.CE)
        fits.append(dict(city=city, series='all_workbook_dates_pooled', n=len(g),
                         **{k:v for k,v in fit.items() if k != 'fitted'}))
        for key, published in PUBLISHED[city].items():
            checks.append(dict(city=city, series='all_workbook_dates_pooled', parameter=key,
                reconstructed=fit[key], published=published, difference=fit[key]-published,
                matches_published_rounding=round(fit[key],3)==published,
                source='Main paper Fig. 2 inset; printed to three decimals',
                method='unweighted nonlinear least squares, original CE per 1pp, all supplied city dates'))
        axes[1,col].scatter(g.Scale, g.CE, color='#8a9fae', alpha=.45, s=13, label='Workbook estimates')
        axes[1,col].plot(xgrid, fit['k']*xgrid**fit['beta'], color='#174c66', lw=2.5, label='Reconstructed fit')
        p=PUBLISHED[city]
        axes[1,col].plot(xgrid, p['k']*xgrid**p['beta'], '--', color='#cf6b32', lw=1.6, label='Printed equation')
        axes[1,col].set_title(f"Pooled dates: k={fit['k']:.6f}, beta={fit['beta']:.6f}", fontsize=11)
        axes[0,col].set_title(f'{city}: {len(days)} dates, 12 scales')
        axes[0,col].set_ylim(float(g.CE.min())-.005, float(g.CE.max())+(.03 if city=='Sacramento' else .05))
        axes[0,col].legend(title='Date YYMMDD', fontsize=7, ncol=3, loc='upper left')
        axes[1,col].legend(fontsize=8)
        for ax in axes[:,col]:
            ax.set(xlabel='Square side length (m)', ylabel='CE (K per +1 pp canopy)')
            ax.grid(alpha=.18)
            ax.spines[['top','right']].set_visible(False)
    fig.suptitle('Wang benchmark reconstructed from the released workbook',fontsize=15)
    fig.savefig(OUT/'benchmark_comparison.png',dpi=180)
    fig.savefig(OUT/'benchmark_comparison.pdf')
    plt.close(fig)
    pd.DataFrame(fits).to_csv(OUT/'benchmark_fits.csv',index=False)
    pd.DataFrame(checks).to_csv(OUT/'benchmark_comparison.csv',index=False)
    pd.DataFrame(fitted_rows).to_csv(OUT/'benchmark_fitted_values.csv',index=False)
    s1=pd.read_csv(SOURCE/'published_table_s1.csv')
    date_checks=[];weather=[]
    fit_table=pd.DataFrame(fits).set_index(['city','series'])
    for ref in s1.itertuples():
        fit=fit_table.loc[(ref.city,ref.day)]
        for key in ['k','beta','r_squared']:
            published=getattr(ref,key)
            date_checks.append(dict(city=ref.city,day=ref.day,parameter=key,
                reconstructed=fit[key],published=published,difference=fit[key]-published,
                matches_published_rounding=round(fit[key],3)==published,source=f'Table S1 page {ref.pdf_page}'))
        q=rows[(rows.city==ref.city)&(rows.day==ref.day)].iloc[0]
        for key in ['Temperature','Humidity','Wind']:
            published=getattr(ref,key)
            weather.append(dict(city=ref.city,day=ref.day,variable=key,workbook=q[key],
                published=published,difference=q[key]-published,
                matches_at_two_decimals=round(q[key],2)==published,source=f'Table S1 page {ref.pdf_page}'))
    pd.DataFrame(date_checks).to_csv(OUT/'benchmark_per_date_comparison.csv',index=False)
    pd.DataFrame(weather).to_csv(OUT/'benchmark_weather_discrepancies.csv',index=False)
    s3=pd.read_csv(SOURCE/'published_table_s3.csv');scale_checks=[]
    for ref in s3.itertuples():
        y=rows[(rows.city==ref.city)&(rows.Scale==ref.scale_m)].CE.to_numpy()
        for key,value in [('mean_CE',y.mean()),('sd_CE',y.std(ddof=1))]:
            published=getattr(ref,key)
            scale_checks.append(dict(city=ref.city,scale_m=ref.scale_m,statistic=key,workbook_value=value,
                published=published,difference=value-published,matches_at_four_decimals=round(value,4)==published,
                source='Table S3 page 11',method='arithmetic mean or sample SD across all supplied city dates'))
    pd.DataFrame(scale_checks).to_csv(OUT/'benchmark_scale_summary_comparison.csv',index=False)
    report = dict(workbook_version=meta['version'], workbook_md5=meta['files'][0]['computed_md5'],
        source_rows=len(rows), cities=2, date_curves=20, rounding_checks_passed=int(sum(c['matches_published_rounding'] for c in checks)),
        per_date_parameter_checks_passed=int(sum(c['matches_published_rounding'] for c in date_checks)),
        per_date_parameter_checks_total=len(date_checks),
        weather_discrepancy_count=int(sum(not c['matches_at_two_decimals'] for c in weather)),
        scale_summary_discrepancy_count=int(sum(not c['matches_at_four_decimals'] for c in scale_checks)),
        caveats=['Workbook contains estimates, not original imagery or fitting code.',
        'Table S1 per-date parameters and weather, and Table S3 CE summaries checked separately. Conflicting weather/summary values are preserved, not corrected.',
        'Sacramento Day080723 is retained in all-workbook reproduction. The paper also discusses a separate hot-day quadratic fit; not extended here.',
        'Workbook Wind/Humidity columns differ in order between cities; read by name.',
        'No fitted confidence bands are claimed to reproduce the published bands.'])
    (OUT/'benchmark_verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(pd.DataFrame(checks).to_string(index=False))


if __name__ == '__main__':
    run()
