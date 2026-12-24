import re,json,hashlib
from pathlib import Path as P
file=P(__file__).resolve().parent/'lb'
s=file.read_text().replace(chr(92)+'"','"')
out=['BEGIN AC01','id score cost display']
for z in re.findall(r'\{"datasetId":"v3_Semi_Private","modelId":.*?\}',s):
 r=json.loads(z,parse_float=str);out.append(' '.join(str(r.get(k,'NA'))for k in ('modelId','score','cost','display')))
out.append('END AC01')
b=('\n'.join(out)+'\n').encode()
print(len(out)-3,hashlib.sha256(file.read_bytes()).hexdigest(),len(b),hashlib.sha256(b).hexdigest())
file.with_name('input.txt').write_bytes(b)
