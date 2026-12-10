import numpy as np
from southclimate.temporal import disjoint_sample


def test_temporal_positives_and_background_are_disjoint_from_training():
    valid=np.ones((5,5),dtype=bool)
    train=np.array([[0,0],[0,1],[0,2]])
    new=np.array([[0,0],[1,0],[1,1]])
    a,b=disjoint_sample(valid,train,new,n_background=8)
    a,b=set(map(tuple,a)),set(map(tuple,b));old=set(map(tuple,train));newset=set(map(tuple,new))
    assert a=={(1,0),(1,1)} and not (a&old or b&old or b&newset or a&b)
    _,b2=disjoint_sample(valid,train,new,n_background=8)
    assert b==set(map(tuple,b2))


def test_empty_eligible_is_supported():
    valid=np.ones((2,2),dtype=bool)
    a,b=disjoint_sample(valid,[[0,0]],[[0,0]])
    assert a.shape==(0,2) and b.shape==(3,2)
