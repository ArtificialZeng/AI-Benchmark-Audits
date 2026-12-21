"""GDPval public audio check. Python 3.10+. No audio is included in the audit."""
from pathlib import Path
import hashlib,csv,io,json,struct,os,sys,re,zipfile,urllib.parse,urllib.request,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parent
os.chdir(root)
manifest=json.load(open('manifest.json'))
year={i['label']:i for i in manifest}
def sha(b):return hashlib.sha256(b).hexdigest()
def read(k):
 entry=year[k]
 if '--local'in sys.argv:
  path=root.parent/json.load(open('local.json'))[k]
 else:
  path=root/'public'/k
  if not path.exists():
   assert '--fetch'in sys.argv
   path.parent.mkdir(exist_ok=True)
   u='https://huggingface.co/datasets/openai/gdpval/resolve/'+entry['revision']+'/'+urllib.parse.quote(entry['path'])
   with urllib.request.urlopen(u,timeout=150)as r:b=r.read(entry['length']+1)
   assert len(b)==entry['length']and sha(b)==entry['sha256'],k
   path.write_bytes(b)
 b=path.read_bytes()
 assert len(b)==entry['length'] and sha(b)==entry['sha256'],k
 return b
def riff(name,b):
 assert b[:4]==b'RIFF'and b[8:12]==b'WAVE'
 total=struct.unpack_from('<I',b,4)[0]+8
 pos=12
 while pos+8<=len(b):
  tag,n=struct.unpack_from('<4sI',b,pos);pos+=8
  if tag==b'fmt ':
   code,ch,hz,rate,step,bits=struct.unpack_from('<HHIIHH',b,pos)
   assert (ch,hz,rate,step,bits)==(2,48000,288000,6,24)
   assert code==1 or (code==65534 and struct.unpack_from('<I',b,pos+24)[0]==1)
  if tag==b'data':
   data=b[pos:pos+n];usable=len(data)//step;missing=max(0,n-len(data))
   return dict(asset=name,bytes=len(b),riff_bytes=total,audio_start=pos,declared_audio=n,available_audio=len(data),frame_bytes=step,frames=usable,partial_bytes=len(data)%step,frames_expected=n//step,declared_seconds=f'{n/step/hz:.6f}',usable_seconds=f'{usable/hz:.6f}',absent_seconds=f'{(n//step-usable)/hz:.6f}',short_bytes=missing,after_data=total-pos-n,pcm_sha256=sha(data)),data
  pos+=n+n%2
 raise ValueError(name)
def gather():
 rows=[];clips={}
 for k in list(year)[:9]:
  summary,pcm=riff(k,read(k));rows.append(summary)
  if k.endswith('_drum'):clips[k]=pcm
 with zipfile.ZipFile(io.BytesIO(read('answer')))as f:
  members=[i for i in f.infolist()if i.filename.split('/')[-1]=='MASTER.wav']
  assert len(members)==1 and members[0].file_size==39497228
  summary,_=riff('2026_master',f.read(members[0]));rows.append(summary)
 with zipfile.ZipFile(io.BytesIO(read('edits')))as f:
  tree=ET.fromstring(f.read('word/document.xml'))
  text=[''.join(t.text or ''for t in p.findall('.//{*}t'))for p in tree.findall('.//{*}p')]
 edits=[v for t in text for v in re.findall(r'\d\d:\d\d\.\d{3}',t)]
 a,b=clips['2025_drum'],clips['2026_drum']
 assert a.startswith(b) and len(a)>len(b)
 tail=a[len(b):]
 nonzero=sum(tail[n:n+3]!=b'\x00\x00\x00'for n in range(0,len(tail),3))
 stats=dict(edits=edits,first_bytes=sha(a[:len(b)]),tail_sha256=sha(tail),tail_bytes=len(tail),nonzero=nonzero,total_samples=len(tail)//3)
 return rows,stats
def audit(rows,x):
 v={r['asset']:r for r in rows}
 assert len(rows)==len(v)==10
 for k,r in v.items():
  if k!='2026_master':assert int(r['bytes'])==year[k]['length']
  assert int(r['riff_bytes'])==int(r['audio_start'])+int(r['declared_audio'])+int(r['after_data'])
  assert int(r['frames'])*6+int(r['partial_bytes'])==int(r['available_audio'])
  assert int(r['short_bytes'])==int(r['declared_audio'])-int(r['available_audio'])
  assert int(r['available_audio'])==min(int(r['bytes'])-int(r['audio_start']),int(r['declared_audio']))
  assert abs(float(r['usable_seconds'])-int(r['frames'])/48000)<0.000001
 assert {k for k,r in v.items()if int(r['short_bytes'])>0}=={'2026_drum','2026_bass','2026_guitar'}
 assert int(v['2025_drum']['frames'])==int(v['2026_master']['frames'])==6582858
 assert int(v['2026_drum']['frames'])==5592392 and v['2026_drum']['pcm_sha256']==x['first_bytes']
 assert x['tail_bytes']==5942796 and x['nonzero']==1980923 and x['total_samples']==1980932
 for k in ['2026_bass','2026_guitar']:
  assert int(v[k]['frames'])==5592234 and int(v[k]['frames_expected'])==9792000 and int(v[k]['partial_bytes'])==4
  assert int(v[k]['after_data'])==311690
 for k in ['2026_rough','2026_mixdrums','2026_organ']:assert int(v[k]['frames'])==9792000
 assert x['edits']==['00:35.142','00:50.785','01:17.571','01:33.428','01:45.709']
 assert max(int(t[:2])*60+float(t[3:])for t in x['edits'])<float(v['2026_bass']['usable_seconds'])
 print('Confirmed 3 short data chunks. Missing complete-frame seconds',*[v['2026_'+k]['absent_seconds']for k in ['drum','bass','guitar']])
def prompts():
 import duckdb,tempfile
 def records(data):
  with tempfile.TemporaryDirectory() as td:
   f=Path(td)/'tasks.parquet';f.write_bytes(data)
   q=duckdb.read_parquet(str(f));return [dict(zip(q.columns,r))for r in q.fetchall()]
 a,b=[{r['task_id']:r for r in records(read(y+'_task'))}for y in ['2025','2026']]
 assert set(a)==set(b) and len(a)==220
 for i in ('38889c3b-e3d4-49c8-816a-3cc8e5313aba','4b894ae3-1f23-4560-b13d-07ed1132074e'):
  assert a[i]['prompt']==b[i]['prompt']
  for j,y in [(a,'2025'),(b,'2026')]:
   assert set(j[i]['reference_files'])<={t['path']for k,t in year.items()} or y=='2025'
   assert {t['path']for k,t in year.items()if k.startswith(y+'_')and k.endswith(('_bass','_guitar','_drum')) and (k.endswith('_drum')==(i[0]=='3'))}<=set(j[i]['reference_files'])
 t=b['38889c3b-e3d4-49c8-816a-3cc8e5313aba']
 assert year['answer']['path']in t['deliverable_files']and 'end-to-end drift' in t['rubric_pretty']
 assert '3 minutes and 24 seconds' in b['4b894ae3-1f23-4560-b13d-07ed1132074e']['rubric_pretty']
 print('Public task records and rubric text checked')
if __name__=='__main__':
 if '--record'in sys.argv:
  rows,stats=gather();audit(rows,stats)
  with open('lengths.csv','w',newline='')as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
  Path('stats.json').write_text(json.dumps(stats,indent=2))
 else:
  rows=list(csv.DictReader(open('lengths.csv')));stats=json.load(open('stats.json'));audit(rows,stats)
  if '--fetch'in sys.argv or '--local'in sys.argv:
   r,s=gather();assert stats==s and rows==[{k:str(v)for k,v in item.items()}for item in r]
   print('Original bytes and compact data agree')
 if '--prompts'in sys.argv:prompts()
