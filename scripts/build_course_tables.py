"""Regenerate all four exploratory tables and the direct count of familiar predictions."""
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/course/tables'
OUT.mkdir(exist_ok=True, parents=True)
def read(f):
    return f.read_text(encoding="utf-8")
def load(f):
    return json.loads(read(f))

D = ROOT / 'results/defense_20261217_4d83e5b2/results'
m = load(ROOT / 'reports/defense/verified_metrics.json')
labels = {'pe_text':'PE text', 'mpnet_text':'MPNet text', 'pe_video':'Real video','sk_filtered':'Skeletons'}
methods = {'cca':'Tuned CCA','minimal':'Minimal CCA','ridge':'Ridge'}
def table(name, cols, head, rows):
    lines = [r'\begin{tabular}{'+cols+'}',r'\toprule',head+r' \\',r'\midrule']
    lines += [' & '.join(row)+r' \\' for row in rows]
    (OUT/(name+'.tex')).write_text('\n'.join(lines+[r'\bottomrule',r'\end{tabular}'])+'\n',encoding='utf-8')
def pct(x):
    return f'{100*x:.2f}'

table('bridge','lrrr','Description & Tuned CCA & Minimal CCA & Ridge',
      [[label]+[pct(m['mean_class_recall'][s][k]) for k in methods] for s,label in labels.items()])
cy = load(D/'cycling.json')
table('swap','lrrrrrr',r' & \multicolumn{3}{c}{HY-Motion}&\multicolumn{3}{c}{Kimodo}\\\cmidrule(lr){2-4}\cmidrule(lr){5-7}Activity & C & R & N & C & R & N',
      [[label]+[str(v) for key in ['cycle_hy','cycle_kimodo'] for v in cy[key]['confusion'][i]]
       for i,label in enumerate(['Cycling','Running','Nordic walking'])])
arms = {'sensor_ridge':'Sensor penalty 0.01','description_ridge':'Description penalty 0.01',
        'both_ridge':'Both penalties 0.01','sensor_pca':'128 sensor components',
        'description_pca':'5 description components','weighting':'Correlation weighting'}
a = m['ablations']
def delta(s,k):
    x=100*(a[s][k]-a[s]['minimal'])
    return '$'+(f'{x:+.2f}' if abs(x)>=.005 else '0.00')+'$'
table('controls','lrrr','Change & PE text & MPNet text & Real video',
      [[label]+[delta(s,k) for s in list(labels)[:3]] for k,label in arms.items()])
table('general','llrrrr','Source & Method & Restricted & $S$ & $U$ & $H$',
      [[label if k=='cca' else '',method]+[pct(m['participant'][s+'/'+k][v]) for v in
       ['restricted','seen','unseen','harmonic']] for s,label in labels.items() for k,method in methods.items()])

y = np.load(ROOT/'data/features/pamap2_features.npz')['y']
n = familiar = 0
for f in (D/'people').glob('*/*_sk_filtered_cca.json'):
    x=load(f)
    t=x['general']
    idx=np.isin(y[t['test_indices']],x['restricted']['unseen'])
    n+=int(idx.sum())
    familiar+=int(np.isin(np.array(t['predictions'])[idx],x['training_classes']).sum())
assert n==len(y)
d=np.array(m['skeleton_minus_video_pp'])
v=m['by_activity']
changes={k:100*(v['sk_filtered'][k]-b) for k,b in v['pe_video'].items()}
extra=dict(familiar=familiar,windows=n,familiar_pct=100*familiar/n,delta_pp=d.mean(),
           sd_pp=d.std(ddof=1),wins=int((d>0).sum()),range_pp=[min(d),max(d)],changes=changes,
           improved=sum(x>0 for x in changes.values()),chance_fold=(3/4+2/3)/5,
           chance_class=5/18,chance_all=1/18)
(OUT.parent/'details.json').write_text(json.dumps(extra,indent=2),encoding='utf-8')
print('Follow-up tables complete.',familiar,'familiar labels among',n,'unseen windows.')
