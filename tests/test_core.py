import csv
import numpy as np
import pytest
from rasterio.transform import from_origin
from southclimate.core import clean_occurrences, build_samples, evaluate, gate, novelty_mask, model


def write_occ(path,rows):
    fields=['decimalLongitude','decimalLatitude','year','establishmentMeans','occurrenceStatus','coordinateUncertaintyInMeters']
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)


def test_clean_deduplicates_and_logs_unknown(tmp_path):
    p=tmp_path/'x.csv';r={'decimalLongitude':'103.2','decimalLatitude':'29.9','year':'2000','establishmentMeans':'','occurrenceStatus':'PRESENT','coordinateUncertaintyInMeters':''};write_occ(p,[r,r])
    cells,log=clean_occurrences(p,from_origin(103,30,.1,.1),(130,200))
    assert len(cells)==1 and log['duplicate_cell']==1 and log['unknown_establishment_retained']==2


def test_clean_excludes_explicit_managed_and_invalid(tmp_path):
    p=tmp_path/'x.csv';r={'decimalLongitude':'104','decimalLatitude':'29','year':'2000','establishmentMeans':'MANAGED','occurrenceStatus':'PRESENT','coordinateUncertaintyInMeters':'1'}
    write_occ(p,[r,{**r,'establishmentMeans':'','coordinateUncertaintyInMeters':'-1'},{**r,'establishmentMeans':'','occurrenceStatus':'ABSENT'}])
    cells,log=clean_occurrences(p,from_origin(103,30,.1,.1),(130,200))
    assert len(cells)==0 and log['non_native_or_managed']==1 and log['poor_uncertainty']==1 and log['explicit_absent']==1


def test_novelty_is_univariate_range_only():
    ref=np.array([[0,0],[1,1]])
    assert novelty_mask(ref,np.array([[.5,.9],[1.1,.1],[-.1,.5]])).tolist()==[False,True,True]


def test_background_never_overlaps_occurrence_cells():
    cur=np.ones((20,20,2));cells=np.array([(i,j) for i in range(5) for j in range(5)])
    _,y,_,p,b=build_samples(cur,from_origin(103,30,.1,.1),cells,n_background=50)
    assert not set(map(tuple,p)) & set(map(tuple,b)); assert sum(y)==25


def test_insufficient_data_refuses():
    with pytest.raises(ValueError,match='Fewer than 20'):
        build_samples(np.ones((4,4,2)),from_origin(103,30,.1,.1),np.array([[0,0]]))


def test_spatial_cv_has_five_folds_and_groups():
    rng=np.random.default_rng(1); X=rng.normal(size=(120,2));y=np.array([0,1]*60);g=np.repeat(np.arange(6),20)
    folds=evaluate(X,y,g);assert len(folds)==5 and all(z['status']=='ok' for z in folds)


def test_gate_rejects_bad_folds():
    assert gate([{'status':'single_class'}]*5)[0] is False
    fold={'status':'ok','test_presence':5,'models':{'forest':{'auc':.8}}}
    assert gate([fold]*5)[0] is True
    assert gate([{**fold,'test_presence':4}]*5)[0] is False
    assert gate([{**fold,'models':{'forest':{'auc':.4}}}]*5)[0] is False


def test_bad_model_name():
    with pytest.raises(ValueError):model('unknown')
