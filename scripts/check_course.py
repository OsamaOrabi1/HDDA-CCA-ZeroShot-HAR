"""Recompute the original statistics using compact saved evidence. No model fits."""
import json,sys
from pathlib import Path
import numpy as np
from audit_results import verify_predictions
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from hdda_har.statistics import holm, permutation_p, signed_rank
def read(p):
    return json.loads(p.read_text(encoding="utf-8"))
def same(a,b):
    np.testing.assert_allclose(a,b,rtol=0,atol=1e-10)
r=ROOT/'results/full'
a=read(r/'AUDIT.json')
s=read(r/'summary.json')
plan=read(ROOT/'configs/folds.json')
data=np.load(ROOT/'data/features/pamap2_features.npz')
y,p=data['y'],data['person']
cache=np.load(ROOT/'reports/submission/null_analysis_cache.npz')
h1,h2=cache['h1'],cache['h2']
assert h1.shape==(3,3,1000) and h2.shape==(3,10,5,1000)
p1,p2,pc,p3=[],[],[],[]
for i,src in enumerate(['pe_text','mpnet_text','pe_video']):
    info=a['sources'][src]
    obs=read(r/'h1'/src/'observed.json')
    for j,k in enumerate([2,3,5]):
        t=sum(x*x for x in obs['ranks'][str(k)]['rho'])
        same(t,s['H1'][3*i+j]['statistic'])
        same(h1[i,j].mean(),info['h1'][j]['null_mean'])
        p1.append(permutation_p(t,h1[i,j]))
    groups=[]
    for group in plan:
        scores=[]
        for f,u in enumerate(group['folds']):
            item=read(r/'observed'/src/group['name']/f'fold_{f}.json')
            row=[]
            for key in ['cca','minimal','ridge']:
                v=item[key]
                verify_predictions(v,np.isin(y,u),u,y,key)
                row.append(v['accuracy'])
            scores.append(row)
        means=np.mean(scores,axis=0)
        same(means,[info['groups'][group['name']][k] for k in ['cca','minimal','ridge']])
        groups.append(means)
    x=np.array(groups[1:])
    for j,k in enumerate(['cca','minimal','ridge']):
        z=info['random_summary'][k]
        same([x[:,j].mean(),x[:,j].std(ddof=1)],[z['mean'],z['sd']])
    null=h2[i].mean(axis=(0,1))
    same(null.mean(),info['null_summary']['mean'])
    p2.append(permutation_p(x[:,0].mean(),null))
    pc.append(signed_rank(x[:,0]-17/60,'greater'))
    p3.append(signed_rank(x[:,0]-x[:,1]))
    same(x[:,0]-x[:,1],s['H3'][i]['group_differences'])
    vals=[]
    total=np.zeros((18,18))
    for person in np.unique(p):
        valid=[]
        for f,u in enumerate(plan[0]['folds']):
            item=read(r/'lopo'/f'person_{person}'/src/'published'/f'fold_{f}.json')
            mask=(p==person)&np.isin(y,u)
            if not mask.any():
                assert 'skipped' in item
                continue
            v=item['cca']
            cm=verify_predictions(v,mask,u,y,src)[2]
            total[np.ix_(u,u)]+=cm
            valid.append(v['accuracy'])
        vals.append(np.mean(valid))
    same([np.mean(vals),np.std(vals,ddof=1),np.mean(total.diagonal()/total.sum(1))],
         [info['lopo'][key] for key in ('participant_mean','participant_sd','pooled_class_macro')])
for tests,raw,key in [(s['H1'],p1,'p'),(s['H2'],p2,'p_pairing'),(s['H2'],pc,'p_chance'),(s['H3'],p3,'p')]:
    same(raw,[v[key] for v in tests])
    same(holm(raw),[v[key+'_holm'] for v in tests])
lda=read(r/'supervised_lda.json')['people']
for row in lda:
    verify_predictions(row,p==row['person'],list(range(18)),y,'LDA')
same(np.mean([row['accuracy'] for row in lda]),a['lda']['participant_mean'])
print('Checked original transfer, H1/H2/H3, Holm adjustment, participant folds and LDA.')
