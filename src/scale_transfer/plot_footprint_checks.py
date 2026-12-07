"""Visualize support only; no empirical cooling estimates."""
import json,os
os.environ.setdefault('MPLCONFIGDIR','/private/tmp/scale_transfer_mpl')
import numpy as np
import scipy.sparse as sp
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .inventory import OUT
from .footprint_checks import CACHE,block_sum
from .footprint_candidate import candidate_support


def run():
    fig,axes=plt.subplots(2,4,figsize=(15.5,9.4))
    fig.subplots_adjust(top=.88,bottom=.07,left=.06,right=.99,wspace=.25,hspace=.35)
    for row,(city,orbit) in enumerate([('phoenix',28024),('atlanta',27835)]):
        meta=json.loads((CACHE/f'{city}_grid.json').read_text());matrix=sp.load_npz(CACHE/f'{city}_area_mapping.npz')
        with np.load(CACHE/f'{city}_{orbit}_common_support.npz',allow_pickle=False) as z:
            active=z['source_active'];common=z['keep_base_grid']
        area=np.asarray(matrix@active.astype(float)).reshape(meta['shape'])
        ref=np.asarray(matrix@np.ones(matrix.shape[1])).reshape(meta['shape'])
        option,_=candidate_support(area,ref)
        big=block_sum(area,36)>=.9*2520**2-1e-6
        bigmask=np.repeat(np.repeat(big,36,axis=0),36,axis=1)
        xmin,ymin=np.asarray(meta['grid_min_index'])*.07;ny,nx=meta['shape'];extent=[xmin,xmin+nx*.07,ymin,ymin+ny*.07]
        maps=[area/4900,area*bigmask/4900,area*common/4900,area*option/4900]
        titles=['Available native support',f'2520 m before matching\nWhole-square 90%: {int(big.sum())} units',
            'Draft all-scale common support\n0 km² retained',f'Alternative support — not adopted\n{(area*option).sum()/1e6:.1f} km² retained']
        for ax,a,title in zip(axes[row],maps,titles):
            ax.imshow(np.ma.masked_where(a<=0,a),origin='lower',extent=extent,vmin=0,vmax=1,cmap='Blues',interpolation='nearest')
            ax.set_title(title,fontsize=10)
            ax.set(xlabel='UTM easting (km)');ax.set_aspect('equal')
        axes[row,0].set_ylabel(f'{city.title()} orbit {orbit}\nUTM northing (km)')
    fig.suptitle('Common-footprint audit of two representative acquisitions',fontsize=15,y=.98)
    fig.savefig(OUT/'common_footprint_audit.png',dpi=160);plt.close(fig)


if __name__=='__main__':run()
