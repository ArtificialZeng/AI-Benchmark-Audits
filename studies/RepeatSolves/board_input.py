from pathlib import Path
import json,re,datetime
html=Path('swe.html').read_text()
parts=re.findall(r'<script>self\.__next_f\.push\((\[1,".*?"\])\)</script>',html)
stream=''.join(json.loads(m)[1] for m in parts)
def items(key):
 for m in re.finditer(r'\{"'+key+'":',stream):yield json.JSONDecoder().raw_decode(stream,m.start())[0]
models=[m for m in items('modelId') if m.get('taskRangeTimestamp')=={'from':1782864000000,'to':1793491200000}]
rows=[x for x in items('problem') if 1782864000000<=x['timestamp']<1793491200000]
assert len(rows)==len(set(x['problem'] for x in rows))==100 and len(models)==10
models.sort(key=lambda m:m['modelName'])
cuts=sorted({int(a) for k in models[0]['rangeStats']['all'] for a in k.split(':')})
assert len(cuts)==9
labels=sorted(set(x['language']for x in rows))
out=['ID '+str(i)+' '+m['modelName'] for i,m in enumerate(models)]
out+=['bounds '+' '.join(str(x) for x in cuts),'i lang n m0_s m0_p m1_s m1_p m2_s m2_p m3_s m3_p m4_s m4_p m5_s m5_p m6_s m6_p m7_s m7_p m8_s m8_p m9_s m9_p']
for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
 for lang in labels:
  n=sum(a<=x['timestamp']<b and x['language']==lang for x in rows)
  if not n:continue
  ar=[i,lang,n]
  for m in models:
   v=m['rangeStats'][lang][str(a)+':'+str(b)]
   assert v['runsCount']==3,(i,lang,m['modelName'],v)
   S=v['resolvedRate']*3*n/100; A=v['passN']*n/100
   assert abs(S-round(S))<1e-6 and abs(A-round(A))<1e-6 and round(A)<=round(S)<=3*round(A),(i,lang,n,m['modelName'],v)
   ar+=[round(S),round(A)]
  out.append(' '.join(map(str,ar)))
Path('SW01.txt').write_text('\n'.join(out)+'\n')
print(len(out)-12,'nonempty cells')
