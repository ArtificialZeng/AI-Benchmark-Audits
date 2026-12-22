"""Group counts do not reveal test content or gold labels. Python 3.10+."""
import csv,io,collections,sys,subprocess,hashlib,unicodedata
from pathlib import Path
if not __debug__:raise SystemExit('Enable assertions')
def rows(f):
    with open(f,encoding='utf-8-sig',newline='')as fp:return list(csv.DictReader(fp))
def check(f,data):
    fp=io.StringIO()
    w=csv.DictWriter(fp,fieldnames=list(data[0]),lineterminator='\n')
    w.writeheader();w.writerows(data)
    if '--write'in sys.argv:Path(f).write_text(fp.getvalue())
    assert Path(f).read_text()==fp.getvalue(),f
def normalize(s):return ' '.join(unicodedata.normalize('NFC',s).split())
if '--extract'in sys.argv:
    out=[]
    for m in rows('manifest.csv'):
        p=Path(m['file'])
        assert p.name==str(p)and p.name.startswith('mmlu_')
        assert m['url']=='https://huggingface.co/datasets/openai/MMMLU/resolve/325a01dc3e173cac1578df94120499aaca2e2504/test/'+p.name
        if not p.exists():
            dest=p.with_suffix('.part')
            subprocess.run(['curl','-fsSL','--max-time','120','--retry','2',m['url'],'-o',str(dest)],check=True)
            assert hashlib.sha256(dest.read_bytes()).hexdigest()==m['sha256']
            dest.replace(p)
        assert hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256']
        for i,r in enumerate(rows(p),1):
            a=[r[k]for k in 'ABCD'];n=[normalize(t)for t in a]
            assert r['Answer']in tuple('ABCD')
            g='ABCD'.index(r['Answer'])
            if len(set(n))==4 and all(n):continue
            out.append(dict(locale=p.stem[5:],row=i,subject=r['Subject'],different=len(set(a)),gold_count=a.count(a[g]),normalized_different=len(set(n)),normalized_gold_count=n.count(n[g]),blank=int(not all(n))))
    check('flags.csv',out)
items=rows('flags.csv')
assert len(set((r['locale'],r['row']) for r in items))==len(items)
tables=[]
for source in rows('manifest.csv'):
    loc=Path(source['file']).stem[5:];n=int(source['rows'])
    flagged=[r for r in items if r['locale']==loc]
    assert all(1<=int(r['row'])<=n for r in flagged)
    tables.append(dict(locale=loc,items=n,same=sum(int(r['different'])<4 for r in flagged),gold=sum(int(r['gold_count'])>1 for r in flagged),norm=sum(int(r['normalized_different'])<4 for r in flagged),norm_gold=sum(int(r['normalized_gold_count'])>1 for r in flagged),blank=sum(int(r['blank'])for r in flagged)))
check('collisions.csv',tables)
totals=[sum(r[k] for r in tables) for k in ('items','same','gold','norm','norm_gold','blank')]
assert totals==[196588,479,244,490,250,5]
print('Verified',totals)
