"""Broader fixed candidates and one held-out-block evaluation, exploratory only."""
import argparse
from pathlib import Path
from .gbif import fetch
from .screening import input_name,run_screening

TAXA=(('Bambusicola thoracicus','Animalia'),('Pycnonotus jocosus','Animalia'),('Pycnonotus xanthorrhous','Animalia'),('Pycnonotus sinensis','Animalia'),('Lophura nycthemera','Animalia'),('Blechnopsis orientalis','Plantae'),('Buddleja officinalis','Plantae'))


def fetch_candidates(folder):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    for name,kingdom in TAXA:
        meta=fetch(name,folder/(input_name(name)+'.csv'),limit=5000,kingdom=kingdom)
        print(name,kingdom,'downloaded',meta['downloaded'],'of',meta['total_api_at_query'],flush=True)


def main():
    p=argparse.ArgumentParser(description='Fixed seven-species cross-taxon exploration')
    sub=p.add_subparsers(dest='cmd',required=True)
    f=sub.add_parser('fetch');f.add_argument('--folder',default='data/raw/broad')
    r=sub.add_parser('run');r.add_argument('--folder',default='data/raw/broad');r.add_argument('--current',default='data/climate/current');r.add_argument('--future',default='data/climate/future/bcc_ssp245_2041_2060.tif');r.add_argument('--output',default='outputs/broad')
    a=p.parse_args()
    if a.cmd=='fetch':fetch_candidates(a.folder)
    else:run_screening(a.folder,a.current,a.future,a.output,species=tuple(x[0] for x in TAXA),protocol='README.md#方法')

if __name__=='__main__':main()
