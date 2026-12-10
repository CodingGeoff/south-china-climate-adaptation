"""Random and spatial CV of fixed South China bird candidates and geographic null."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from rasterio.transform import xy
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold
from .core import BOUNDS, SEED, clean_occurrences, build_samples, model, sha256
from .gbif import fetch
from .screening import candidate, input_name, pick, read_four

SPECIES=('Pycnonotus aurigaster','Copsychus saularis','Orthotomus sutorius','Spilopelia chinensis','Acridotheres cristatellus','Prinia inornata','Dendrocitta formosae','Parus minor','Zosterops simplex','Egretta garzetta')
GEOMETRY='POLYGON((103 17,123 17,123 30,103 30,103 17))'


def unit_sphere(lons,lats):
    lon=np.deg2rad(lons);lat=np.deg2rad(lats)
    return np.column_stack((np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)))


def null_scores(locations,y,train,test):
    pres=train[y[train]==1]
    if not len(pres):raise ValueError('No training presences for distance null')
    dist,_=cKDTree(locations[pres]).query(locations[test],k=1)
    # Chord distance on the unit sphere is monotone in great-circle distance.
    return -dist


def fold_analysis(X,y,groups,locations):
    output={}
    for name,splits in (
        ('spatial',GroupKFold(n_splits=5).split(X,y,groups)),
        ('random',StratifiedKFold(n_splits=5,shuffle=True,random_state=SEED).split(X,y))):
        rows=[]
        for n,(tr,te) in enumerate(splits,1):
            row={'fold':n,'train_presence':int(np.sum(y[tr]==1)),'test_presence':int(np.sum(y[te]==1)),'test_background':int(np.sum(y[te]==0))}
            if len(np.unique(y[tr]))<2 or len(np.unique(y[te]))<2:
                row.update(status='single_class',forest_auc=None,distance_null_auc=None)
            else:
                m=model('forest');m.fit(X[tr],y[tr]);p=m.predict_proba(X[te])[:,1]
                row.update(status='ok',forest_auc=float(roc_auc_score(y[te],p)),distance_null_auc=float(roc_auc_score(y[te],null_scores(locations,y,tr,te))))
            rows.append(row)
        output[name]={'folds':rows}
        for field in ('forest_auc','distance_null_auc'):
            vals=[r[field] for r in rows]
            output[name]['mean_'+field]=float(np.mean(vals)) if all(v is not None for v in vals) else None
    return output


def fetch_all(folder):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    for sp in SPECIES:
        try:
            meta=fetch(sp,folder/(input_name(sp)+'.csv'),limit=5000,kingdom='Animalia',geometry=GEOMETRY,years='1980,2024')
            print(sp,meta['downloaded'],'/',meta['total_api_at_query'],'truncated',meta['truncated_at_limit'],flush=True)
        except Exception as e:
            print(sp,'fetch failed:',type(e).__name__,str(e),flush=True)


def run(folder,current,future,out):
    folder=Path(folder);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    cur,_,tf,_=read_four(current,future)
    summaries=[];samples={}
    for sp in SPECIES:
        path=folder/(input_name(sp)+'.csv')
        try:
            summary,(X,y,groups,hold)=candidate(cur,tf,path,sp)
            cells,_=clean_occurrences(path,tf,cur.shape[:2]);X2,y2,g2,pc,bg=build_samples(cur,tf,cells)
            if not (np.array_equal(X,X2) and np.array_equal(y,y2) and np.array_equal(groups,g2)):
                raise ValueError('Nonreproducible sample construction')
            coords=np.vstack((pc,bg));lon,lat=xy(tf,coords[:,0],coords[:,1],offset='center');locations=unit_sphere(lon,lat)
            cv=fold_analysis(X[~hold],y[~hold],groups[~hold],locations[~hold])
            meta=json.loads(path.with_suffix('.meta.json').read_text(encoding='utf-8'))
            summary['comparison']=cv
            summary['fetch']={k:meta[k] for k in ('total_api_at_query','downloaded','truncated_at_limit','queried_utc','query_geometry','query_years')}
            if summary['cv_mean_auc'] is not None and not np.isclose(summary['cv_mean_auc'],cv['spatial']['mean_forest_auc'],rtol=1e-12,atol=1e-12):
                raise ValueError('Mismatch in GroupKFold results')
            summaries.append(summary);samples[sp]=(X,y,groups,hold,locations)
            print(sp,'spatial',summary['cv_mean_auc'],'random',cv['random']['mean_forest_auc'],'null',cv['spatial']['mean_distance_null_auc'],'gate',summary['cv_gate_passed'],flush=True)
        except (ValueError,OSError,KeyError) as e:
            summaries.append({'species':sp,'error':str(e)});print(sp,'FAILED:',str(e),flush=True)
    chosen=pick(summaries);X,y,groups,hold,locations=samples[chosen['species']]
    tr=np.flatnonzero(~hold);te=np.flatnonzero(hold)
    hp=int(np.sum(y[te]==1));hb=int(np.sum(y[te]==0));h={'presence':hp,'background':hb,'blocks':len(set(groups[hold])),'forest_auc':None,'distance_null_auc':None,'passed':False}
    if hp>0 and hb>0:
        m=model('forest');m.fit(X[tr],y[tr]);h['forest_auc']=float(roc_auc_score(y[te],m.predict_proba(X[te])[:,1]));h['distance_null_auc']=float(roc_auc_score(y[te],null_scores(locations,y,tr,te)));h['passed']=bool(hp>=5 and h['forest_auc']>=.70)
    data={'protocol':'PROTOCOL.md','species_order':list(SPECIES),'seed':SEED,'bounds':list(BOUNDS),'samples':'GBIF CN geometry/year filter, first up to 5000 records; dynamic snapshot','candidates':summaries,'selected':chosen['species'],'selection':'highest passing mean spatial CV AUC; otherwise highest evaluable mean for descriptive analysis','holdout':h,'both_gates_passed':bool(chosen['cv_gate_passed'] and h['passed']),'caveats':['two prior species-selection rounds and same-region holdout viewed','GBIF API cap and order bias','unbuffered blocks, same-source holdout, not independent survey','distance null not correction or calibrated AUC','random and spatial CV target different prediction tasks','no inference of migration or probability of occurrence'],'climate_hashes':{**{f'BIO{b}':sha256(Path(current)/f'wc2.1_10m_bio_{b}.tif') for b in (1,6,12,14)},'future':sha256(future)}}
    (out/'regional_results.json').write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'selected':chosen['species'],'holdout':h,'both_gates_passed':data['both_gates_passed']},indent=2))


def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
    f=sub.add_parser('fetch');f.add_argument('--folder',default='data/raw/regional')
    r=sub.add_parser('run');r.add_argument('--folder',default='data/raw/regional');r.add_argument('--current',default='data/climate/current');r.add_argument('--future',default='data/climate/future/bcc_ssp245_2041_2060.tif');r.add_argument('--output',default='outputs/regional')
    a=p.parse_args()
    if a.cmd=='fetch':fetch_all(a.folder)
    else:run(a.folder,a.current,a.future,a.output)

if __name__=='__main__':main()
