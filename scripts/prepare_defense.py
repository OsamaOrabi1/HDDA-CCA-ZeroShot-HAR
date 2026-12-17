"""Build a self-contained, checksummed transfer bundle from local research archives."""
import argparse
from collections import Counter
import json
from pathlib import Path
import pickle
import shutil
import sys
import tarfile
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from hdda_har.io import digest, read_json, unit, write_json
from hdda_har.protocol import NAMES, make_plan

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, help='Trusted local HAR paper checkout with PE caches')
    parser.add_argument('stage', type=Path, help='New, empty staging directory')
    args = parser.parse_args()
    har, out = args.archive.resolve(), args.stage.resolve()
    out.mkdir(parents=True, exist_ok=False)
    def copy(rel):
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, out / rel)
    prior = read_json(ROOT/'results/full/run.json')
    cfg = read_json(ROOT/'configs/study.json')
    plan = read_json(ROOT/'configs/folds.json')
    check(prior['config']==cfg and prior['plan']==plan==make_plan(cfg['regroupings'],cfg['seed']), 'HDDA settings changed')
    for rel, sha in {**prior['code'], **prior['inputs']}.items():
        rel = rel.replace('\\','/')
        check(digest(ROOT/rel)==sha, rel)
        if rel.startswith('src/') or rel.endswith('.npz'):
            copy(rel)
    for rel in ['scripts/run_defense.py','scripts/launch_defense.sh','scripts/prepare_defense.py',
                'configs/folds.json','configs/study.json','docs/DEFENSE_EXPERIMENTS.md']:
        copy(rel)
    clips = har/'experiments/skeleton_only_synthetic_imu/evidence/clips/pamap2_llm_plus_hy_log.json'
    kim = har/'experiments/kimodo_cycling_fullset/evidence/selected'
    logs = read_json(clips)
    selected = read_json(kim/'manifest.json')
    check(len(logs)==594 and sum('prompt' in r for r in logs)==176 and
          sum('source' in r for r in logs)==418, 'Unexpected motion bank')
    check(all('prompt' in r for r in logs if r['activity']=='cycling'), 'Non-HY cycling')
    check([r['seed'] for r in selected]==[0,1,2,5,6,9,11,12,13,14], 'Kimodo selection')
    for r in selected:
        check(r['activity']=='cycling' and digest(kim/(r['clip']+'.npy'))==r['sha256'],r['clip'])
    real = har/'data/feats/pamap2_pe_video_feat.pkl'
    skel = har/'data/feats/pamap2_peskel-llmhy_video_feat.pkl'
    def bank(path):
        # Trusted local HAR caches only. The server receives numeric NPZ files.
        data = pickle.loads(path.read_bytes())
        check(set(data)==set(NAMES), 'Unexpected labels')
        return [normalize([v[1] for v in data[n]]) for n in NAMES]
    def normalize(rows):
        x = np.stack(rows).astype(float)
        check(x.shape[1:]==(1024,) and np.isfinite(x).all() and (np.linalg.norm(x,axis=1)>0).all(), 'Bad clip vectors')
        return unit(x)
    R,S = bank(real),bank(skel)
    counts = {n:len(x) for n,x in zip(NAMES,S)}
    check(counts==Counter(r['activity'] for r in logs) and counts['cycling']==10, 'Skeleton counts')
    check(sum(map(len,R))==177 and all(len(s)>=len(r) for r,s in zip(R,S)), 'Video counts')
    def aggregate(bank):
        return unit(np.stack([v.mean(0) for v in bank]))
    vdir = out/'data/vectors'
    with np.load(vdir/'pe_video.npz') as v:
        check(v['labels'].tolist()==NAMES and np.allclose(v['emb'],aggregate(R),atol=1e-12,rtol=0),'PE baseline mismatch')
    with np.load(kim/'pe_features.npz') as f:
        check(set(f.files)=={r['clip'] for r in selected}|{'reference_cosine'} and
              float(f['reference_cosine'])>.99999,'Kimodo PE cache')
        K = normalize([f[r['clip']] for r in selected])
    def save(name, matrix):
        np.savez_compressed(vdir/(name+'.npz'),labels=NAMES,emb=matrix)
    full = aggregate(S)
    save('sk_filtered',full)
    save('cycle_hy',full)
    swapped = full.copy()
    swapped[NAMES.index('cycling')] = unit(K.mean(0))
    save('cycle_kimodo',swapped)
    draws = {}
    for seed in range(18120,18125):
        rng = np.random.default_rng(seed)
        ids = [np.sort(rng.choice(len(s),len(r),replace=False)) for r,s in zip(R,S)]
        name = f'matched_{seed}'
        draws[name] = dict(zip(NAMES,ids))
        save(name,aggregate([s[i] for s,i in zip(S,ids)]))
    for name, sources in [('primary',['pe_video','sk_filtered']),('cycling',['cycle_hy','cycle_kimodo']),('matched',list(draws))]:
        write_json(out/f'configs/{name}.json',{**cfg,'sources':sources})
    # Prior predictions are used for independent replay checks, never selection.
    baseline = {}
    for g in plan:
        for i in range(5):
            for src in ['pe_video','mpnet_text','pe_text']:
                key = f"{src}/{g['name']}/fold_{i}"
                a = read_json(ROOT/f'results/full/observed/{key}.json')['cca']
                baseline[key] = {k:a[k] for k in ('params','accuracy','test_indices','predictions','unseen','confusion')}
    check(baseline['mpnet_text/published/fold_3']['confusion'][0]==[11,123,179], 'Cycling baseline')
    write_json(out/'data/reference.json',baseline)
    write_json(out/'data/provenance.json',{'prior_run':prior['run_id'],'original_versions':prior['versions'],
        'source_sha256':{p.relative_to(har).as_posix():digest(p) for p in [real,skel,clips,kim/'manifest.json',kim/'pe_features.npz']},
        'skeleton_counts':counts,'real_counts':dict(zip(NAMES,map(len,R))),'kimodo_clips':selected,
        'matched_indices':draws,'unit_clip_then_unit_class_mean':True})
    files = sorted(p for p in out.rglob('*') if p.is_file())
    (out/'SHA256SUMS').write_bytes(''.join(f'{digest(p)}  {p.relative_to(out).as_posix()}\n' for p in files).encode())
    target = out.with_suffix('.tar.gz')
    with tarfile.open(target,'x:gz') as tar:
        for p in files+[out/'SHA256SUMS']:
            tar.add(p,arcname=p.relative_to(out).as_posix())
    print(target,digest(target),target.stat().st_size)

if __name__=='__main__':
    main()
