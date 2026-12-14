"""Rebuild the independent ₿lock Letters list from the pinned public-domain ENABLE1 source."""
import hashlib,re,sys
from pathlib import Path
from urllib.request import urlopen
SOURCE='https://raw.githubusercontent.com/dolph/dictionary/master/enable1.txt'
DIGEST='3f16130220645692ed49c7134e24a18504c2ca55b3c012f7290e3e77c63b1a89'
ROOT=Path(__file__).resolve().parent
import csv, sqlite3, argparse
from collections import defaultdict,Counter

def wordnet(directory):
    terms=set()
    for part in ['adj','adv','noun','verb']:
        for line in (directory/('data.'+part)).open():
            if line.startswith(' '):continue
            fields=line.split()
            for w in fields[4:4+2*int(fields[3],16):2]:
                if re.fullmatch('[a-z]{3,15}',w):terms.add(w)
    return terms

def expand(original,dbfile,terms):
    db=sqlite3.connect(dbfile.resolve().as_uri()+'?mode=ro',uri=True)
    evidence=defaultdict(list)
    # Keep spelling, case, region and part-of-speech metadata until after screening.
    for size,tag,pos,w,lemma in db.execute("""
        select s.size,s.tag,s.base_pos,s.word,l.word
        from scowl_ s join words l on s.lemma_id=l.word_id
        where length(s.word) between 3 and 15 and s.word not glob '*[^a-z]*'
        and s.region in ('','US','CA') and s.spelling in ('A','C','_')
        and s.variant_level<=1 and s.size<=85 and s.category=''
        and s.pos_category='' and s.pos_class='' and s.usage_note=''
        and s.base_pos not in ('abbr','pre','suf','x')
        and s.tag not in ('[coca-llm]','[stale]','[-]')
    """):
        if w.upper() in original:continue
        evidence[w].append((size,pos,lemma))
    db.close()
    rows=[]
    for w,items in evidence.items():
        eligible=[r for r in items if r[1] and r[0]!=65 and re.fullmatch('[a-z]+',r[2])]
        low=min(eligible or items)
        confirmed=[r for r in eligible if r[2] in terms or w in terms]
        if len(w)<4: status='review-short'
        elif not eligible: status='review-metadata'
        elif low[0]<=70: status='included-core'
        elif confirmed: status='included-crosscheck'
        else: status='review-rare'
        level,pos,lemma=min(confirmed or [low])
        rows.append((status,w.upper(),len(w),level,pos,lemma,'entry' if w in terms else 'lemma' if confirmed else ''))
    return sorted(rows,key=lambda r:(r[0],r[2],r[1]))

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--enable',type=Path)
    cli.add_argument('--db',type=Path,required=True)
    cli.add_argument('--wordnet',type=Path,required=True)
    args=cli.parse_args()
    raw=args.enable.read_bytes() if args.enable else urlopen(SOURCE,timeout=30).read()
    if hashlib.sha256(raw).hexdigest()!=DIGEST:
        raise SystemExit('Source changed. Review the new edition before rebuilding.')
    base={w.upper() for w in raw.decode('ascii').splitlines() if re.fullmatch('[a-z]{2,15}',w)}
    changes=(ROOT/'house-edits.dat').read_text().splitlines()
    words=base.copy()
    excluded=set()
    for line in changes:
        line=line.partition('#')[0].strip()
        if not line:continue
        for item in line.split():
            if not re.fullmatch('-?[A-Z]{2,15}',item):raise ValueError(item)
            if item.startswith('-'): words.discard(item[1:]); excluded.add(item[1:])
            else: words.add(item); excluded.discard(item)
    original=words.copy()
    rows=expand(words|excluded,args.db,wordnet(args.wordnet))
    print(Counter(r[0] for r in rows))
    for key in ('included','review'):
        with (ROOT/(key+'.csv')).open('w',newline='') as fp:
            writer=csv.writer(fp)
            writer.writerow(['decision','word','length','SCOWL level','part of speech','lemma','WordNet match'])
            for row in rows:
                if not row[0].startswith(key):continue
                writer.writerow(row)
                if key=='included':words.add(row[1])
    print('House additions',len(original-base))
    data=('\n'.join(sorted(words))+'\n').encode()
    (ROOT/'docs'/'Block-Letters-Words.txt').write_bytes(data)
    print('Board length entries',len(base),'added',len(words-base),'removed',len(base-words),'total',len(words))
    print('SHA256',hashlib.sha256(data).hexdigest())
