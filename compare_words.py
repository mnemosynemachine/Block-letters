"""Report count gaps or run an exact comparison against an authorized local file."""
import argparse,csv
from collections import Counter
from pathlib import Path
from nwl import read_list
ROOT=Path(__file__).resolve().parent
BENCHMARK=dict(enumerate([107,1085,4247,9476,16706,25473,31736,31229,25028,18735,13515,9323,6102,3839],2))

def differences(house,ref,queue):
    missing=ref-house
    return house&ref,missing,house-ref,missing&queue

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('reference',nargs='?')
    cli.add_argument('--inspect',nargs='+',default=[])
    args=cli.parse_args()
    house=set((ROOT/'docs/Block-Letters-Words.txt').read_text().split())
    with (ROOT/'review.csv').open() as f:
        queue={r['word'] for r in csv.DictReader(f)}
    ref=read_list(args.reference) if args.reference else None
    columns={'House':Counter(map(len,house)),'NWL2023':BENCHMARK}
    if ref:
        if Counter(map(len,ref))!=BENCHMARK:cli.error('Reference length profile differs from published counts. Verify edition.')
        for label,words in zip(('Shared','Missing','Extra','Missing in queue'),differences(house,ref,queue)):
            columns[label]=Counter(map(len,words))
    else:
        columns['Net gap']={n:k-columns['House'][n] for n,k in BENCHMARK.items()}
    print('Length',*columns,sep=',')
    for n in BENCHMARK:print(n,*(col[n] for col in columns.values()),sep=',')
    print('Total',*(sum(col.values()) for col in columns.values()),sep=',')
    for w in args.inspect:
        w=w.upper()
        print(w,'playable' if w in house else 'pending' if w in queue else 'absent',
              ('NWL yes' if w in ref else 'NWL no') if ref else 'NWL unknown')
if __name__=='__main__':main()
