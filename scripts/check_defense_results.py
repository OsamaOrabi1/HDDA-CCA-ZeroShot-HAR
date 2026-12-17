"""Recalculate the defense results from saved predictions, without fitting models."""
import csv
import hashlib
import json
from pathlib import Path
from collections import defaultdict
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
D = ROOT/'results/defense_20261217_4d83e5b2'
R = D/'results'
OUT = ROOT/'reports/defense'
OUT.mkdir(exist_ok=True, parents=True)

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def rows(name):
    with (R/name).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def close(x,y):
    np.testing.assert_allclose(x,y,rtol=0,atol=1e-10)

def check(a,mask,u):
    ix = np.flatnonzero(mask)
    pred = np.asarray(a['predictions'])
    assert np.array_equal(ix,a['test_indices']) and a['unseen']==u
    assert len(pred)==len(ix)==a['n_test'] and np.isin(pred,u).all()
    cm = np.bincount(y[ix]*18+pred,minlength=324).reshape(18,18)[np.ix_(u,u)]
    assert np.array_equal(cm,a['confusion']) and np.array_equal(cm.sum(1),a['class_support'])
    rec = {c:cm[i,i]/cm[i].sum() for i,c in enumerate(u) if cm[i].sum()}
    close(np.mean(list(rec.values())),a['accuracy'])
    return rec

if not __debug__:
    raise RuntimeError('Run without -O so integrity checks are enabled')
assert sha(D.with_suffix('.tar.gz'))=='e62a58f3be663022f5f1095336b21bf926afb9965d8fdec07b7b3539136bf10e'
for row in (D/'RESULTS.sha256').read_text().splitlines():
    h,name=row.split('  ',1)
    assert sha(D/name)==h, name
assert read(R/'status.json')['stage']=='complete' and int((D/'exit_code').read_text())==0
assert sha(D/'SHA256SUMS')==read(R/'run.json')['manifest']
inputs={path:h for h,path in (line.split('  ',1) for line in (D/'SHA256SUMS').read_text().splitlines())}
for rel in ('data/features/pamap2_features.npz','configs/folds.json','scripts/run_defense.py'):
    assert sha(ROOT/rel)==inputs[rel]
with np.load(ROOT/'data/features/pamap2_features.npz') as data:
    y,p,names=data['y'].astype(int),data['person'],data['class_names'].tolist()
groups=read(ROOT/'configs/folds.json')
methods=['cca','minimal','ridge']
orig=['pe_text','mpnet_text','pe_video']
sources=orig+['sk_filtered']
draws=[f'matched_{n}' for n in range(18120,18125)]
summary={}
scores={}
class_scores=defaultdict(list)
ab=defaultdict(list)
arms=read(R/'arms.json')
assert len(arms)==7
for g in groups:
    group=g['name']
    for src in sources+draws:
        rec=defaultdict(dict)
        for k,u in enumerate(g['folds']):
            mask=np.isin(y,u)
            rel=f'observed/{src}/{group}/fold_{k}.json'
            item=read((ROOT/'results/full' if src in orig[:2] else R)/rel)
            if src=='pe_video':
                ref=read(ROOT/'results/full'/rel)['cca']
                assert all(item['cca'][field]==ref[field] for field in ('params','test_indices','predictions'))
            for m in methods:
                rec[m].update(check(item[m],mask,u))
            if src in orig:
                for arm,params in arms.items():
                    a=read(R/f'ablation/{src}/{group}/{k}_{arm}.json')
                    assert params==a['params']
                    v=check(a,mask,u)
                    if arm=='minimal':
                        assert a['predictions']==item['minimal']['predictions']
                    if group!='published':
                        ab[src,arm].extend(v.values())
        for m in methods:
            assert len(rec[m])==18
            scores[src,group,m]=np.mean(list(rec[m].values()))
            if group!='published' and m=='cca':
                class_scores[src].append([rec[m][c] for c in range(18)])
for name in ['pairs.csv','matched_pairs.csv']:
    for a in rows(name):
        x,z=[scores[s,a['group'],a['method']] for s in ('pe_video',a['source'])]
        close([x,z,100*(z-x)],[float(a[t]) for t in ('real','alternative','delta_pp')])
averages={src:{m:float(np.mean([scores[src,g['name'],m] for g in groups[1:]])) for m in methods}
          for src in sources+draws}
diff=np.array([100*(scores['sk_filtered',g['name'],'cca']-scores['pe_video',g['name'],'cca']) for g in groups[1:]])
primary=read(R/'primary.json')
close([diff.mean(),diff.std(ddof=1),sum(diff>0)],[primary[k] for k in ('mean_delta_pp','sd_pp','positive')])
summary['mean_class_recall']=averages
summary['skeleton_minus_video_pp']=diff.tolist()
summary['matched_mean']=np.mean([averages[s]['cca'] for s in draws])
summary['by_activity']={s:dict(zip(names,np.mean(class_scores[s],axis=0))) for s in sources}
summary['ablations']={s:{a:np.mean(ab[s,a]) for a in arms} for s in orig}
cy=read(R/'cycling.json')
for a in cy.values():
    u=[5,4,6]
    check(a,np.isin(y,u),u)
    assert np.array_equal(np.array(u)[np.argmax(a['scores'],1)],a['predictions'])
A,B=cy['cycle_hy'],cy['cycle_kimodo']
assert A['params']==B['params'] and A['inner_score']==B['inner_score']
close(np.asarray(A['scores'])[:,1:],np.asarray(B['scores'])[:,1:])
summary['cycling_fold']={s:a['accuracy'] for s,a in cy.items()}
people={}
for s in sources:
    for m in methods:
        total=defaultdict(lambda:np.zeros((18,2)))
        stable=[c for c in range(18) if len(np.unique(p[y==c]))>=3]
        for person in np.unique(p):
            held=p==person
            for k,u in enumerate(groups[0]['folds']):
                mask=held & np.isin(y,u)
                if not mask.any():
                    assert (R/f'people/{person}/{k}_skip.json').exists()
                    continue
                a=read(R/f'people/{person}/{k}_{s}_{m}.json')
                tr=set(y[~held])-set(u)
                assert set(a['training_classes'])==tr
                for mode,idx,labels in [('restricted',mask,u),('general',held,list(range(18)))]:
                    item=a[mode]
                    check(item,idx,labels)
                    for c,row in zip(labels,np.array(item['confusion'])):
                        role='restricted' if mode=='restricted' else 'unseen' if c in u else 'seen' if c in tr else 'other'
                        total[role][c]+=[row[labels.index(c)],row.sum()]
        def macro(role,which):
            correct,count=total[role][which].T
            return np.mean(correct[count>0]/count[count>0])
        assert total['unseen'][:,1].sum()==total['restricted'][:,1].sum()==len(y)
        seen,unseen=[macro(role,list(range(18))) for role in ['seen','unseen']]
        d=dict(restricted=macro('restricted',list(range(18))),restricted_stable=macro('restricted',stable),
               seen=seen,unseen=unseen,harmonic=2*seen*unseen/(seen+unseen))
        r=next(t for t in rows('participant_summary.csv') if t['source']==s and t['method']==m)
        close(list(d.values()),[float(r[k]) for k in d])
        people[f'{s}/{m}']=d
summary['participant']=people
for sub,n in [('observed',385),('ablation',1155),('people',518)]:
    assert len(list((R/sub).rglob('*.json')))==n
summary['verification']='Archive and file hashes, fold membership, prediction counts, confusion matrices, recall, paired scores, prior PE baseline, cycling controls and participant summaries checked.'
(OUT/'verified_metrics.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n',encoding='utf-8')
print(summary['verification'],averages,summary['matched_mean'],summary['cycling_fold'])
