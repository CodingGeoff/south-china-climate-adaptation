"""Download WorldClim from the official server after reading its terms; never commit data."""
import argparse
from pathlib import Path
from zipfile import ZipFile
import requests

ROOT=Path(__file__).resolve().parents[1]
BASE='https://geodata.ucdavis.edu/climate/worldclim/2_1/'
ITEMS=[('base/wc2.1_10m_bio.zip','current',['wc2.1_10m_bio_1.tif','wc2.1_10m_bio_6.tif','wc2.1_10m_bio_12.tif','wc2.1_10m_bio_14.tif']),('fut/10m/wc2.1_10m_bioc_BCC-CSM2-MR_ssp245_2041-2060.zip','future',['wc2.1_10m_bioc_BCC-CSM2-MR_ssp245_2041-2060.tif'])]

def main():
    p=argparse.ArgumentParser();p.add_argument('--accept-worldclim-terms',action='store_true',help='Confirm you have read the source terms');a=p.parse_args()
    if not a.accept_worldclim_terms:p.error('Read https://worldclim.org/about.html then pass --accept-worldclim-terms')
    for url_suffix,directory,names in ITEMS:
        dest=ROOT/'data'/'climate'/directory;dest.mkdir(parents=True,exist_ok=True);archive=dest/'source.zip';url=BASE+url_suffix
        print('Downloading',url,flush=True)
        with requests.get(url,stream=True,timeout=(30,120)) as response:
            response.raise_for_status()
            with archive.open('wb') as f:
                for chunk in response.iter_content(1024*1024):
                    if chunk:f.write(chunk)
        with ZipFile(archive) as z:
            for filename in names:
                matches=[x for x in z.namelist() if x.rsplit('/',1)[-1]==filename]
                if len(matches)!=1:raise ValueError(f'Expected exactly one {filename}; found {len(matches)}')
                target=dest/('bcc_ssp245_2041_2060.tif' if directory=='future' else filename)
                with z.open(matches[0]) as source,target.open('wb') as output:
                    while block:=source.read(1024*1024):output.write(block)
                print('Saved',target)
        archive.unlink()
if __name__=='__main__':main()
