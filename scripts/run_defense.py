"""Exploratory HDDA defense follow-up. Run inside a fresh prepared bundle."""
from pathlib import Path
import csv
import platform
import importlib.metadata
import sys
import time
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from hdda_har.io import digest, read_json, write_json, unit
from hdda_har.experiment import load_data, make_bases, one_result, transfer
from hdda_har.linear import LinearMap, cca_grid, select_model
from hdda_har.protocol import NAMES, make_plan

OUT = ROOT/'results'
START = time.monotonic()
METHODS = ['cca','minimal','ridge']
OLD = ['pe_video','pe_text','mpnet_text']
MAIN = ['pe_video','sk_filtered']

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def status(stage, **info):
    obj = dict(stage=stage,elapsed_seconds=round(time.monotonic()-START,2),**info)
    print(obj,flush=True)
    write_json(OUT/'status.json',obj)

def table(file, rows):
    with (OUT/file).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def check_result(a, y, mask, candidates):
    idx=np.flatnonzero(mask)
    pred=np.asarray(a['predictions'])
    require(a['unseen']==candidates and np.array_equal(a['test_indices'],idx),'Test set mismatch')
    require(pred.shape==idx.shape and np.isin(pred,candidates).all(),'Invalid prediction')
    cm=np.array([[np.sum((y[idx]==c)&(pred==d)) for d in candidates] for c in candidates])
    require(np.array_equal(cm,a['confusion']),'Inconsistent confusion counts')
    recalls={c:cm[i,i]/sum(cm[i]) for i,c in enumerate(candidates) if sum(cm[i])}
    require(abs(np.mean(list(recalls.values()))-a['accuracy'])<1e-12,'Macro mismatch')
    return recalls

def check_replay(a,ref,key):
    for field in ('params','test_indices','unseen','confusion','predictions'):
        require(a[field]==ref[field],f'Original replay mismatch {key} {field}')

def paired(rows, sources):
    pairs=[]
    for src in sources:
        for method in METHODS:
            for g in PLAN:
                name=g['name']
                a,b=[next(x for x in rows if x['group']==name and x['source']==s and x['method']==method)
                     for s in ('pe_video',src)]
                pairs.append(dict(group=name,method=method,source=src,real=a['class_macro'],alternative=b['class_macro'],
                    delta_pp=100*(b['class_macro']-a['class_macro']),real_fold=a['fold_macro'],
                    alternative_fold=b['fold_macro'],fold_delta_pp=100*(b['fold_macro']-a['fold_macro'])))
    return pairs

def score_sources(sources):
    rows,classes=[],[]
    for s in sources:
        for g in PLAN:
            name=g['name']
            for m in METHODS:
                recalls,folds={},[]
                for i,u in enumerate(g['folds']):
                    key=f'{s}/{name}/fold_{i}'
                    item=read_json(OUT/f'observed/{key}.json')
                    require(item['training_classes']==sorted(set(range(18))-set(u)),'Training labels')
                    a=item[m]
                    r=check_result(a,Y,np.isin(Y,u),u)
                    if s=='pe_video' and m=='cca':
                        check_replay(a,REF[key],key)
                    folds.append(a['accuracy'])
                    recalls.update(r)
                    for c,v in r.items():
                        classes.append(dict(source=s,group=name,fold=i,method=m,activity=NAMES[c],recall=v,
                                            support=int(sum(Y==c)),candidates=len(u)))
                require(len(recalls)==18,'Missing activities')
                rows.append(dict(source=s,group=name,method=m,class_macro=np.mean(list(recalls.values())),
                                 fold_macro=np.mean(folds)))
    return rows,classes

def cycling():
    u=PLAN[0]['folds'][3]
    require(u==[5,4,6],'Cycling fold')
    require(np.flatnonzero(np.any(V['cycle_hy']!=V['cycle_kimodo'],axis=1)).tolist()==[5],'Swap is not isolated')
    require(np.array_equal(V['cycle_hy'],V['sk_filtered']),'HY mismatch')
    base,inner=make_bases(X,Y,P,sorted(set(range(18))-set(u)),CFG)
    mask=np.isin(Y,u)
    results={}
    for s in ['cycle_hy','cycle_kimodo']:
        params,val,_=select_model(inner,V[s],cca_grid(CFG))
        model=LinearMap(base,V[s],params)
        a=one_result(model,mask,u,Y,params,val)
        check_result(a,Y,mask,u)
        features,desc=model.embeddings(mask,u)
        a['scores']=unit(features)@unit(desc).T
        results[s]=a
    A,B=results.values()
    require(A['params']==B['params'] and A['inner_score']==B['inner_score'] and
            np.array_equal(A['test_indices'],B['test_indices']) and
            np.allclose(A['scores'][:,1:],B['scores'][:,1:],rtol=0,atol=1e-12),'Swap changed training or controls')
    require(np.array_equal(A['predictions'],read_json(OUT/'observed/sk_filtered/published/fold_3.json')['cca']['predictions']),'HY replay')
    require(list(A['class_support'])==[313,184,358],'Unexpected cycling support')
    write_json(OUT/'cycling.json',results)
    table('cycling.csv',[dict(source=s,true=NAMES[c],predicted=NAMES[d],count=int(a['confusion'][i][j]))
          for s,a in results.items() for i,c in enumerate(u) for j,d in enumerate(u)])

def diagnostics():
    rows=[]
    for s in OLD:
        for g in PLAN:
            for i,u in enumerate(g['folds']):
                key=f"{s}/{g['name']}/fold_{i}"
                a=REF[key]
                mask=np.isin(Y,u)
                check_result(a,Y,mask,u)
                base,_=make_bases(X,Y,P,sorted(set(range(18))-set(u)),CFG,inner=False)
                model=LinearMap(base,V[s],a['params'])
                x,d=model.embeddings(mask,u)
                scores=unit(x)@unit(d).T
                pred=np.array(u)[scores.argmax(1)]
                require(np.array_equal(pred,a['predictions']),'Margin replay '+key)
                for k,c in enumerate(u):
                    idx=Y[mask]==c
                    margin=scores[idx,k]-np.delete(scores[idx],k,axis=1).max(1)
                    for j,t in enumerate(u):
                        rows.append(dict(source=s,group=g['name'],fold=i,activity=NAMES[c],candidate=NAMES[t],
                            support=int(sum(idx)),count=int(a['confusion'][k][j]),prediction_share=np.mean(pred==t),
                            median_true_margin=np.median(margin)))
    table('errors.csv',rows)

def ablations():
    ref=CFG['minimal']
    arms={'minimal':ref,'sensor_ridge':dict(ref,alpha_x=.01),'description_ridge':dict(ref,alpha_y=.01),
          'both_ridge':dict(ref,alpha_x=.01,alpha_y=.01),'sensor_pca':dict(ref,x_components=128),
          'description_pca':dict(ref,y_components=5),'weighting':dict(ref,rho_weighted=True)}
    write_json(OUT/'arms.json',arms)
    rows=[]
    for g in PLAN:
        name=g['name']
        for i,u in enumerate(g['folds']):
            mask=np.isin(Y,u)
            base,_=make_bases(X,Y,P,sorted(set(range(18))-set(u)),CFG,inner=False)
            for s in OLD:
                for arm,params in arms.items():
                    a=one_result(LinearMap(base,V[s],params),mask,u,Y,params)
                    r=check_result(a,Y,mask,u)
                    write_json(OUT/f'ablation/{s}/{name}/{i}_{arm}.json',a)
                    for c,v in r.items():
                        rows.append(dict(source=s,group=name,fold=i,arm=arm,activity=NAMES[c],recall=v))
    table('ablation.csv',rows)

def people():
    rows=[]
    eligible=[c for c in range(18) if len(np.unique(P[Y==c]))>=3]
    ridge=[dict(x_components=None,y_components=None,alpha_x=a) for a in CFG['ridge_alphas']]
    for p in np.unique(P):
        for i,u in enumerate(PLAN[0]['folds']):
            held=P==p
            mask=held & np.isin(Y,u)
            if not mask.any():
                write_json(OUT/f'people/{p}/{i}_skip.json',dict(unseen=u,reason='No unseen examples'))
                continue
            base,inner=make_bases(X,Y,P,sorted(set(range(18))-set(u)),CFG,p)
            require(not (base.mask & held).any() and all(not ((b.mask|m)&held).any() for b,m,_ in inner),'Person overlap')
            for s in OLD+['sk_filtered']:
                for m in METHODS:
                    kind='ridge' if m=='ridge' else 'cca'
                    params,val=(CFG['minimal'],None) if m=='minimal' else select_model(
                        inner,V[s],ridge if m=='ridge' else cca_grid(CFG),kind)[:2]
                    model=LinearMap(base,V[s],params,kind)
                    a=one_result(model,mask,u,Y,params,val)
                    check_result(a,Y,mask,u)
                    all_labels=list(range(18))
                    general=one_result(model,held,all_labels,Y,params,val)
                    check_result(general,Y,held,all_labels)
                    write_json(OUT/f'people/{p}/{i}_{s}_{m}.json',dict(training_classes=base.classes,restricted=a,general=general))
                    for mode,t in [('restricted',a),('general',general)]:
                        for c in t['unseen']:
                            idx=Y[t['test_indices']]==c
                            if not idx.any(): continue
                            role='unseen' if c in u else ('seen' if c in base.classes else 'unavailable')
                            rows.append(dict(person=p,fold=i,source=s,method=m,mode=mode,activity=NAMES[c],role=role,
                                supported_by_three=c in eligible,n=int(idx.sum()),correct=int(sum(t['predictions'][idx]==c)),
                                chance=1/len(t['unseen'])))
        status('participant checks',person=int(p))
    table('participant_counts.csv',rows)
    summary=[]
    for s in OLD+['sk_filtered']:
        for m in METHODS:
            subset=[r for r in rows if r['source']==s and r['method']==m]
            def macro(mode,role,stable=False):
                part=[r for r in subset if r['mode']==mode and r['role']==role and (not stable or r['supported_by_three'])]
                by_class={}
                for r in part:
                    x=by_class.setdefault(r['activity'],np.zeros(3))
                    x += [r['correct'],r['n'],r['n']*r['chance']]
                return np.mean([[a/b,c/b] for a,b,c in by_class.values()],axis=0)
            S,U=[macro('general',role)[0] for role in ('seen','unseen')]
            x,ch=macro('restricted','unseen')
            stable,sch=macro('restricted','unseen',True)
            summary.append(dict(source=s,method=m,restricted=x,chance=ch,restricted_stable=stable,stable_chance=sch,
                                seen=S,unseen=U,harmonic=2*S*U/(S+U) if S+U else 0))
    table('participant_summary.csv',summary)
    require(len(list((OUT/'people').glob('*/*_skip.json')))==2,'Unexpected empty folds')

if __name__=='__main__':
    OUT.mkdir(exist_ok=False)
    CFG=read_json(ROOT/'configs/primary.json')
    PLAN=read_json(ROOT/'configs/folds.json')
    require(make_plan(CFG['regroupings'],CFG['seed'])==PLAN,'Plan mismatch')
    REF=read_json(ROOT/'data/reference.json')
    draws=read_json(ROOT/'configs/matched.json')['sources']
    swap=read_json(ROOT/'configs/cycling.json')['sources']
    X,Y,P,V=load_data(ROOT/'data/features/pamap2_features.npz',ROOT/'data/vectors',OLD+['sk_filtered']+draws+swap)
    require(X.shape==(5146,378) and len(np.unique(P))==9 and CFG['sources']==MAIN,'Input mismatch')
    write_json(OUT/'run.json',dict(manifest=digest(ROOT/'SHA256SUMS'),python=platform.python_version(),
        versions={k:importlib.metadata.version(k) for k in ['numpy','scipy','scikit-learn']},protocol='exploratory'))
    status('published folds')
    transfer(X,Y,P,{s:V[s] for s in MAIN},CFG,OUT,groups=['published'])
    status('ten regroupings')
    transfer(X,Y,P,{s:V[s] for s in MAIN},CFG,OUT,groups=[g['name'] for g in PLAN[1:]])
    rows,classes=score_sources(MAIN)
    table('scores.csv',rows)
    table('classes.csv',classes)
    pairs=paired(rows,['sk_filtered'])
    table('pairs.csv',pairs)
    diff=[p['delta_pp'] for p in pairs if p['method']=='cca' and p['group']!='published']
    require(len(diff)==10,'Incomplete pairs')
    write_json(OUT/'primary.json',dict(mean_delta_pp=np.mean(diff),sd_pp=np.std(diff,ddof=1),
        positive=sum(v>0 for v in diff),published=pairs[0],class_chance=5/18,fold_chance=17/60,original_replays=55))
    status('primary checked, cycling')
    cycling()
    status('matched clip counts')
    transfer(X,Y,P,{s:V[s] for s in draws},CFG,OUT)
    extra,detail=score_sources(draws)
    table('matched_classes.csv',detail)
    table('matched_pairs.csv',paired(rows+extra,draws))
    status('error diagnostics')
    diagnostics()
    status('fixed H3 comparisons')
    ablations()
    status('held-out people and 18-label pilot')
    people()
    status('complete')
