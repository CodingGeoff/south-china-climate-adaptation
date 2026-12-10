import json
from pathlib import Path
import numpy as np
from southclimate.screening import pick
from southclimate.report import render


def test_published_aggregates_match_selection_and_fold_statistics():
    data=json.loads(Path('assets/十物种空间评估.json').read_text(encoding='utf-8'))
    assert len(data['candidates'])==10
    assert pick(data['candidates'])['species']==data['selected']=='Orthotomus sutorius'
    chosen=next(x for x in data['candidates'] if x['species']==data['selected'])
    folds=chosen['cv_folds']
    scores=[f['models']['forest']['auc'] for f in folds]
    assert len(scores)==5 and all(f['test_presence']>=5 for f in folds)
    assert np.isclose(np.mean(scores),chosen['cv_mean_auc'])
    assert chosen['cv_gate_passed'] and data['holdout']['passed']
    assert np.isclose(data['holdout']['forest_auc'],0.8687321485242779)


def test_temporal_same_species_source_and_report(tmp_path):
    reg=Path('assets/十物种空间评估.json');tem=Path('assets/后续年份评估.json')
    a=json.loads(reg.read_text(encoding='utf-8'));t=json.loads(tem.read_text(encoding='utf-8'))
    chosen=next(x for x in a['candidates'] if x['species']==a['selected'])
    assert t['species']==a['selected'] and t['old_input_sha256']==chosen['input_sha256']
    assert t['test_year']==2025 and t['test_presence']==61 and t['test_background']==2000
    assert abs(t['forest_auc']-t['distance_null_auc'])<0.001
    out=tmp_path/'report.html';render(reg,tem,out)
    assert '0.857' in out.read_text(encoding='utf-8') and '独立野外验证' in out.read_text(encoding='utf-8')


def test_report_renders_insufficient_temporal_test(tmp_path):
    reg=Path('assets/十物种空间评估.json'); t=json.loads(Path('assets/后续年份评估.json').read_text(encoding='utf-8'))
    t['forest_auc']=None; t['distance_null_auc']=None; t['test_presence']=0
    temporal=tmp_path/'t.json'; temporal.write_text(json.dumps(t),encoding='utf-8')
    out=tmp_path/'report.html';render(reg,temporal,out)
    assert '—' in out.read_text(encoding='utf-8')


def test_report_rejects_different_species(tmp_path):
    import pytest
    reg=Path('assets/十物种空间评估.json'); t=json.loads(Path('assets/后续年份评估.json').read_text(encoding='utf-8'))
    t['species']='Another species'
    temporal=tmp_path/'t.json';temporal.write_text(json.dumps(t),encoding='utf-8')
    with pytest.raises(ValueError, match='different species'):
        render(reg,temporal,tmp_path/'report.html')
