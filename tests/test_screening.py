from southclimate.screening import is_holdout,pick

def test_holdout_stable_and_whole_block():
    assert is_holdout('1_2')==is_holdout('1_2')
    assignments=[is_holdout(f'{i}_{j}') for i in range(10) for j in range(10)]
    assert any(assignments) and not all(assignments)

def test_selection_prefers_pass_and_fails_gracefully():
    a={'species':'A','cv_mean_auc':.9,'cv_gate_passed':False,'training_presence':50}
    b={'species':'B','cv_mean_auc':.8,'cv_gate_passed':True,'training_presence':30}
    assert pick([a,b])['species']=='B'
    assert pick([a])['species']=='A'

def test_selection_ties_are_reproducible():
    a={'species':'A','cv_mean_auc':.8,'cv_gate_passed':True,'training_presence':30}
    b={'species':'B','cv_mean_auc':.8,'cv_gate_passed':True,'training_presence':40}
    assert pick([a,b])['species']=='B'

def test_full_four_species_pipeline_synthetic(tmp_path):
    import csv, json
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin
    from southclimate.screening import BANDS, SPECIES, input_name, run_screening
    current=tmp_path/'climate';current.mkdir();raw=tmp_path/'raw';raw.mkdir()
    yy,xx=np.mgrid[0:130,0:200]
    def tif(path,arrays):
        with rasterio.open(path,'w',driver='GTiff',width=200,height=130,count=len(arrays),dtype='float32',crs='EPSG:4326',transform=from_origin(103,30,.1,.1),nodata=-9999) as d:
            for i,a in enumerate(arrays,1):d.write(a.astype('float32'),i)
    for b in BANDS:tif(current/f'wc2.1_10m_bio_{b}.tif',[xx+yy*b])
    future=tmp_path/'future.tif';tif(future,[xx+yy*b+1 for b in range(1,15)])
    fields=['decimalLongitude','decimalLatitude','year','establishmentMeans','occurrenceStatus','coordinateUncertaintyInMeters']
    for sp in SPECIES:
        with (raw/(input_name(sp)+'.csv')).open('w',newline='') as file:
            w=csv.DictWriter(file,fieldnames=fields);w.writeheader()
            for i in range(9):
                for j in range(6):w.writerow(dict(decimalLongitude=103.5+2*i,decimalLatitude=29.5-2*j,year=2000,establishmentMeans='',occurrenceStatus='PRESENT',coordinateUncertaintyInMeters='100'))
    out=tmp_path/'out';run_screening(raw,current,future,out)
    result=json.loads((out/'screening_results.json').read_text())
    assert len(result['candidates'])==4 and result['selected'] in SPECIES
    assert (out/'future_score_diagnostic.tif').exists() and (out/'index.html').exists()
    assert 'not independent' in result['holdout']['note']
