import argparse
from .gbif import fetch
from .run import run


def main():
    p=argparse.ArgumentParser(description='Presence-background climate suitability research prototype; not actual migration.')
    sub=p.add_subparsers(dest='action',required=True)
    f=sub.add_parser('fetch-gbif',help='Fetch a limited API snapshot; not a DOI download')
    f.add_argument('--species',default='Schima superba');f.add_argument('--output',default='data/raw/occurrences.csv');f.add_argument('--limit',type=int,default=1500)
    r=sub.add_parser('run',help='Run spatial CV and exploratory scenario')
    r.add_argument('--occurrences',default='data/raw/occurrences.csv');r.add_argument('--bio1',default='data/climate/current/wc2.1_10m_bio_1.tif');r.add_argument('--bio12',default='data/climate/current/wc2.1_10m_bio_12.tif');r.add_argument('--future',default='data/climate/future/bcc_ssp245_2041_2060.tif');r.add_argument('--output',default='outputs/run')
    a=p.parse_args()
    if a.action=='fetch-gbif':
        m=fetch(a.species,a.output,a.limit);print('GBIF received:',m['downloaded'],'of API count',m['total_api_at_query']);print('Taxon:',m['match']['scientificName']);print('Search API snapshot: no download DOI; check licenses per dataset.')
    else:run(a.occurrences,a.bio1,a.bio12,a.future,a.output)

if __name__=='__main__':main()
