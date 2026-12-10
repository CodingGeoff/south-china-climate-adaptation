from southclimate.broad import TAXA
from southclimate.screening import report_html


def test_species_are_unique_and_kingdoms_appropriate():
    assert len(TAXA)==7
    assert len({x[0] for x in TAXA})==7
    assert {x[1] for x in TAXA}=={'Animalia','Plantae'}


def test_mixed_taxa_report_handles_missing_auc(tmp_path):
    from PIL import Image
    p=tmp_path/'plot.png';Image.new('RGB',(4,4)).save(p)
    result={'candidates':[{'species':'Bad case','presence_cells':3,'cv_folds':[{'status':'single_class'}],'cv_mean_auc':None,'cv_gate_passed':False}],'selected':'Bad case','holdout':{'auc':None,'presence':0,'background':1},'both_gates_passed':False}
    out=tmp_path/'out.html';report_html(result,p,out)
    assert '无法计算' in out.read_text() and '1种候选' in out.read_text()
