"""Replay the real GDPval converter and the HTTP reader used before sandbox startup.
Run from this directory with the packages in requirements.txt. No model, grader or credentials needed.
"""
from pathlib import Path
import asyncio, csv, hashlib, sys, tempfile, importlib.util, subprocess, shutil
from importlib.metadata import version
import duckdb
from inspect_evals.gdpval import util
from inspect_ai._eval.task.sandbox import resolve_sample_files, read_sandboxenv_file

def sha(b): return hashlib.sha256(b).hexdigest()
old = 'a3848a2a812d5d4d0f08003fac3c8eac40805962'
new = '11e7900cdcac61bc4daf59e65feb238acda98fbf'
prefix = 'https://huggingface.co/datasets/openai/gdpval/resolve/'
assert version('inspect-ai')=='0.3.298' and version('inspect-evals')=='0.30.0'
assert util.GDPVAL_DATASET_REVISION == old
assert sha(Path(util.__file__).read_bytes())=='9caa0ee39d0d467bdf0299434571a170b0ed85762a560c128ef484d71eadb18c'
def patch():
    with tempfile.TemporaryDirectory() as d:
        file = Path(d,'src/inspect_evals/gdpval/util.py')
        file.parent.mkdir(parents=True)
        shutil.copyfile(util.__file__,file)
        for args in [['--check'],[]]:
            subprocess.run(['git','apply',*args,str(Path('PinGDPval.patch').resolve())],cwd=d,check=True)
        assert sha(file.read_bytes())=='e54132a57bdfa0981dfc39f110e19a715d6b1fa8deef4c5f623610f1e34c499c'
        spec=importlib.util.spec_from_file_location("pinned",file)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

def plan(pq, fixed):
    assert sha(Path(pq).read_bytes())=='e26aeea5542ece91356d51cfb4d2f46cdb0ac86ab311b825b8d67bc06cbe4d9f'
    data=duckdb.read_parquet(str(pq))
    rows=[dict(zip(data.columns,t)) for t in data.fetchall()]
    manifest={(a['id'],int(a['idx'])):a for a in csv.DictReader(open('inputs.csv')) if a['table']=='v0' and a['path']}
    assert len(rows)==220 and len(manifest)==262
    pairs=[]
    for r in rows:
        x,y=util.get_gdpval_record(r),fixed.get_gdpval_record(r)
        assert x.id==y.id==r['task_id'] and x.input==y.input and x.target==y.target
        a,b=resolve_sample_files(x.files),resolve_sample_files(y.files)
        assert a.keys()==b.keys() and len(a)==len(r['reference_files'])==len(r['reference_file_urls'])
        assert list(a.values())==x.metadata['reference_file_urls']==r['reference_file_urls']
        assert list(b.values())==y.metadata['reference_file_urls']
        assert all('@'+old+'/' in s for s in y.metadata['reference_file_hf_uris'])
        for idx,k in enumerate(r['reference_files']):
            key=util.remove_middle_stem(k)
            assert a[key]==prefix+'main/'+k and b[key]==prefix+old+'/'+k
            m=manifest.pop((x.id,idx))
            assert m['path']==sha(k.encode())
            if m['old_id']!=m['new_id']:
                pairs.append((m,a[key],b[key]))
    assert not manifest and len(pairs)==62
    print('220 tasks. 262 original URLs on main. 262 fixed URLs on the table commit. No filename collisions.', flush=True)
    return pairs

async def compare(pairs):
    guard=asyncio.Semaphore(3)
    out=[]
    async def fetch(m,url,ver):
        async with guard:
            await asyncio.sleep(0.85)
            if '--frozen' in sys.argv:
                url=url.replace('/resolve/main/','/resolve/'+new+'/',1)
            data=await read_sandboxenv_file(url)
            n=len(data)
            assert n==int(m[ver+'_bytes'])
            h=m[ver+'_id']
            assert h==(sha(data) if len(h)==64 else hashlib.sha1(b'blob '+str(n).encode()+b'\0'+data).hexdigest())
            out.append([m['id'],m['idx'],ver,n,sha(data)])
            if len(out)%20==0:print('Matched',len(out),flush=True)
    await asyncio.gather(*(fetch(m,url,ver)for m,x,y in pairs for ver,url in [('new',x),('old',y)]))
    assert len(out)==124
    fn='replay-frozen.csv' if '--frozen'in sys.argv else 'replay-live.csv'
    with open(fn,'w',newline='') as f:
        w=csv.writer(f);w.writerow(['id','idx','version','bytes','sha256']);w.writerows(sorted(out))
    print(len(out), 'bodies and',sum(a[3]for a in out),'bytes verified against source IDs.')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    pairs=plan(sys.argv[1],patch())
    if '--live'in sys.argv or '--frozen'in sys.argv:asyncio.run(compare(pairs))
