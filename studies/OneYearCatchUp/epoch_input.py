"""Join the two Epoch AI record tables, preserving dates and displayed score precision."""
from pathlib import Path
import csv
rows=['cohort|released|ECI|model|organization|params_B']
for kind,name,n in [('frontier','eci_all_models',24),('small','eci_open_weight_under_40b',12)]:
    with open(name+'.csv',encoding='utf-8-sig',newline='')as f:
        source=list(csv.DictReader(f))
    assert len(source)==n
    for entry in source:
        v=[kind,entry['Release date'],entry['ECI score'],entry['Model'],entry['Organization'],entry.get('Parameters (billions)','NA')]
        assert all('|' not in val and '\n' not in val for val in v)
        rows.append('|'.join(v))
Path('EP01.txt').write_bytes(('\n'.join(rows)+'\n').encode('ascii'))
