"""Optional raw source check and independent fresh extraction. Requires PyYAML."""
from pathlib import Path
import hashlib,subprocess,sys,csv,shutil,tempfile
here=Path(__file__).resolve().parent
def main():
 with tempfile.TemporaryDirectory()as td:
  d=Path(td);raw=d/'raw';raw.mkdir()
  for r in csv.DictReader((here/'sources.csv').open()):
   p=raw/r['file']
   if sys.argv[1:]==['--fetch']:
    assert r['url'].startswith(('https://metr.org/assets/','https://raw.githubusercontent.com/METR/eval-analysis-public/'))
    subprocess.run(['curl','--fail','--location','--silent','--show-error','--retry','2','--max-time','120',r['url'],'-o',str(p)],check=True)
   else:shutil.copyfile(Path(sys.argv[1]if len(sys.argv)>1 else 'raw')/p.name,p)
   b=p.read_bytes()
   assert len(b)==int(r['bytes'])and hashlib.sha256(b).hexdigest()==r['sha256'],p.name
   print('Source verified',p.name,flush=True)
  for fn in ('humans.py','extract.py','old.py','compare.py'):shutil.copyfile(here/fn,d/fn)
  for fn in ('humans.py','old.py'):subprocess.run([sys.executable,'-B',fn],cwd=d,check=True)
  for k in ('agents','results','people','human_attempts','older'):
   assert (d/(k+'.csv')).read_bytes()==(here/(k+'.csv')).read_bytes(),k
  print('Five public extracts match byte for byte.')
if __name__=='__main__':main()
