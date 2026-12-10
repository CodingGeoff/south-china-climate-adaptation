import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
import numpy as np
import rasterio
from rasterio.windows import from_bounds, transform as window_transform
from rasterio.transform import rowcol, xy
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, average_precision_score

BOUNDS = (103,17,123,30)  # demonstration rectangle; NOT an administrative boundary or accessible area
SEED=2026


def sha256(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for x in iter(lambda:f.read(1024*1024),b''): h.update(x)
    return h.hexdigest()


def same_grid(a,b):
    return a.crs == b.crs and a.width == b.width and a.height == b.height and a.transform.almost_equals(b.transform)


def read_climate(current1,current12,future,bounds=BOUNDS):
    with rasterio.open(current1) as a, rasterio.open(current12) as b, rasterio.open(future) as c:
        if a.crs is None or a.crs.to_epsg()!=4326: raise ValueError('Only EPSG:4326 climate grids are supported')
        if not same_grid(a,b) or not same_grid(a,c): raise ValueError('Current and future grids must align exactly; no implicit resampling')
        if c.count < 12: raise ValueError('Future stack needs WorldClim BIO1 and BIO12 bands')
        if any(v != 1.0 for ds in (a,b,c) for v in ds.scales) or any(v != 0.0 for ds in (a,b,c) for v in ds.offsets):
            raise ValueError('Nontrivial raster scale/offset; inspect source before proceeding')
        w=from_bounds(*bounds, transform=a.transform).round_offsets().round_lengths()
        if w.col_off < 0 or w.row_off < 0 or w.col_off+w.width>a.width or w.row_off+w.height>a.height: raise ValueError('Bounds outside raster')
        def read(ds,band):
            return ds.read(band,window=w,masked=True).astype('float64').filled(np.nan)
        cur=np.stack([read(a,1),read(b,1)],axis=-1)
        fut=np.stack([read(c,1),read(c,12)],axis=-1)
        return cur, fut, window_transform(w,a.transform), a.crs


def clean_occurrences(csv_path, transform, shape, bounds=BOUNDS, year_min=1980, year_max=2024, max_uncertainty=10000):
    """Conservative auto-exclusions; unknown provenance is retained but flagged, never certified wild."""
    counts=Counter(); seen=set(); cells=[]
    with open(csv_path, encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            counts['input']+=1
            try:
                lon=float(r['decimalLongitude']); lat=float(r['decimalLatitude']); year=int(r['year'])
            except (KeyError,ValueError,TypeError): counts['missing_coordinate_or_year']+=1; continue
            if not np.isfinite(lon) or not np.isfinite(lat) or not (bounds[0]<=lon<bounds[2] and bounds[1]<lat<=bounds[3]): counts['outside_bounds']+=1;continue
            if not year_min<=year<=year_max: counts['outside_year']+=1;continue
            if r.get('occurrenceStatus','').upper() == 'ABSENT': counts['explicit_absent']+=1;continue
            est=r.get('establishmentMeans','').strip().upper()
            if est in {'MANAGED','CULTIVATED','CAPTIVE','INTRODUCED','INVASIVE','NATURALISED','NATURALIZED'}: counts['non_native_or_managed']+=1;continue
            if not est: counts['unknown_establishment_retained']+=1
            uncertainty=r.get('coordinateUncertaintyInMeters','').strip()
            if uncertainty:
                try: u=float(uncertainty)
                except ValueError: counts['bad_uncertainty']+=1;continue
                if not np.isfinite(u) or u<0 or u>max_uncertainty: counts['poor_uncertainty']+=1;continue
            else: counts['unknown_uncertainty_retained']+=1
            row,col=rowcol(transform,lon,lat); row=int(row);col=int(col)
            if row<0 or col<0 or row>=shape[0] or col>=shape[1]: counts['outside_grid']+=1;continue
            if (row,col) in seen: counts['duplicate_cell']+=1;continue
            seen.add((row,col));cells.append((row,col));counts['retained_grid_cells']+=1
    return np.array(cells,dtype=int).reshape(-1,2),dict(counts)


def build_samples(cur,transform,cells,n_background=2000,seed=SEED,block_degrees=2.0):
    valid=np.isfinite(cur).all(axis=2)
    cells=np.array([x for x in cells if valid[tuple(x)]], dtype=int).reshape(-1,2)
    if len(cells)<20: raise ValueError('Fewer than 20 presence cells with valid climate; refuse to fit')
    candidates=np.argwhere(valid); excluded=set(map(tuple,cells.tolist()))
    candidates=np.array([v for v in candidates if tuple(v) not in excluded],dtype=int).reshape(-1,2)
    if len(candidates)<2: raise ValueError('Insufficient valid background')
    rng=np.random.default_rng(seed); bg=candidates[rng.choice(len(candidates),min(n_background,len(candidates)),replace=False)]
    sample=np.vstack((cells,bg)); X=cur[sample[:,0],sample[:,1]]; y=np.r_[np.ones(len(cells),int),np.zeros(len(bg),int)]
    lon,lat=xy(transform,sample[:,0],sample[:,1],offset='center'); lon=np.asarray(lon);lat=np.asarray(lat)
    gx=np.floor((lon-BOUNDS[0])/block_degrees).astype(int); gy=np.floor((lat-BOUNDS[1])/block_degrees).astype(int)
    groups=np.array([f'{a}_{b}' for a,b in zip(gx,gy)])
    return X,y,groups,cells,bg


def model(name):
    if name=='logistic': return make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000,random_state=SEED))
    if name=='forest': return RandomForestClassifier(n_estimators=200,min_samples_leaf=5,max_features=1.0,random_state=SEED,n_jobs=1)
    raise ValueError(name)


def evaluate(X,y,groups,k=5):
    if len(set(groups))<k: raise ValueError('Too few occupied blocks for requested spatial CV')
    fold_rows=[]
    for fold,(train,test) in enumerate(GroupKFold(n_splits=k).split(X,y,groups),start=1):
        row={'fold':fold,'train_presence':int(sum(y[train]==1)),'test_presence':int(sum(y[test]==1)),'test_background':int(sum(y[test]==0)),'train_blocks':len(set(groups[train])),'test_blocks':len(set(groups[test]))}
        if len(set(y[train]))<2 or len(set(y[test]))<2:
            row['status']='single_class'; row['models']={};fold_rows.append(row);continue
        row['status']='ok';row['models']={}
        for name in ('logistic','forest'):
            m=model(name);m.fit(X[train],y[train]);pred=m.predict_proba(X[test])[:,1]
            row['models'][name]={'auc':float(roc_auc_score(y[test],pred)), 'average_precision':float(average_precision_score(y[test],pred))}
        fold_rows.append(row)
    return fold_rows


def novelty_mask(reference, target):
    """Univariate outside training range flag; not MESS nor multivariate novelty."""
    low=np.min(reference,axis=0);high=np.max(reference,axis=0)
    return np.any((target < low) | (target > high),axis=-1)


def predict_grid(m,arr):
    valid=np.isfinite(arr).all(axis=2);out=np.full(valid.shape,np.nan);out[valid]=m.predict_proba(arr[valid])[:,1];return out


def gate(folds,min_mean_auc=0.70):
    # Fixed, explicitly project-management thresholds, NOT statistical significance or validation guarantee.
    if len(folds)!=5 or any(x['status']!='ok' for x in folds): return False,'At least one fold lacks both classes.'
    if any(x['test_presence']<5 for x in folds):return False,'At least one fold has fewer than five presence cells.'
    scores=[x['models']['forest']['auc'] for x in folds]
    if np.mean(scores)<min_mean_auc or min(scores)<0.5:return False,'Spatial CV gate failed: mean AUC < 0.70 or some fold < 0.50.'
    return True,'Exploratory CV gate passed; independent field validation still required.'
