"""Subsequent-year, same-source comparison for the selected study species."""
import argparse
import json
from pathlib import Path
import numpy as np
from rasterio.transform import xy
from sklearn.metrics import roc_auc_score,average_precision_score
from .core import SEED,clean_occurrences,build_samples,model,sha256
from .gbif import fetch
from .regional import GEOMETRY,unit_sphere,null_scores
from .screening import input_name,read_four

SPECIES='Orthotomus sutorius'


def disjoint_sample(valid,train_cells,new_cells,n_background=2000,seed=SEED):
    training=set(map(tuple,np.asarray(train_cells).reshape(-1,2).tolist()))
    all_new=set(map(tuple,np.asarray(new_cells).reshape(-1,2).tolist()))
    eligible=sorted(c for c in all_new if c not in training and valid[c])
    candidates=np.array([x for x in np.argwhere(valid) if tuple(x) not in training and tuple(x) not in all_new],dtype=int).reshape(-1,2)
    rng=np.random.default_rng(seed)
    bg=candidates[rng.choice(len(candidates),min(n_background,len(candidates)),replace=False)]
    return np.array(eligible,dtype=int).reshape(-1,2),bg


def run(folder,old,current,future,out):
    folder=Path(folder);old=Path(old);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    curr,_,tf,_=read_four(current,future)
    oldpath=old/(input_name(SPECIES)+'.csv');newpath=folder/(input_name(SPECIES)+'_2025.csv')
    oldcells,oldstats=clean_occurrences(oldpath,tf,curr.shape[:2]);X,y,groups,pc,bg=build_samples(curr,tf,oldcells)
    newcells,newstats=clean_occurrences(newpath,tf,curr.shape[:2],year_min=2025,year_max=2025)
    valid=np.isfinite(curr).all(axis=2)
    testp,testb=disjoint_sample(valid,np.vstack((pc,bg)),newcells)
    output={'protocol':'PROTOCOL.md#后续年份比较','species':SPECIES,'training_years':'1980–2024','test_year':2025,'old_input_sha256':sha256(oldpath),'new_input_sha256':sha256(newpath),'old_cleaning':oldstats,'new_cleaning':newstats,'train_presence':len(pc),'train_background':len(bg),'test_presence':len(testp),'test_background':len(testb),'forest_auc':None,'forest_average_precision':None,'distance_null_auc':None,'status':'insufficient_test_samples','note':'Later observations, same aggregator; not independently collected presence-absence survey. Excludes all training cells.'}
    meta=json.loads(newpath.with_suffix('.meta.json').read_text(encoding='utf-8'))
    output['fetch']={k:meta[k] for k in ('total_api_at_query','downloaded','truncated_at_limit','queried_utc','query_geometry','query_years')}
    if len(testp)>0 and len(testb)>0:
        cells=np.vstack((pc,bg,testp,testb));lo,la=xy(tf,cells[:,0],cells[:,1],offset='center');loc=unit_sphere(lo,la)
        ty=np.r_[np.ones(len(testp),dtype=int),np.zeros(len(testb),dtype=int)]
        testX=curr[np.r_[testp[:,0],testb[:,0]],np.r_[testp[:,1],testb[:,1]]]
        m=model('forest');m.fit(X,y);score=m.predict_proba(testX)[:,1]
        ntrain=len(y);combined_y=np.r_[y,ty];tr=np.arange(ntrain);te=np.arange(ntrain,len(combined_y))
        output.update(forest_auc=float(roc_auc_score(ty,score)),forest_average_precision=float(average_precision_score(ty,score)),distance_null_auc=float(roc_auc_score(ty,null_scores(loc,combined_y,tr,te))),status='ok' if len(testp)>=5 else 'fewer_than_five_test_presences')
    (out/'temporal_results.json').write_text(json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:output[k] for k in ('train_presence','train_background','test_presence','test_background','forest_auc','forest_average_precision','distance_null_auc','status')},indent=2))


def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
    f=sub.add_parser('fetch');f.add_argument('--folder',default='data/raw/temporal')
    r=sub.add_parser('run');r.add_argument('--folder',default='data/raw/temporal');r.add_argument('--old',default='data/raw/regional');r.add_argument('--current',default='data/climate/current');r.add_argument('--future',default='data/climate/future/bcc_ssp245_2041_2060.tif');r.add_argument('--output',default='outputs/temporal')
    a=p.parse_args()
    if a.cmd=='fetch':
        path=Path(a.folder)/(input_name(SPECIES)+'_2025.csv');m=fetch(SPECIES,path,limit=5000,kingdom='Animalia',geometry=GEOMETRY,years='2025,2025');print('downloaded',m['downloaded'],'of',m['total_api_at_query'],'truncated',m['truncated_at_limit'])
    else:run(a.folder,a.old,a.current,a.future,a.output)

if __name__=='__main__':main()
