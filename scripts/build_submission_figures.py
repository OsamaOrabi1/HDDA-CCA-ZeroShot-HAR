"""Generate reproducible publication figures from the audited, unchanged run.

No classifiers are tuned or trained here. Extra geometry/weight analyses use the
saved features/weights and are explicitly descriptive. Null arrays are cached
after checking all expected assignment IDs against the recorded seed.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.colors import ListedColormap, BoundaryNorm
import numpy as np
from threadpoolctl import threadpool_limits

ROOT=Path(__file__).resolve().parents[1]
SUB=ROOT / "reports/submission"
FIG=SUB / "figures"
RAW=ROOT / "results/full"
SOURCES=["pe_text","mpnet_text","pe_video"]
LABELS=["PE text","MPNet text","PE video"]
COLORS=["#23649B","#B74F30","#39816C"]
METHODS=["cca","minimal","ridge"]
SHORT=["Lying","Sitting","Standing","Walking","Running","Cycling","Nordic walk","Watching TV","Computer work","Car driving","Asc. stairs","Desc. stairs","Vacuuming","Ironing","Laundry","House clean","Soccer","Rope jump"]


def read(path): return json.loads(Path(path).read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def unit(x): return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-15)


def style():
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8.5,"axes.titlesize":10,"axes.labelsize":8.5,
        "xtick.labelsize":8,"ytick.labelsize":8,"legend.fontsize":8,"axes.spines.top":False,"axes.spines.right":False,
        "axes.titlepad":9,"axes.labelpad":5,"pdf.fonttype":42,"ps.fonttype":42,"figure.facecolor":"white","savefig.facecolor":"white"})


FIGURES=[]
def save(fig,name,description):
    # Design for the final single-column report width, so labels stay readable.
    fig.set_size_inches(min(fig.get_figwidth(),7.2),fig.get_figheight(),forward=True)
    fig.savefig(FIG / f"{name}.pdf",bbox_inches="tight",pad_inches=.07)
    fig.savefig(FIG / f"{name}.png",dpi=220,bbox_inches="tight",pad_inches=.07)
    plt.close(fig)
    FIGURES.append({"file":name,"description":description})
    print("Figure:",name,flush=True)


def null_arrays(run,refresh=False):
    cache=SUB / "null_analysis_cache.npz"
    meta=SUB / "null_analysis_cache.json"
    audit_sha=sha(RAW / "AUDIT.json")
    if cache.exists() and meta.exists() and not refresh:
        m=read(meta)
        if m["run_id"]!=run["run_id"] or m["audit_sha256"]!=audit_sha or m["cache_sha256"]!=sha(cache):
            raise RuntimeError("Null cache identity mismatch; use --refresh-cache")
        with np.load(cache,allow_pickle=False) as f: return f["h1"],f["h2"]
    n=run["config"]["permutations"]
    rng=np.random.default_rng(run["config"]["permutation_seed"])
    permutations=[rng.permutation(18).tolist() for _ in range(n)]
    h1=np.empty((3,3,n)); h2=np.empty((3,10,5,n))
    with ThreadPoolExecutor(max_workers=16) as pool:
        for si,source in enumerate(SOURCES):
            paths=[RAW / "h1" / source / "permutations" / f"{i:04d}.json" for i in range(n)]
            for i,d in enumerate(pool.map(read,paths)):
                if d["index"]!=i or d["permutation"]!=permutations[i]: raise AssertionError("H1 cache ID mismatch")
                h1[si,:,i]=[d["statistics"][str(r)] for r in [2,3,5]]
            for gi in range(10):
                for fold in range(5):
                    paths=[RAW / "null" / source / f"random_{gi:02d}" / f"fold_{fold}" / f"{i:04d}.json" for i in range(n)]
                    for i,d in enumerate(pool.map(read,paths)):
                        if d["index"]!=i or d["permutation"]!=permutations[i]: raise AssertionError("H2 cache ID mismatch")
                        h2[si,gi,fold,i]=d["accuracy"]
                print(f"Cached nulls {source} group {gi+1}/10",flush=True)
    np.savez_compressed(cache,h1=h1,h2=h2)
    meta.write_text(json.dumps(dict(run_id=run["run_id"],audit_sha256=audit_sha,cache_sha256=sha(cache),
        axes={"h1":"source, description_rank[2,3,5], permutation","h2":"source, regrouping, fold, permutation"}),indent=2)+"\n",encoding="utf-8")
    return h1,h2


def pipeline():
    fig,ax=plt.subplots(figsize=(9.1,2.65));ax.set(xlim=(0,10),ylim=(0,3));ax.axis("off")
    def box(x,y,w,h,text,color):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=.06,rounding_size=.07",facecolor=color,edgecolor="#87929A",lw=.8))
        ax.text(x+w/2,y+h/2,text,ha="center",va="center",fontsize=8.5,linespacing=1.4)
    box(.08,1.8,1.9,.85,"PAMAP2 windows\n5,146 × 378 statistics","#E8F0F6")
    box(.08,.3,1.9,.85,"Frozen descriptions\n18 activity prototypes","#E9F1EB")
    box(2.65,1.8,2.05,.85,"Seen-only scaling\nand sensor PCA","#E8F0F6")
    box(2.65,.3,2.05,.85,"Seen-only\ndescription PCA","#E9F1EB")
    box(5.4,.95,1.8,1.2,"CCA / ridge fit\non seen activities\nNested selection","#FAEEE3")
    box(7.9,.95,1.98,1.2,"Unseen prediction\n3–4 candidates\nCosine similarity","#F0EAF3")
    for a,b in [((2.05,2.2),(2.56,2.2)),((2.05,.72),(2.56,.72)),((4.76,2.2),(5.34,1.78)),((4.76,.72),(5.34,1.22)),((7.26,1.5),(7.84,1.5))]:
        ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=12,color="#53616A",lw=1))
    ax.text(5.0,2.9,"All preprocessing and tuning exclude outer unseen labels",ha="center",fontsize=9,color="#3B4650")
    save(fig,"01_pipeline","Study pipeline and separation of seen-only fitting from unseen candidate prediction.")


def coverage(y,person):
    people=np.unique(person); counts=np.array([[np.sum((y==c)&(person==p)) for p in people] for c in range(18)])
    fig,(a,b)=plt.subplots(1,2,figsize=(9.0,5.3),gridspec_kw={"width_ratios":[2,1]},layout="constrained")
    im=a.imshow(counts,cmap="Blues",aspect="auto")
    a.set_xticks(range(9),[str(p) for p in people],rotation=45);a.set_yticks(range(18),SHORT)
    a.set(xlabel="Participant",title="(a) Activity × participant counts")
    for i in range(18):
        for j in range(9):
            if counts[i,j]: a.text(j,i,str(counts[i,j]),ha="center",va="center",fontsize=6.5,color="white" if counts[i,j]>counts.max()*.56 else "#222222")
    fig.colorbar(im,ax=a,shrink=.65,label="Windows")
    b.barh(np.arange(18),counts.sum(1),color="#8AAFC5");b.invert_yaxis();b.set_yticks(range(18),[])
    for i,n in enumerate((counts>0).sum(1)): b.text(counts[i].sum()+8,i,f"{n} {'person' if n==1 else 'people'}",va="center",fontsize=7)
    b.set(xlabel="Windows",title="(b) Activity support",xlim=(0,840));b.grid(axis="x",alpha=.15)
    save(fig,"02_data_coverage","Counts, class imbalance and participant coverage in the actual prepared windows.")
    return counts


def geometry(X,vectors):
    sd=X.std(0);sd[sd<1e-12]=1;Z=(X-X.mean(0))/sd
    cov=Z.T@Z/(len(Z)-1);eig=np.maximum(np.linalg.eigvalsh(cov)[::-1],0)
    fig,ax=plt.subplots(1,3,figsize=(9.0,2.65),layout="constrained")
    ax[0].semilogy(np.arange(1,379),np.maximum(eig,1e-14),color="#23649B")
    ax[0].axhline(eig[0]*1e-12,color="#777777",ls="--",lw=.8,label="Rank tolerance")
    ax[0].set(xlabel="Sensor component",ylabel="Covariance eigenvalue",title="(a) Sensor eigenvalue spectrum");ax[0].legend(fontsize=7)
    cs=np.cumsum(eig)/eig.sum();ax[1].plot(np.arange(1,379),cs,color="#23649B")
    for k in [32,128]: ax[1].scatter(k,cs[k-1],c="#B74F30",s=20);ax[1].annotate(str(k),(k,cs[k-1]),xytext=(3,-12),textcoords="offset points",fontsize=7)
    ax[1].set(xlabel="Sensor PCs retained",ylabel="Cumulative variance",title="(b) Sensor PCA",ylim=(0,1.04))
    yc={}
    for si,V in enumerate(vectors):
        s=np.linalg.svd(V-V.mean(0),compute_uv=False);cv=np.cumsum(s*s)/sum(s*s);yc[SOURCES[si]]=cv.tolist()
        ax[2].plot(np.arange(1,19),cv,marker=".",ms=3,label=LABELS[si],color=COLORS[si])
    ax[2].set(xlabel="Description PCs retained",ylabel="Cumulative variance",title="(c) Description PCA",ylim=(0,1.04));ax[2].legend(fontsize=7)
    for a in ax: a.grid(alpha=.18)
    save(fig,"03_geometry","Eigenvalue conditioning and explained variance of sensor/description spaces; all-class descriptive analysis only.")
    fig,a=plt.subplots(figsize=(6.5,5.2),layout="constrained")
    correlation=np.nan_to_num(np.corrcoef(Z,rowvar=False))
    im=a.imshow(np.clip(correlation,-1,1),vmin=-1,vmax=1,cmap="RdBu_r",rasterized=True)
    for j in [90,180,270,360]:a.axhline(j-.5,c="#555555",lw=.45);a.axvline(j-.5,c="#555555",lw=.45)
    a.set(xlabel="Feature index",ylabel="Feature index",title="Standardized sensor-feature correlations")
    fig.colorbar(im,ax=a,shrink=.8,label="Pearson correlation")
    save(fig,"A1_feature_correlations","Full 378-feature correlation structure, before any model fit.")
    return {"sensor_rank":int(np.sum(eig>eig[0]*1e-12)),"sensor_cumulative":cs.tolist(),"description_cumulative":yc}


def h1plots(h1,summary):
    fig,axes=plt.subplots(3,3,figsize=(9.0,6.25),layout="constrained")
    for si,s in enumerate(SOURCES):
        for ri,r in enumerate([2,3,5]):
            a=axes[si,ri];row=next(d for d in summary["H1"] if d["source"]==s and d["rank"]==r)
            a.hist(h1[si,ri],bins=30,color=COLORS[si],alpha=.72,edgecolor="white",lw=.25)
            a.axvline(row["statistic"],color="#222222",lw=1.4)
            a.set(title=f"{LABELS[si]}, r = {r}",xlabel=r"$\sum_j \rho_j^2$",ylabel="Permutation count")
            a.text(.04,.93,f"Holm p = {row['p_holm']:.4f}",transform=a.transAxes,va="top",fontsize=7.5,
                   bbox=dict(facecolor="white",alpha=.85,edgecolor="none",pad=2))
    save(fig,"04_h1_nulls","All nine rank-restricted H1 null distributions; black lines are true pairing statistics.")


def h2plots(h2,summary):
    fig,axes=plt.subplots(1,3,figsize=(9.0,2.8),layout="constrained")
    for si,s in enumerate(SOURCES):
        a=axes[si];null=h2[si].mean(axis=(0,1))*100;row=next(r for r in summary["H2"] if r["source"]==s)
        a.hist(null,bins=32,color=COLORS[si],alpha=.72,edgecolor="white",lw=.25)
        a.axvline(100*row["accuracy"],color="#222222",lw=1.6,label="True pairing")
        a.axvline(100*row["chance"],color="#777777",lw=1,ls="--",label="Chance")
        a.set(title=LABELS[si],xlabel="Mean unseen accuracy (%)",ylabel="Permutation count",xlim=(8,65))
        a.text(.04,.93,f"True: {100*row['accuracy']:.2f}%\nHolm p = {row['p_pairing_holm']:.4f}",transform=a.transAxes,va="top",fontsize=7.5,
                   bbox=dict(facecolor="white",alpha=.88,edgecolor="none",pad=2))
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="outside lower center",ncol=2,frameon=False,fontsize=8)
    save(fig,"05_h2_nulls","H2 complete-pipeline null means across 50 random folds, compared with true pairing and chance.")


def transfer(summary):
    fig,axes=plt.subplots(1,3,figsize=(9.0,3.0),layout="constrained")
    for si,s in enumerate(SOURCES):
        a=axes[si];rows=[d for d in summary["transfer"] if d["source"]==s and d["group"]!="published"]
        vals=np.array([[d[m]*100 for m in METHODS] for d in rows])
        for v in vals:a.plot(range(3),v,color="#BEC5C9",lw=.7,alpha=.65,zorder=1)
        for j in range(3):
            a.scatter(np.full(10,j),vals[:,j],c=COLORS[si],s=19,alpha=.65,zorder=2)
            a.scatter(j,vals[:,j].mean(),marker="D",c="#222222",s=30,zorder=3)
            a.text(j,vals[:,j].mean()+2,f"{vals[:,j].mean():.1f}",ha="center",fontsize=7,fontweight="bold")
        a.axhline(100*17/60,ls="--",lw=.9,c="#777777");a.set(title=LABELS[si],ylim=(25,70),ylabel="Mean unseen accuracy (%)")
        a.set_xticks(range(3),["CCA","Minimal","Ridge"]);a.grid(axis="y",alpha=.15)
    save(fig,"06_transfer_comparison","Paired scores of each random regrouping across methods; diamonds denote means, not confidence limits.")
    fig,axes=plt.subplots(1,3,figsize=(9.0,3.1),layout="constrained")
    for si,s in enumerate(SOURCES):
        a=axes[si];r=next(d for d in summary["H3"] if d["source"]==s);v=np.array(r["group_differences"])*100
        for i,x in enumerate(v):a.plot([0,x],[i,i],c=COLORS[si],lw=1.4)
        a.scatter(v,np.arange(10),color=[COLORS[si] if x>0 else "#7B8187" for x in v],s=24)
        a.axvline(0,c="#333333",lw=.8);a.axvline(v.mean(),c=COLORS[si],ls="--",lw=1)
        a.set_yticks(range(10),[f"G{i+1:02d}" for i in range(10)]);a.invert_yaxis()
        a.set(xlabel="CCA − minimal (percentage points)",xlim=(-10,15),title=f"{LABELS[si]}\nMean {v.mean():+.2f}; Holm p={r['p_holm']:.3f}")
        a.grid(axis="x",alpha=.15)
    save(fig,"07_h3_paired_differences","Every paired H3 difference, including negative cases; dashed lines show average differences.")
    fig,axes=plt.subplots(1,3,figsize=(9.0,3.0),layout="constrained")
    for mi,m in enumerate(METHODS):
        a=axes[mi]
        for si,s in enumerate(SOURCES):
            v=[100*d[m] for d in summary["transfer"] if d["source"]==s and d["group"]!="published"]
            pub=next(d[m]*100 for d in summary["transfer"] if d["source"]==s and d["group"]=="published")
            a.scatter(np.full(10,si),v,c=COLORS[si],s=18,alpha=.65)
            a.scatter(si,pub,marker="*",s=130,color="#1B1D20",edgecolors="white",linewidths=.5,zorder=3)
        a.set_xticks(range(3),LABELS,rotation=20);a.set(ylabel="Unseen accuracy (%)",ylim=(25,70),title=["Tuned CCA","Minimal CCA","Ridge"][mi]);a.grid(axis="y",alpha=.15)
    save(fig,"08_split_sensitivity","Published grouping (stars) versus all ten random grouping means (circles); no independent-replicate error bars.")


def lopo(audit):
    fig,(a,b)=plt.subplots(2,1,figsize=(8.5,4.3),sharex=True,gridspec_kw={"height_ratios":[2.8,1]},layout="constrained")
    for si,s in enumerate(SOURCES):
        rows=audit["sources"][s]["lopo"]["participants"]
        a.plot(range(9),[r["accuracy"]*100 for r in rows],color=COLORS[si],marker="o",ms=4,lw=1.1,label=LABELS[si])
    rows=audit["sources"][SOURCES[0]]["lopo"]["participants"]
    b.bar(range(9),[r["activities"] for r in rows],color="#9EA9B1")
    for j,r in enumerate(rows):b.text(j,r["activities"]+.3,str(r["activities"]),ha="center",fontsize=7)
    a.set(ylabel="LOPO participant score (%)",ylim=(25,95),title="(a) Held-out participant scores (planned aggregation)");a.legend(ncol=3,loc="upper left");a.grid(axis="y",alpha=.18)
    b.set(ylabel="Activities",ylim=(0,22),xlabel="Held-out participant",title="(b) Number of activities actually recorded");b.set_xticks(range(9),[str(r["person"]) for r in rows])
    save(fig,"09_lopo_coverage","Participant-held-out CCA scores together with actual activity coverage; LDA is not plotted as a matched zero-shot method.")
    vals=np.array([[audit["sources"][s][where][name]["recall"]*100 for where in ["published_per_class","lopo_per_class"] for s in SOURCES] for name in audit["class_names"]])
    fig,a=plt.subplots(figsize=(7.6,5.3),layout="constrained");im=a.imshow(vals,vmin=0,vmax=100,cmap="Blues",aspect="auto")
    a.set_yticks(range(18),SHORT);a.set_xticks(range(6),["PE text","MPNet","PE video"]*2);a.axvline(2.5,c="#222222",lw=1.5)
    for i in range(18):
        for j in range(6):a.text(j,i,f"{vals[i,j]:.0f}",ha="center",va="center",fontsize=7,color="white" if vals[i,j]>60 else "#222222")
    a.set(title="Per-class recall (%): published folds  |  pooled LOPO")
    fig.colorbar(im,ax=a,shrink=.65,label="Recall (%)")
    save(fig,"10_activity_recalls","Per-activity results across all sources and protocols; LOPO pooling is exploratory, with unchanged fold candidates.")


def confusion(run):
    d=read(RAW / "confusion_mpnet_text.json");cm=np.asarray(d["counts"]);v=100*cm/np.maximum(cm.sum(1,keepdims=True),1)
    fold_of=np.empty(18,int)
    for i,f in enumerate(run["plan"][0]["folds"]):fold_of[f]=i
    mask=fold_of[:,None]!=fold_of[None,:]
    colors=plt.get_cmap("Blues").copy();colors.set_bad("#E5E5E5")
    fig,a=plt.subplots(figsize=(8.0,6.4),layout="constrained")
    im=a.imshow(np.ma.masked_where(mask,v),vmin=0,vmax=100,cmap=colors)
    a.set_xticks(range(18),SHORT,rotation=90);a.set_yticks(range(18),SHORT)
    a.set(xlabel="Predicted activity",ylabel="True activity",title="MPNet CCA: published-fold confusion\nGray cells were not candidate pairs")
    fig.colorbar(im,ax=a,shrink=.7,label="Row-normalized recall (%)")
    save(fig,"11_mpnet_confusion","Confusion matrix with unavailable cross-fold candidates explicitly masked, rather than shown as zero errors.")


def selection(audit):
    fig,axes=plt.subplots(1,3,figsize=(9.0,2.9),layout="constrained")
    for si,s in enumerate(SOURCES):
        grid=np.zeros((3,3),int);rho=0;strong=0
        for text,n in audit["sources"][s]["selected_parameters"].items():
            p=json.loads(text);grid[[32,128,None].index(p["x_components"]),[3,5,None].index(p["y_components"])]+=n
            rho+=n*int(p["rho_weighted"]);strong+=n*int(p["alpha_x"]==1)
        a=axes[si];a.imshow(grid,cmap="Blues",vmin=0,vmax=25)
        for i in range(3):
            for j in range(3):a.text(j,i,str(grid[i,j]),ha="center",va="center",color="white" if grid[i,j]>15 else "#222222")
        a.set_xticks(range(3),["3","5","Full"]);a.set_yticks(range(3),["32","128","Full"])
        a.set(xlabel="Description PCA dimension",ylabel="Sensor PCA dimension",title=f"{LABELS[si]}\nrho weighting: {rho}/55\nalpha=1: {strong}/55")
    save(fig,"12_model_selection","Seen-only selected PCA dimensions over 55 observed fits; counts and weighting/penalty frequencies are descriptive.")


def appendix(run,audit,X,y,vectors,feature_names):
    fig,axes=plt.subplots(1,2,figsize=(8.6,2.8),layout="constrained")
    for si,s in enumerate(SOURCES):
        d=read(RAW / "h1" / s / "observed.json")
        axes[0].plot(range(1,18),d["rho_description"],color=COLORS[si],marker=["o","s","^"][si],ms=3,markevery=(si,3),lw=.8,label=LABELS[si])
    d=read(RAW / "h1/pe_text/observed.json");axes[0].plot(range(1,18),d["rho_onehot"],c="#222222",ls="--",lw=.8,label="One-hot labels")
    axes[0].set(xlabel="Canonical dimension",ylabel="Unregularized canonical correlation",title="(a) Full-rank spectra coincide");axes[0].legend(fontsize=6.5)
    err=[audit["sources"][s]["invariance_max_abs_error"] for s in SOURCES]
    axes[1].bar(range(3),err,color=COLORS);axes[1].set_xticks(range(3),LABELS,rotation=15)
    axes[1].ticklabel_format(axis="y",style="sci",scilimits=(0,0));axes[1].set(ylabel="Maximum absolute discrepancy",title="(b) Numerical invariance error")
    save(fig,"A2_cca_invariance","Full-rank CCA/indicator invariance at machine precision; not evidence of semantic transfer.")
    assignments=np.zeros((11,18),int)
    for gi,g in enumerate(run["plan"]):
        for fi,classes in enumerate(g["folds"]):assignments[gi,classes]=fi+1
    cmap=ListedColormap(["#547FA4","#80A79D","#C69F67","#A487AD","#C88076"])
    fig,a=plt.subplots(figsize=(8.5,3.8),layout="constrained")
    im=a.imshow(assignments,cmap=cmap,norm=BoundaryNorm(np.arange(.5,6),5),aspect="auto")
    a.set_xticks(range(18),SHORT,rotation=65,ha="right");a.set_yticks(range(11),["Published"]+[f"G{i:02d}" for i in range(1,11)]);a.axhline(.5,c="white",lw=2)
    cb=fig.colorbar(im,ax=a,shrink=.75,ticks=range(1,6));cb.set_label("Unseen fold ID")
    a.set(title="Fixed assignments of the same 18 activities across regroupings")
    save(fig,"A3_fold_assignments","All fixed folds, visualizing activity reuse and dependence among regroupings.")
    sd=X.std(0);sd[sd<1e-12]=1;centroids=np.stack([((X-X.mean(0))/sd)[y==c].mean(0) for c in range(18)])
    fig,axes=plt.subplots(2,2,figsize=(8.6,7.4),layout="constrained")
    matrices=[unit(centroids)@unit(centroids).T]+[unit(V-V.mean(0))@unit(V-V.mean(0)).T for V in vectors]
    for a,mat,title in zip(axes.flat,matrices,["Standardized sensor centroids",*LABELS]):
        im=a.imshow(mat,vmin=-1,vmax=1,cmap="RdBu_r")
        a.set_xticks(range(18),SHORT,rotation=90,fontsize=5.6);a.set_yticks(range(18),SHORT,fontsize=5.6);a.set_title(title)
    fig.colorbar(im,ax=axes,shrink=.6,label="Cosine similarity after centering")
    save(fig,"A4_class_geometry","All-class centered class geometry, a descriptive visualization rather than an additional hypothesis test.")
    unseen=run["plan"][0]["folds"][0];std=X[~np.isin(y,unseen)].std(0);std[std<1e-12]=1
    stat_labels=["Mean","SD","Minimum","Maximum","Median","IQR","Skewness","Kurtosis","Energy","Crossing rate","Dominant freq.","0–0.5 Hz","0.5–3 Hz","3–10 Hz","10–50 Hz","Axis correlation"]
    family=np.zeros((16,3));location=np.zeros((3,3))
    for si,s in enumerate(SOURCES):
        p=RAW / "observed" / s / "published/fold_0.json";record=read(p)
        with np.load(p.with_suffix(".weights.npz"),allow_pickle=False) as f:
            W=f["weights"]*std[:,None]
            if record["cca"]["params"]["rho_weighted"]: W=W*np.sqrt(f["rho"])[None,:]
        power=np.sum(W**2,axis=1);power/=power.sum()
        for i in range(378):
            family[i%15 if i<360 else 15,si]+=power[i]
            for li,loc in enumerate(["hand","chest","ankle"]):
                if feature_names[i].startswith(loc):location[li,si]+=power[i]
    fig,(a,b)=plt.subplots(1,2,figsize=(8.6,4.6),gridspec_kw={"width_ratios":[1.4,1]},layout="constrained")
    im=a.imshow(family*100,cmap="Blues",aspect="auto");a.set_yticks(range(16),stat_labels);a.set_xticks(range(3),LABELS,rotation=20)
    a.set_title("(a) Relative squared coefficient norm")
    fig.colorbar(im,ax=a,shrink=.65,label="Within-model share (%)")
    for si in range(3): b.bar(np.arange(3)+(si-1)*.22,location[:,si]*100,width=.22,color=COLORS[si],label=LABELS[si])
    b.set_xticks(range(3),["Hand","Chest","Ankle"]);b.set(ylabel="Within-model share (%)",title="(b) Body location",ylim=(0,100));b.legend(fontsize=7)
    save(fig,"A5_standardized_coefficients","Saved published-fold-0 CCA weights converted to training-standardized units and grouped; not causal or unique feature importance.")


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--refresh-cache",action="store_true");a=ap.parse_args()
    SUB.mkdir(parents=True,exist_ok=True);FIG.mkdir(parents=True,exist_ok=True);style()
    audit=read(RAW / "AUDIT.json");summary=read(RAW / "summary.json");run=read(RAW / "run.json")
    if audit["audit_status"]!="passed" or not summary["full_study_complete"]:raise RuntimeError("Require completed audited results")
    for rel,expected in {**run["inputs"],**run["code"]}.items():
        if sha(ROOT / rel)!=expected:raise RuntimeError("Changed numerical input/code: "+rel)
    with np.load(ROOT / "data/features/pamap2_features.npz",allow_pickle=False) as f:X,y,person,feature_names=f["X"],f["y"],f["person"],f["feature_names"].tolist()
    names=audit["class_names"];vectors=[]
    for s in SOURCES:
        with np.load(ROOT / f"data/vectors/{s}.npz",allow_pickle=False) as f:vectors.append(unit(np.stack([f["emb"][f["labels"].tolist().index(n)] for n in names])))
    h1,h2=null_arrays(run,a.refresh_cache)
    with threadpool_limits(1):
        pipeline();counts=coverage(y,person);geometry_data=geometry(X,vectors)
        h1plots(h1,summary);h2plots(h2,summary);transfer(summary);lopo(audit);confusion(run);selection(audit)
        appendix(run,audit,X,y,vectors,feature_names)
    diagnostics={"run_id":run["run_id"],"geometry":geometry_data,"class_person_counts":counts.tolist(),"h2_null_means":{s:float(h2[i].mean()) for i,s in enumerate(SOURCES)},"scope":"Additional plots describe the unchanged audited run; no new confirmatory tests or model training."}
    (SUB / "visual_analysis.json").write_text(json.dumps(diagnostics,indent=2)+"\n",encoding="utf-8")
    manifest={"run_id":run["run_id"],"audit_sha256":sha(RAW / "AUDIT.json"),"generator_sha256":sha(Path(__file__)),"figures":[{**d,"pdf_sha256":sha(FIG / (d["file"]+".pdf")),"png_sha256":sha(FIG / (d["file"]+".png"))} for d in FIGURES]}
    (SUB / "figures_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    gallery=["# Submission figure gallery","","All plots use the unchanged audited run. PDF files are vector-first publication assets; PNGs are previews. Extra geometry/weight plots are descriptive.",""]
    for d in FIGURES:gallery += ["## "+d["file"],"",d["description"],"",f"![{d['description']}](figures/{d['file']}.png)",""]
    (SUB / "FIGURE_GALLERY.md").write_text("\n".join(gallery),encoding="utf-8")
    print("Created",len(FIGURES),"figure assets (PDF + PNG)")


if __name__=="__main__": main()
