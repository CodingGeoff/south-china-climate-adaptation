import csv, json
import numpy as np
import rasterio
from rasterio.transform import from_origin
from southclimate.run import run


def write_raster(p,arr):
    with rasterio.open(p,'w',driver='GTiff',width=200,height=130,count=len(arr),dtype='float32',crs='EPSG:4326',transform=from_origin(103,30,.1,.1),nodata=-9999) as d:
        for i,a in enumerate(arr,1):d.write(a.astype('float32'),i)


def test_pipeline_end_to_end_synthetic(tmp_path):
    yy,xx=np.mgrid[0:130,0:200]; x=(xx+yy).astype('float32'); z=(2*xx-yy).astype('float32')
    p1=tmp_path/'bio1.tif';p12=tmp_path/'bio12.tif';fut=tmp_path/'future.tif'
    write_raster(p1,[x]);write_raster(p12,[z]);write_raster(fut,[x+1]+[x]*10+[z+2])
    occ=tmp_path/'occ.csv'
    fields=['decimalLongitude','decimalLatitude','year','establishmentMeans','occurrenceStatus','coordinateUncertaintyInMeters']
    with occ.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for i in range(8):
            for j in range(5):w.writerow(dict(decimalLongitude=103.5+2*i,decimalLatitude=29.5-2*j,year=2000,establishmentMeans='',occurrenceStatus='PRESENT',coordinateUncertaintyInMeters='100'))
    out=tmp_path/'out';run(occ,p1,p12,fut,out)
    result=json.loads((out/'results.json').read_text());assert result['sample_counts']['presence_cells']==40
    assert len(result['spatial_cv'])==5 and (out/'index.html').exists()
    with rasterio.open(out/'outside_univariate_range.tif') as raster:
        assert set(np.unique(raster.read(1))) <= {0,1,-9999}
