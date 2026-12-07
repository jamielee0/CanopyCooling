"""Bounded visual shoreline alignment checks on two accepted 2023 acquisitions.

Sites and raster windows are selected/frozen from land cover and raster headers
before any temperature window is read. No canopy slope or registration fit.
"""
import json
import os
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import Window,from_bounds
from rasterio.warp import reproject,Resampling
from scipy.ndimage import label,binary_dilation,binary_erosion
from shapely.geometry import shape,mapping
from shapely.ops import transform as geom_transform
from shapely import make_valid
from pyproj import Transformer
from .inventory import ROOT,OUT,EXEC,current_path,digest
os.environ.setdefault('MPLCONFIGDIR','/private/tmp/scale_transfer_mpl')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

CHECK=EXEC/'checkpoint1_checks'
CACHE=ROOT/'outputs/v6_2/scientific/scale_transfer_20261124/alignment'
SELECTION=[('phoenix',28024),('atlanta',27835)]


def shoreline_scores(temp,water):
    edge=binary_dilation(water)^binary_erosion(water)
    gy,gx=np.gradient(temp);gradient=np.hypot(gx,gy)
    er,ec=np.where(edge);safe=(er>2)&(er<temp.shape[0]-3)&(ec>2)&(ec<temp.shape[1]-3)
    er,ec=er[safe],ec[safe]
    for dy in [-1,0,1]:
        for dx in [-1,0,1]:
            safe=np.isfinite(gradient[er+dy,ec+dx]);er,ec=er[safe],ec[safe]
    score=np.array([[np.mean(gradient[er+dy,ec+dx]) if len(er) else np.nan for dx in [-1,0,1]] for dy in [-1,0,1]])
    return score,len(er)


def water_on_grid(path,transform,crs,shape_out):
    """Area average categorical reference water; never resample LST."""
    with rasterio.open(path) as d:
        raw=d.read(1);valid=(raw!=d.nodata) if d.nodata is not None else np.ones(raw.shape,bool)
        a=np.where(valid,(raw==11).astype(np.float32),np.nan)
        dest=np.full(shape_out,np.nan,np.float32)
        reproject(a,dest,src_transform=d.transform,src_crs=d.crs,src_nodata=np.nan,
            dst_transform=transform,dst_crs=crs,dst_nodata=np.nan,resampling=Resampling.average)
    return dest


def prepare():
    CACHE.mkdir(parents=True,exist_ok=True)
    dest=CHECK/'alignment_input_freeze.json'
    if dest.exists():return json.loads(dest.read_text())
    records=[]
    for city,orbit in SELECTION:
        manifest_path=ROOT/f'docs/v2/v6_2/execution/{city}_execution_manifest.json'
        manifest=json.loads(manifest_path.read_text())
        cover=current_path(manifest['context_paths']['land_cover'])
        cover21=current_path(manifest['context_paths']['impervious_validity'])
        geom=make_valid(shape(manifest['domain']))
        with rasterio.open(cover) as d:
            g=geom_transform(Transformer.from_crs(4326,d.crs,always_xy=True).transform,geom)
            raw=d.read(1);inside=geometry_mask([mapping(g)],out_shape=d.shape,transform=d.transform,invert=True)
            components,n=label((raw==11)&inside)
            counts=np.bincount(components.ravel());counts[0]=0;chosen=int(counts.argmax())
            rr,cc=np.where(components==chosen)
            # Actual component pixel nearest its centroid, not a dry centroid of a curved lake.
            j=np.argmin((rr-rr.mean())**2+(cc-cc.mean())**2)
            cx,cy=d.xy(int(rr[j]),int(cc[j]));source_crs=d.crs
            water_pixels=int(counts[chosen])
        thermal=current_path(manifest['thermal_root'])
        candidates=[]
        for p in sorted(thermal.glob(f'ECOv002_L2T_LSTE_{orbit:05d}_*_LST.tif')):
            parts=p.name.split('_')
            with rasterio.open(p) as t:
                x,y=Transformer.from_crs(source_crs,t.crs,always_xy=True).transform(cx,cy)
                if t.bounds.left<x<t.bounds.right and t.bounds.bottom<y<t.bounds.top:
                    margin=min(x-t.bounds.left,t.bounds.right-x,y-t.bounds.bottom,t.bounds.top-y)
                    candidates.append((margin,parts[5],p,x,y))
        if not candidates:raise ValueError(f'No accepted scene covers the predictor-selected site: {city}')
        _,tile,reference,x,y=max(candidates,key=lambda v:(v[0],v[1]))
        # Preserve the historical latest revision per scene/tile, then composite in time order.
        paths={}
        for p in thermal.glob(f'ECOv002_L2T_LSTE_{orbit:05d}_*_{tile}_*_LST.tif'):
            parts=p.name.split('_');key=parts[4];priority=(int(parts[7]),int(parts[8]))
            if key not in paths or priority>paths[key][0]:paths[key]=(priority,p)
        sources=sorted([v[1] for v in paths.values()])
        with rasterio.open(reference) as d:
            row,col=d.index(x,y)
            window=Window(max(0,col-64),max(0,row-64),128,128).intersection(Window(0,0,d.width,d.height))
            assert d.transform.a==70 and d.transform.e==-70
            transform=d.window_transform(window)
            spec=dict(crs=str(d.crs),transform=list(transform)[:6],window=[int(window.col_off),int(window.row_off),int(window.width),int(window.height)])
        files=[cover,cover21,manifest_path]
        for p in sources:
            files.extend([p,Path(str(p).replace('_LST.tif','_QC.tif')),Path(str(p).replace('_LST.tif','_cloud.tif'))])
        lon,lat=Transformer.from_crs(source_crs,4326,always_xy=True).transform(cx,cy)
        records.append(dict(city=city,orbit=orbit,tile=tile,reference_water_pixels=water_pixels,
            selection='largest connected NLCD 2024 water component inside frozen city domain; nearest component pixel to centroid',
            site_longitude=lon,site_latitude=lat,reference_2024=str(cover.relative_to(ROOT)),reference_2021=str(cover21.relative_to(ROOT)),
            lst_sources=[str(p.relative_to(ROOT)) for p in sources],**spec,
            files={str(p.relative_to(ROOT)):digest(p) for p in files}))
    result=dict(created_utc=datetime.now(timezone.utc).isoformat(),thermal_window_values_opened=False,
        purpose='representative alignment diagnostic only',registration_shifts_pixels=[-1,0,1],sites=records)
    dest.write_text(json.dumps(result,indent=2)+'\n')
    print('Frozen two shoreline sites before temperature access.',flush=True)
    return result


def run():
    from affine import Affine
    cfg=prepare();summaries=[];shift_rows=[]
    access=CHECK/'alignment_thermal_access.json'
    if not access.exists():access.write_text(json.dumps(dict(started_utc=datetime.now(timezone.utc).isoformat(),
        access='only frozen native LST windows for visual alignment; no canopy model or new acquisition',
        windows=[dict(city=r['city'],orbit=r['orbit'],window=r['window'],sources=r['lst_sources']) for r in cfg['sites']]),indent=2)+'\n')
    for r in cfg['sites']:
        for name,h in r['files'].items():assert digest(ROOT/name)==h
        win=Window(*r['window']);tr=Affine(*r['transform']);shape_out=(int(win.height),int(win.width))
        temp=np.full(shape_out,np.nan);cloud_any=np.zeros(shape_out,bool)
        for name in r['lst_sources']:
            arrays={}
            for key in ['LST','QC','cloud']:
                p=ROOT/name.replace('_LST.tif',f'_{key}.tif')
                with rasterio.open(p) as d:
                    assert str(d.crs)==r['crs'] and d.window_transform(win)==tr
                    a=d.read(1,window=win,masked=True).astype(float).filled(np.nan)
                    arrays[key]=a*d.scales[0]+d.offsets[0]
            good=np.isfinite(arrays['LST'])&(arrays['LST']>0)&np.isfinite(arrays['QC'])&((np.nan_to_num(arrays['QC'],nan=3).astype(np.uint32)&3)<=1)&(arrays['cloud']==0)
            temp[good]=arrays['LST'][good]
            cloud_any|=np.isfinite(arrays['cloud'])&(arrays['cloud']!=0)
        temp[cloud_any]=np.nan
        refs={year:water_on_grid(ROOT/r[f'reference_{year}'],tr,r['crs'],shape_out) for year in [2021,2024]}
        water=refs[2024]>=.5
        score,n_shoreline=shoreline_scores(temp,water)
        for iy,dy in enumerate([-1,0,1]):
            for ix,dx in enumerate([-1,0,1]):
                shift_rows.append(dict(city=r['city'],orbit=r['orbit'],reference_shift_east_pixels=dx,
                    reference_shift_south_pixels=dy,common_shoreline_samples=n_shoreline,
                    mean_local_LST_gradient_K_per_native_pixel=score[iy,ix],interpretation='descriptive edge diagnostic; not a registration estimator or pass rule'))
        finite=np.isfinite(temp);vmin,vmax=np.nanquantile(temp,[.02,.98])-273.15
        fig,axes=plt.subplots(1,3,figsize=(14,4.5),constrained_layout=True)
        extent=[tr.c/1000,(tr.c+win.width*70)/1000,(tr.f-win.height*70)/1000,tr.f/1000]
        xx=(tr.c+(np.arange(shape_out[1])+.5)*70)/1000;yy=(tr.f-(np.arange(shape_out[0])+.5)*70)/1000
        axes[0].imshow(refs[2024],cmap='Blues',vmin=0,vmax=1,extent=extent,interpolation='nearest')
        axes[0].contour(xx,yy,refs[2021],levels=[.5],colors=['#e88822'],linewidths=.8)
        axes[0].set_title('2024 reference water\nOrange: 2021 shoreline')
        im=axes[1].imshow(temp-273.15,cmap='inferno',vmin=vmin,vmax=vmax,extent=extent,interpolation='nearest')
        axes[1].contour(xx,yy,refs[2024],levels=[.5],colors=['cyan'],linewidths=.7)
        axes[1].set_title('Native ECOSTRESS temperature\nCyan: 2024 shoreline, no correction')
        fig.colorbar(im,ax=axes[1],label='Surface temperature (°C)',shrink=.8)
        sim=axes[2].imshow(score,origin='upper',cmap='viridis')
        for i in range(3):
            for j in range(3):axes[2].text(j,i,f'{score[i,j]:.2f}',ha='center',va='center',
                color='black' if score[i,j]>(np.nanmin(score)+np.nanmax(score))/2 else 'white')
        axes[2].set(xticks=[0,1,2],xticklabels=['−1','0','+1'],yticks=[0,1,2],yticklabels=['−1','0','+1'],
            xlabel='Reference shift east (70 m pixels)',ylabel='Reference shift south (70 m pixels)',
            title=f'Thermal gradient (K / native pixel)\nSame {n_shoreline} shoreline samples')
        for ax in axes[:2]:ax.set(xlabel='UTM easting (km)',ylabel='UTM northing (km)')
        fig.suptitle(f"{r['city'].title()}, orbit {r['orbit']}: representative shoreline alignment",fontsize=14)
        image_path=OUT/f"alignment_{r['city']}.png"
        fig.savefig(image_path,dpi=160);plt.close(fig)
        visual_status='PENDING'
        visual_record=CHECK/'visual_review.json'
        if visual_record.exists():
            inspected=json.loads(visual_record.read_text()).get('inspected_images',{})
            if inspected.get(str(image_path.relative_to(ROOT)))==digest(image_path):
                visual_status='COMPLETED_REUSED_IDENTICAL_IMAGE_REVIEW'
        np.savez_compressed(CACHE/f"{r['city']}_{r['orbit']}_alignment_window.npz",LST_K=temp,reference_water_2024=refs[2024],reference_water_2021=refs[2021])
        summaries.append(dict(city=r['city'],orbit=r['orbit'],site_longitude=r['site_longitude'],site_latitude=r['site_latitude'],
            native_window_cells=temp.size,finite_QA_clear_cells=int(finite.sum()),clear_fraction=float(finite.mean()),
            fixed_shoreline_samples=n_shoreline,reference_vintages='2021 and 2024; acquisition is 2023',
            nominal_gradient=score[1,1],largest_neighbor_gradient=float(np.nanmax(score)),
            correction_applied=False,empirical_canopy_models_fitted=False,
            visual_review=visual_status,limitations='shoreline temperature contrast and reference-vintage changes limit subpixel inference; two windows do not validate every cell or date'))
        print(f"Alignment window {r['city']}: {finite.sum()}/{temp.size} QA-clear native pixels; {n_shoreline} common shoreline samples",flush=True)
    pd.DataFrame(summaries).to_csv(OUT/'alignment_checks.csv',index=False)
    pd.DataFrame(shift_rows).to_csv(OUT/'alignment_shift_diagnostics.csv',index=False)


if __name__=='__main__':run()
