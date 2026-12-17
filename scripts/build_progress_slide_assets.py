"""Create large-label progress-slide plots from the unchanged audited results."""
from pathlib import Path
import ast
import hashlib
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT / "reports/progress_slides"
ASSETS=OUT / "assets"
SOURCES=["pe_text","mpnet_text","pe_video"]
LABELS=["PE text","MPNet text","PE video"]
COLORS=["#245B80","#B7543A","#177F85"]

def read(p):return json.loads(Path(p).read_text(encoding="utf-8"))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def save(fig,name):
    fig.savefig(ASSETS / (name+".png"),dpi=180,bbox_inches="tight",facecolor="white",pad_inches=.12)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True,exist_ok=True);ASSETS.mkdir(parents=True,exist_ok=True)
    audit=read(ROOT / "reports/final/AUDIT.json");summary=read(ROOT / "reports/final/summary.json")
    run=read(ROOT / "reports/final/run.json")
    if audit["audit_status"]!="passed" or not summary["full_study_complete"]:raise RuntimeError("Require complete audited results")
    for rel,expected in {**run["code"],**run["inputs"]}.items():
        if sha(ROOT / rel)!=expected:raise AssertionError("Changed numerical source/input: "+rel)
    cache=ROOT / "reports/submission/null_analysis_cache.npz"
    if sha(cache)!=read(cache.with_suffix(".json"))["cache_sha256"]:raise AssertionError("Null cache mismatch")
    with np.load(cache,allow_pickle=False) as f:h1=f["h1"];h2=f["h2"]
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":15,"axes.titlesize":17,"axes.labelsize":15,
        "xtick.labelsize":13,"ytick.labelsize":13,"legend.fontsize":12,"axes.spines.top":False,"axes.spines.right":False})
    fig,a=plt.subplots(figsize=(8.4,4.7),layout="constrained")
    a.hist(h1[1,1],bins=26,color=COLORS[1],alpha=.75,edgecolor="white")
    stat=next(d["statistic"] for d in summary["H1"] if d["source"]=="mpnet_text" and d["rank"]==3)
    a.axvline(stat,color="#17314B",lw=3,label="Correct pairing")
    a.set(xlabel="Alignment score (sum of squared correlations)",ylabel="Shuffled pairings")
    a.legend(loc="upper left");save(fig,"h1_mpnet_rank3")
    fig,axes=plt.subplots(1,3,figsize=(13.0,4.5),layout="constrained")
    for i,(s,a) in enumerate(zip(SOURCES,axes)):
        row=next(r for r in summary["H2"] if r["source"]==s)
        a.hist(h2[i].mean(axis=(0,1))*100,bins=26,color=COLORS[i],alpha=.75,edgecolor="white")
        a.axvline(row["accuracy"]*100,c="#17314B",lw=3)
        a.axvline(100*17/60,c="#7A828A",ls="--",lw=1.5)
        a.set(title=LABELS[i],xlabel="Unseen accuracy (%)",xlim=(8,65))
        a.text(.97,.92,f"{row['accuracy']*100:.2f}%",transform=a.transAxes,ha="right",va="top",fontweight="bold",fontsize=16)
    axes[0].set_ylabel("Shuffled pairings")
    save(fig,"h2_all_sources")
    fig,a=plt.subplots(figsize=(8.0,4.65),layout="constrained")
    diff=np.array(next(r["group_differences"] for r in summary["H3"] if r["source"]=="mpnet_text"))*100
    for i,v in enumerate(diff):a.plot([0,v],[i,i],color=COLORS[1] if v>0 else "#8D969E",lw=2)
    a.scatter(diff,range(10),c=[COLORS[1] if v>0 else "#8D969E" for v in diff],s=70)
    a.axvline(0,c="#17314B",lw=1);a.set_yticks(range(10),[f"Group {i+1}" for i in range(10)]);a.invert_yaxis()
    a.set(xlabel="CCA minus minimal CCA (percentage points)",xlim=(-4,15));a.grid(axis="x",alpha=.18)
    save(fig,"h3_mpnet_differences")
    fig,(a,b)=plt.subplots(2,1,figsize=(11.5,5.5),gridspec_kw={"height_ratios":[2.5,1]},sharex=True,layout="constrained")
    rows=audit["sources"]["mpnet_text"]["lopo"]["participants"]
    a.plot(range(9),[100*r["accuracy"] for r in rows],marker="o",c=COLORS[1],lw=2.4,ms=7)
    a.set(ylabel="Unseen accuracy (%)",ylim=(30,95));a.grid(axis="y",alpha=.18)
    b.bar(range(9),[r["activities"] for r in rows],color="#879BAB")
    for i,r in enumerate(rows):b.text(i,r["activities"]+.5,str(r["activities"]),ha="center",fontsize=13)
    b.set(ylabel="Activities",xlabel="Held-out participant",ylim=(0,23));b.set_xticks(range(9),[str(r["person"]) for r in rows])
    save(fig,"lopo_mpnet_coverage")
    selected=["standing","car driving","cycling","vacuum cleaning","running","Nordic walking"]
    vals=[100*audit["sources"]["mpnet_text"]["published_per_class"][c]["recall"] for c in selected]
    fig,a=plt.subplots(figsize=(11.8,4.6),layout="constrained")
    a.barh(range(6),vals,color=["#B7543A"]*3+["#177F85"]*3);a.invert_yaxis()
    a.set_yticks(range(6),["Standing","Car driving","Cycling","Vacuum cleaning","Running","Nordic walking"])
    for i,v in enumerate(vals):a.text(v+1.2,i,f"{v:.2f}%",va="center",fontsize=15)
    a.set(xlabel="Recall on the published class folds (%)",xlim=(0,113));a.grid(axis="x",alpha=.14)
    save(fig,"activity_failures")
    with np.load(ROOT / "data/features/pamap2_features.npz",allow_pickle=False) as f:y,person,names=f["y"],f["person"],f["class_names"].tolist()
    counts=np.array([[np.sum((y==c)&(person==p)) for p in range(101,110)] for c in range(18)])
    fig,a=plt.subplots(figsize=(12.6,7.4),layout="constrained")
    im=a.imshow(counts,cmap="Blues",aspect="auto");a.set_yticks(range(18),names);a.set_xticks(range(9),range(101,110));a.set_xlabel("Participant")
    fig.colorbar(im,ax=a,shrink=.7,label="Windows");save(fig,"full_class_coverage")
    recalls=np.array([[100*audit["sources"][s]["published_per_class"][n]["recall"] for s in SOURCES] for n in names])
    fig,a=plt.subplots(figsize=(10.9,7.2),layout="constrained")
    im=a.imshow(recalls,cmap="Blues",vmin=0,vmax=100,aspect="auto");a.set_yticks(range(18),names);a.set_xticks(range(3),LABELS)
    for i in range(18):
        for j in range(3):a.text(j,i,f"{recalls[i,j]:.0f}",ha="center",va="center",fontsize=13,color="white" if recalls[i,j]>60 else "#17314B")
    fig.colorbar(im,ax=a,shrink=.7,label="Recall (%)");save(fig,"full_activity_recalls")
    geom=read(ROOT / "reports/submission/visual_analysis.json")["geometry"]
    fig,a=plt.subplots(figsize=(8.2,4.5),layout="constrained")
    a.plot(range(1,379),100*np.array(geom["sensor_cumulative"]),c="#245B80",lw=2.4)
    for k in [32,128]:
        value=100*geom["sensor_cumulative"][k-1];a.scatter(k,value,c="#B7543A",s=60);a.annotate(f"{k} PCs: {value:.1f}%",(k,value),xytext=(9,-26),textcoords="offset points",fontsize=14)
    a.set(xlabel="Sensor PCs retained",ylabel="Explained variance (%)",ylim=(0,105));a.grid(alpha=.2);save(fig,"sensor_pca")
    fig,a=plt.subplots(figsize=(7.3,4.2),layout="constrained")
    for i,s in enumerate(SOURCES):
        d=read(ROOT / "results/full/h1" / s / "observed.json")
        a.plot(range(1,18),d["rho_description"],color=COLORS[i],lw=1.5,marker=["o","s","^"][i],markevery=(i,3),ms=5,label=LABELS[i])
    a.plot(range(1,18),d["rho_onehot"],color="#17314B",ls="--",lw=1.2,label="Class labels")
    a.set(xlabel="Canonical component",ylabel="Correlation",ylim=(.45,1.02));a.legend(fontsize=11);save(fig,"cca_invariance")
    testlabels={
      'test_378_features_and_parseval':'378 features and FFT energy',
      'test_cca_matches_direct_covariance_solution':'CCA versus direct covariance solution',
      'test_correct_raw_sensor_columns':'Correct raw sensor columns',
      'test_segment_boundaries_and_window_compatibility':'Segments and window start schedule',
      'test_full_rank_invariance_to_onehot_and_permutation':'Full-rank CCA and label invariance',
      'test_rank_restriction_uses_semantic_geometry':'Rank restriction uses description geometry',
      'test_no_outer_feature_or_description_leakage':'No outer feature or description leakage',
      'test_ridge_matches_closed_form':'Ridge versus direct linear solve',
      'test_ridge_prediction_preserves_unseen_orthogonal_components':'Ridge keeps full unseen-vector geometry',
      'test_folds_and_chance':'Fixed folds and correct chance levels',
      'test_macro_metric_and_statistics':'Macro accuracy and statistical calculations',
      'test_macro_not_window_weighted_accuracy':'Macro rather than window-weighted accuracy',
      'test_incorrect_accuracy_is_rejected':'Reject wrong saved accuracy',
      'test_outside_candidate_prediction_is_rejected':'Reject predictions outside candidate set',
      'test_wrong_window_indices_are_rejected':'Reject incorrect test-window indices',
      'test_wrong_confusion_is_rejected':'Reject incorrect confusion matrices',
      'test_plus_one_ties_and_multiplicity':'Plus-one p-values, ties and Holm correction'}
    found=[]
    for path in [ROOT/'tests/test_science.py',ROOT/'tests/test_results_audit.py']:
        tree=ast.parse(path.read_text())
        found += [n.name for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name.startswith('test_')]
    if set(found)!=set(testlabels) or len(found)!=17:raise AssertionError('Test coverage labels do not match actual test methods')
    values={'run_id':run['run_id'],'summary':summary,'audit':audit,'source_labels':LABELS,'source_keys':SOURCES,
            'tests':[{'method':name,'label':testlabels[name]} for name in found],
            'assets':{p.stem:str(p.relative_to(ROOT)) for p in sorted(ASSETS.glob('*.png'))}}
    (OUT/'deck_data.json').write_text(json.dumps(values,indent=2)+'\n',encoding='utf-8')
    (OUT/'assets_manifest.json').write_text(json.dumps({'run_id':run['run_id'],'generator_sha256':sha(Path(__file__)),
        'plots':{p.name:sha(p) for p in sorted(ASSETS.glob('*.png'))}},indent=2)+'\n',encoding='utf-8')
    print('Prepared nine slide plots, audited metrics and exact 17-test coverage')


if __name__=='__main__':main()
