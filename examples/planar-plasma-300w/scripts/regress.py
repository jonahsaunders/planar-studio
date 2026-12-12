"""B2 snapshot regression. Success means the known faults were reproduced. No safety release."""
import csv,re,os,json
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
def data(name):
 with open(name+'.csv') as fh:return list(csv.DictReader(fh))
def sim(name):return data('analysis/'+name)
def total(rows,k):return sum(int(x[k]) for x in rows)
rows=sim('corners')
assert len(rows)==total(rows,'within_model')==192 and abs(max(float(r['Vhead_pk']) for r in rows)-336.96)<.01
assert len(sim('rk4'))==192 and max(abs(float(r['difference_W'])) for r in sim('rk4'))<.001
assert len(sim('driven-ringing'))==72 and total(sim('driven-ringing'),'over_rating')==5
assert abs(max(float(q['peak_V']) for q in sim('driven-ringing'))-2053.408)<.01
assert len(sim('bootstrap'))==162 and total(sim('bootstrap'),'below_uvlo')==6
assert len(sim('gap-opening'))==24 and total(sim('gap-opening'),'reached_6kV')==6
assert total([q for q in sim('stability') if float(q['Kp'])==32],'stable')==39
assert len(sim('sensors'))==150
for r in sim('sensors'):
 if float(r['IL_tau_us'])==float(r['electrode_tau_us'])==0:assert int(r['stable'])==405
assert [r['stable'] for r in sim('sensors') if r['IL_tau_us']=='1' and r['electrode_tau_us']=='10' and r['delay_cycles']=='2.5']==['360']
assert len(data('checks/paste'))==98 and len(data('checks/fit'))==52
assert len(data('checks/drills'))==179
assert sum(bool(q['file']) for q in data('checks/models'))==58
assert 'Found 0 DRC violations' in Path('checks/drc.rpt').read_text()
assert 'Errors 0  Warnings 0' in Path('checks/erc.rpt').read_text()
for p in Path('.').rglob('*.md'):
 for rel in re.findall(r'\]\(([^)]+)\)',p.read_text()):
  if rel.startswith(('https://','http://','#')):continue
  assert (p.parent/rel.split('#')[0]).exists(),(p,rel)
print('B2 regression matched including expected electrical failures. Engineering hold.')
