import numpy as np
from southclimate.regional import SPECIES,unit_sphere,null_scores,fold_analysis
from southclimate.core import model


def test_candidate_set_is_fixed_and_new():
    assert len(SPECIES)==len(set(SPECIES))==10
    assert 'Lophura nycthemera' not in SPECIES


def test_sphere_and_null_distance():
    loc=unit_sphere(np.array([0.,1.,5.,179.,-179.]),np.zeros(5))
    y=np.array([1,0,0,0,0]);tr=np.array([0]);te=np.array([1,2])
    scores=null_scores(loc,y,tr,te)
    assert np.isclose(np.linalg.norm(loc,axis=1),1).all()
    assert scores[0]>scores[1]
    assert np.linalg.norm(loc[3]-loc[4])<0.04


def test_comparison_no_global_fit_leak():
    rng=np.random.default_rng(1); X=rng.normal(size=(100,4));y=np.tile([0,1],50)
    groups=np.array([str(i//10) for i in range(100)])
    loc=unit_sphere(np.arange(100)/10,np.zeros(100))
    d=fold_analysis(X,y,groups,loc)
    assert all(0<=f['forest_auc']<=1 for f in d['spatial']['folds'])
    assert all(0<=f['distance_null_auc']<=1 for f in d['random']['folds'])
    assert len(d['spatial']['folds'])==len(d['random']['folds'])==5


def test_gbif_fetch_passes_geography_and_year(monkeypatch,tmp_path):
    from southclimate.gbif import fetch
    seen=[]
    class Response:
        def __init__(self,body): self.body=body
        def json(self):return self.body
        def raise_for_status(self):pass
    class Session:
        def __init__(self):self.headers={}
        def get(self,url,params,timeout):
            seen.append((url,dict(params)))
            if url.endswith('/species/match'):
                return Response({'usageKey':42,'matchType':'EXACT','rank':'SPECIES'})
            return Response({'count':12,'results':[{'key':1}], 'endOfRecords':False})
    monkeypatch.setattr('southclimate.gbif.requests.Session',Session)
    monkeypatch.setattr('southclimate.gbif.time.sleep',lambda _:None)
    m=fetch('Example species',tmp_path/'x.csv',limit=1,kingdom='Animalia',geometry='POLYGON((0 0,1 0,1 1,0 0))',years='1980,2024')
    assert seen[1][1]['geometry'].startswith('POLYGON') and seen[1][1]['year']=='1980,2024'
    assert m['downloaded']==1 and m['total_api_at_query']==12 and m['truncated_at_limit']
