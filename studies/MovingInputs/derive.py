"""Compare the contents of the 62 changed inputs. Never execute document code or unpack to paths."""
import csv,hashlib,zipfile,io,json,re,subprocess,sys,collections
from pathlib import Path
from xml.etree import ElementTree as ET
from openpyxl import load_workbook
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(b):return sha(re.sub(rb'\s+',b' ',b).strip())
def run(cmd):return subprocess.check_output(cmd,timeout=60,stderr=subprocess.DEVNULL)
def extract(p,ext):
 if ext=='pdf':
  text=run(['pdftotext','-enc','UTF-8',str(p),'-'])
  pixels=run(['pdftoppm','-q','-gray','-scale-to','480',str(p)])
  assert pixels.startswith(b'P5')
  return {'text':norm(text),'pixels':sha(pixels)}
 if ext in ('wav','mp3'):
  pcm=run(['ffmpeg','-nostdin','-v','error','-i',str(p),'-map','0:a:0','-f','f32le','-'])
  assert pcm
  return {'audio':sha(pcm)}
 if ext=='xlsx':
  def grid(data):
   w=load_workbook(io.BytesIO(p.read_bytes()),read_only=True,data_only=data,keep_links=False)
   c=hashlib.sha256()
   for sheet in w:
    for row in sheet.rows:
     for x in row:
      if x.value is not None:
       val=x.value
       if hasattr(val,'__dict__'):val=vars(val)
       c.update(json.dumps([sheet.title,x.coordinate,x.data_type,val],sort_keys=True,default=str).encode()+b'\n')
   w.close()
   return c.hexdigest()
  return {'cells':grid(False),'cached':grid(True)}
 with zipfile.ZipFile(p)as z:
  assert sum(e.file_size for e in z.infolist())<150000000
  if ext=='docx':
   tree=ET.fromstring(z.read('word/document.xml'))
   lines=[''.join(t.text or '' for t in p.iter('{*}t')) for p in tree.iter('{*}p')]
   return {'body':norm(('\n'.join(lines)).encode())}
  assert ext=='zip'
  return {'members':sha(json.dumps(sorted(sha(z.read(e))for e in z.infolist() if not e.is_dir())).encode())}
def main():
 result=[]
 for r in csv.DictReader(open('files.csv')):
  if r['mode']!='get':continue
  a,b=[Path('cache',r['path'][:24]+'.'+tag)for tag in ['a3848a2a812d5d4d0f08003fac3c8eac40805962','main']]
  assert sha(a.read_bytes())==r['old_sha256'] and sha(b.read_bytes())==r['new_sha256']
  x,y=[extract(p,r['type'])for p in [a,b]]
  for k in x:result.append([r['id'],r['idx'],r['type'],k,int(x[k]!=y[k]),x[k],y[k]])
 with open('content.csv','w')as f:
  w=csv.writer(f);w.writerow(['id','idx','type','test','diff','old','new']);w.writerows(result)
 print(collections.Counter((k,v)for _,_,_,k,v,_,_ in result))
 print('changed in >=1 test',len(set((a,b)for a,b,c,d,e,*rest in result if e)),len(set(a for a,b,c,d,e,*rest in result if e)))
if __name__=='__main__':main()
