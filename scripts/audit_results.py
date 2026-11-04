"""Independently audit completed saved results, without changing the study code.

Recalculate metrics/statistics from raw records, verify every permutation ID,
and optionally replay a fixed set of fits with the recorded implementation.
Null files do not contain predictions; their full accuracies cannot be verified
from saved predictions alone. Selected null fits are replayed instead.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import sys

import numpy as np
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def same(a, b, label, tol=1e-10):
    if not np.allclose(a, b, rtol=tol, atol=tol):
        raise AssertionError(f"Mismatch: {label}")


def accuracy(y, pred):
    return float(np.mean([np.mean(pred[y == c] == c) for c in np.unique(y)]))


def holm_independent(values):
    ordered = sorted(enumerate(values), key=lambda x: x[1])
    corrected = [None]*len(values)
    previous = 0.
    for rank, (original, p) in enumerate(ordered):
        previous = max(previous, min(1., (len(values)-rank)*p))
        corrected[original] = previous
    return corrected


def perm_p(observed, null):
    return (1+int(np.count_nonzero(np.asarray(null) >= observed-1e-12)))/(len(null)+1)


def signed_p(d, alternative="two-sided"):
    d = np.asarray(d)
    return 1. if np.all(np.abs(d) < 1e-12) else float(wilcoxon(d, alternative=alternative, method="auto").pvalue)


def verify_predictions(record, expected_mask, candidates, y, label):
    ix = np.asarray(record["test_indices"], dtype=int)
    pred = np.asarray(record["predictions"], dtype=int)
    np.testing.assert_array_equal(ix, np.flatnonzero(expected_mask), err_msg=label+" indices")
    if pred.shape != ix.shape or not np.isin(pred, candidates).all():
        raise AssertionError(label+" invalid predictions")
    target = y[ix]
    same(accuracy(target, pred), record["accuracy"], label+" accuracy")
    cm = np.array([[np.sum((target == a) & (pred == b)) for b in candidates] for a in candidates])
    np.testing.assert_array_equal(cm, record["confusion"], err_msg=label+" confusion")
    if "n_test" in record:
        if record["n_test"] != len(ix): raise AssertionError(label+" n_test")
        np.testing.assert_array_equal(cm.sum(1), record["class_support"], err_msg=label+" class support")
    return ix, pred, cm


def json_key(x):
    return json.dumps(x, sort_keys=True)


def audit(output, replay=False, workers=16):
    run = read(output / "run.json")
    cfg = run["config"]
    sources = cfg["sources"]
    if run["sources"] != sources or run["mode"] != "study":
        raise AssertionError("Wrong source coverage or run mode")
    key = {k:v for k,v in run.items() if k not in ["run_id", "plan"]}
    calculated = hashlib.sha256(json.dumps(key, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if calculated != run["run_id"]: raise AssertionError("Run identity digest mismatch")
    for rel, expected in {**run["inputs"], **run["code"]}.items():
        if sha(ROOT / rel) != expected: raise AssertionError("Changed input/code: "+rel)
    same_config = read(ROOT / "configs/study.json") == cfg
    if not same_config: raise AssertionError("Current config differs from the completed run")
    if read(ROOT / "configs/folds.json") != run["plan"]: raise AssertionError("Fold plan mismatch")
    versions = {p:importlib.metadata.version(p) for p in run["versions"]}
    if versions != run["versions"] or platform.python_version() != run["python"]:
        raise AssertionError("Current environment differs from recorded environment")
    summary = read(output / "summary.json")
    if not summary["full_study_complete"]: raise AssertionError("Study summary is incomplete")
    data = np.load(ROOT / "data/features/pamap2_features.npz", allow_pickle=False)
    X, y, person, names = data["X"], data["y"], data["person"], data["class_names"].tolist()
    if X.shape != (5146,378) or not np.isfinite(X).all(): raise AssertionError("Unexpected feature table")
    plan = run["plan"]
    random_groups = [g for g in plan if g["name"] != "published"]
    nperm = cfg["permutations"]
    rng = np.random.default_rng(cfg["permutation_seed"])
    permutations = np.array([rng.permutation(18) for _ in range(nperm)])
    g = cfg["grid"]
    from itertools import product
    allowed = {json_key(dict(x_components=k, y_components=r, alpha_x=a, alpha_y=b, rho_weighted=w))
               for k,r,(a,b),w in product(g["x_components"],g["y_components"],g["alpha_pairs"],g["rho_weighted"])}
    counts = Counter()
    computed_h1, computed_h2, computed_h3 = [], [], []
    results = {"run_id":run["run_id"],"date":"2026-11-05","sources":{},"class_names":names}
    null_seconds = 0.
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for source in sources:
            print("Audit source",source,flush=True)
            source_data = {"groups":{}, "selected_parameters":{}, "published_per_class":{}, "lopo_per_class":{}}
            h1root = output / "h1" / source
            observed_h1 = read(h1root / "observed.json")
            counts["h1_observed"] += 1
            if observed_h1["invariance_max_abs_error"] > 1e-6: raise AssertionError("Invariance failed")
            source_data["invariance_max_abs_error"] = observed_h1["invariance_max_abs_error"]
            same(observed_h1["rho_description"],observed_h1["rho_onehot"],source+" onehot invariance",tol=1e-6)
            h1paths = [h1root / "permutations" / f"{i:04d}.json" for i in range(nperm)]
            if len(list((h1root / "permutations").glob("*.json"))) != nperm: raise AssertionError("Wrong H1 ID count")
            h1null = {str(r):[] for r in cfg["h1_ranks"]}
            for i,d in enumerate(pool.map(read,h1paths)):
                if d["index"] != i or d["permutation"] != permutations[i].tolist(): raise AssertionError("H1 assignment mismatch")
                for r in cfg["h1_ranks"]:
                    v=d["statistics"][str(r)]
                    if not math.isfinite(v) or not 0 <= v <= r+1e-8: raise AssertionError("Invalid H1 statistic")
                    h1null[str(r)].append(v)
                counts["h1_permutations"] += 1
            for r in cfg["h1_ranks"]:
                obs=observed_h1["ranks"][str(r)]
                same(np.sum(np.asarray(obs["rho"])**2),obs["statistic"],"H1 squared sum")
                values=np.array(h1null[str(r)])
                computed_h1.append(dict(source=source,rank=r,statistic=obs["statistic"],p=perm_p(obs["statistic"],values)))
                source_data.setdefault("h1",[]).append(dict(rank=r,statistic=obs["statistic"],null_mean=float(values.mean()),null_sd=float(values.std(ddof=1)),null_95th=float(np.quantile(values,.95))))
            published_cm = np.zeros((18,18),dtype=int)
            selected = Counter()
            group_scores = {}
            for group in plan:
                fold_records=[]
                for fold,unseen in enumerate(group["folds"]):
                    path=output / "observed" / source / group["name"] / f"fold_{fold}.json"
                    d=read(path)
                    if d["source"] != source or d["group"] != group["name"] or d["fold"] != fold or d["held_out_person"] is not None:
                        raise AssertionError("Observed metadata mismatch")
                    seen=sorted(set(range(18))-set(unseen))
                    if d["training_classes"] != seen or d["unavailable_training_classes"]: raise AssertionError("Observed training classes")
                    mask=np.isin(y,unseen)
                    for method in ["cca","minimal","ridge"]:
                        record=d[method]
                        if record["unseen"] != unseen: raise AssertionError("Wrong outer candidates")
                        _,_,cm=verify_predictions(record,mask,unseen,y,str(path)+method)
                        if method == "cca":
                            if json_key(record["params"]) not in allowed: raise AssertionError("CCA params outside fixed grid")
                            selected[json_key(record["params"])] += 1
                            if group["name"] == "published": published_cm[np.ix_(unseen,unseen)] += cm
                        elif method == "minimal" and record["params"] != cfg["minimal"]: raise AssertionError("Minimal params changed")
                        elif method == "ridge" and record["params"]["alpha_x"] not in cfg["ridge_alphas"]: raise AssertionError("Ridge params changed")
                        if record["inner_score"] is not None and not 0 <= record["inner_score"] <= 1: raise AssertionError("Invalid validation score")
                        counts["observed_method_predictions"] += 1
                    with np.load(path.with_suffix(".weights.npz"),allow_pickle=False) as weights:
                        if weights["weights"].shape[0] != 378 or not np.isfinite(weights["weights"]).all(): raise AssertionError("Invalid canonical weights")
                    same(d["chance"],1/len(unseen),"Fold chance")
                    fold_records.append(d)
                    counts["observed_folds"] += 1
                group_scores[group["name"]] = {m:float(np.mean([d[m]["accuracy"] for d in fold_records])) for m in ["cca","minimal","ridge"]}
                row=next(r for r in summary["transfer"] if r["source"]==source and r["group"]==group["name"])
                for m in ["cca","minimal","ridge"]: same(row[m],group_scores[group["name"]][m],"Summary group "+m)
                same(row["chance"],np.mean([1/len(f) for f in group["folds"]]),"Summary chance")
            null = np.empty((len(random_groups),5,nperm))
            for gi, group in enumerate(random_groups):
                for fold in range(5):
                    folder=output / "null" / source / group["name"] / f"fold_{fold}"
                    if len(list(folder.glob("*.json"))) != nperm: raise AssertionError("Wrong null ID count: "+str(folder))
                    paths=[folder / f"{i:04d}.json" for i in range(nperm)]
                    for i,d in enumerate(pool.map(read,paths)):
                        if d["index"] != i or d["permutation"] != permutations[i].tolist(): raise AssertionError("Null assignment mismatch")
                        if not math.isfinite(d["accuracy"]) or not 0 <= d["accuracy"] <= 1: raise AssertionError("Invalid null accuracy")
                        if not math.isfinite(d["inner_score"]) or not 0 <= d["inner_score"] <= 1: raise AssertionError("Invalid null validation")
                        if json_key(d["params"]) not in allowed: raise AssertionError("Null params outside fixed grid")
                        null[gi,fold,i]=d["accuracy"]
                        null_seconds += d["seconds"]
                        counts["h2_null_records"] += 1
                print(f"  checked {source} {group['name']}: {5*nperm} null records",flush=True)
            true=np.array([group_scores[g["name"]]["cca"] for g in random_groups])
            minimal=np.array([group_scores[g["name"]]["minimal"] for g in random_groups])
            chance=np.mean([1/len(f) for f in random_groups[0]["folds"]])
            null_groups=null.mean(axis=1)
            null_average=null_groups.mean(axis=0)
            h2=dict(source=source,accuracy=float(true.mean()),chance=float(chance),p_pairing=perm_p(true.mean(),null_average),p_chance=signed_p(true-chance,"greater"))
            h3=dict(source=source,mean_difference=float(np.mean(true-minimal)),p=signed_p(true-minimal))
            computed_h2.append(h2); computed_h3.append(h3)
            saved=next(r for r in summary["H2"] if r["source"]==source)
            same(saved["group_accuracies"],true,"H2 group scores")
            same(saved["p_pairing_by_group"],[perm_p(true[i],null_groups[i]) for i in range(len(true))],"H2 group p-values")
            if saved["n_permutations"] != nperm: raise AssertionError("H2 permutation count")
            saved3=next(r for r in summary["H3"] if r["source"]==source)
            same(saved3["group_differences"],true-minimal,"H3 paired differences")
            source_data["groups"]=group_scores
            source_data["random_summary"]={m:dict(mean=float(np.mean([group_scores[g["name"]][m] for g in random_groups])),sd=float(np.std([group_scores[g["name"]][m] for g in random_groups],ddof=1)),minimum=float(np.min([group_scores[g["name"]][m] for g in random_groups])),maximum=float(np.max([group_scores[g["name"]][m] for g in random_groups]))) for m in ["cca","minimal","ridge"]}
            source_data["null_summary"]=dict(mean=float(null_average.mean()),sd=float(null_average.std(ddof=1)),q95=float(np.quantile(null_average,.95)),exceedances=int(np.sum(null_average>=true.mean()-1e-12)),true_minus_null=float(true.mean()-null_average.mean()))
            source_data["selected_parameters"]={k:v for k,v in selected.most_common()}
            source_data["h3_positive_groupings"]=int(np.sum(true>minimal))
            source_data["published_per_class"]={names[c]:dict(support=int(published_cm[c].sum()),recall=float(published_cm[c,c]/published_cm[c].sum())) for c in range(18)}
            same(published_cm,read(output / f"confusion_{source}.json")["counts"],"Pooled published confusion")
            lopo_cm=np.zeros((18,18),dtype=int)
            participant_rows=[]
            pooled_ix=[]
            for held in sorted(np.unique(person)):
                scores=[]; fold_chance=[]
                for fold,unseen in enumerate(plan[0]["folds"]):
                    path=output / "lopo" / f"person_{held}" / source / "published" / f"fold_{fold}.json"
                    d=read(path); counts["lopo_records"] += 1
                    mask=(person==held)&np.isin(y,unseen)
                    if not mask.any():
                        if "skipped" not in d: raise AssertionError("Missing LOPO skip")
                        counts["lopo_skips"] += 1
                        continue
                    if "skipped" in d: raise AssertionError("Incorrect LOPO skip")
                    if d["held_out_person"] != held: raise AssertionError("Wrong held-out participant")
                    seen=sorted(set(range(18))-set(unseen))
                    actual=[c for c in seen if np.any((person!=held)&(y==c))]
                    if d["training_classes"] != actual or d["unavailable_training_classes"] != sorted(set(seen)-set(actual)):
                        raise AssertionError("LOPO class availability mismatch")
                    if d["supported_classes"] != [c for c in unseen if np.any(mask&(y==c))]: raise AssertionError("LOPO support metadata mismatch")
                    ix,pred,cm=verify_predictions(d["cca"],mask,unseen,y,str(path))
                    if json_key(d["cca"]["params"]) not in allowed: raise AssertionError("LOPO params outside fixed grid")
                    lopo_cm[np.ix_(unseen,unseen)] += cm
                    pooled_ix.extend(ix.tolist())
                    scores.append(d["cca"]["accuracy"]); fold_chance.append(1/len(unseen))
                saved=next(r for r in summary["LOPO"] if r["source"]==source and r["person"]==f"person_{held}")
                same(saved["accuracy"],np.mean(scores),"LOPO participant mean")
                if saved["folds_with_windows"] != len(scores): raise AssertionError("LOPO fold count mismatch")
                participant_rows.append(dict(person=int(held),accuracy=float(np.mean(scores)),chance=float(np.mean(fold_chance)),folds=len(scores),activities=int(len(np.unique(y[person==held]))),windows=int(np.sum(person==held))))
            np.testing.assert_array_equal(sorted(pooled_ix),np.arange(len(y)))
            source_data["lopo"]={"participant_mean":float(np.mean([p["accuracy"] for p in participant_rows])),"participant_sd":float(np.std([p["accuracy"] for p in participant_rows],ddof=1)),"participants":participant_rows,"pooled_class_macro":float(np.mean(np.diag(lopo_cm)/lopo_cm.sum(axis=1))),"pooled_scope":"Exploratory reaggregation of the same saved LOPO predictions; each real window counted once, classes equally weighted"}
            source_data["lopo_per_class"]={names[c]:dict(support=int(lopo_cm[c].sum()),recall=float(lopo_cm[c,c]/lopo_cm[c].sum())) for c in range(18)}
            results["sources"][source]=source_data
    for rows,section,key in [(computed_h1,"H1","p"),(computed_h2,"H2","p_pairing"),(computed_h2,"H2","p_chance"),(computed_h3,"H3","p")]:
        adjusted=holm_independent([r[key] for r in rows])
        for row,padj in zip(rows,adjusted):
            saved=next(r for r in summary[section] if r["source"]==row["source"] and (section!="H1" or r["rank"]==row["rank"]))
            for k,v in row.items():
                if k not in ["source","rank"]: same(saved[k],v,section+" "+k)
            same(saved[key+"_holm"],padj,section+" Holm")
            row[key+"_holm"]=padj
    lda=read(output / "supervised_lda.json")
    if sorted(r["person"] for r in lda["people"]) != sorted(np.unique(person)): raise AssertionError("LDA people coverage")
    lda_cm=np.zeros((18,18),dtype=int)
    for row in lda["people"]:
        mask=person==row["person"]
        _,_,cm=verify_predictions(row,mask,list(range(18)),y,"LDA "+str(row["person"]))
        if row["training_classes"] != np.unique(y[~mask]).tolist(): raise AssertionError("LDA training coverage")
        lda_cm += cm; counts["supervised_people"] += 1
    same(lda["participant_mean"],np.mean([r["accuracy"] for r in lda["people"]]),"LDA participant average")
    results["lda"]={"participant_mean":lda["participant_mean"],"pooled_class_macro":float(np.mean(np.diag(lda_cm)/lda_cm.sum(1))),"people":[dict(person=r["person"],accuracy=r["accuracy"],training_classes=r["training_classes"]) for r in lda["people"]]}
    results["H1"]=computed_h1; results["H2"]=computed_h2; results["H3"]=computed_h3
    results["null_recorded_fit_hours"]=null_seconds/3600
    results["counts"]=dict(counts)
    expected={"h1_observed":3,"h1_permutations":3000,"observed_folds":165,"observed_method_predictions":495,"h2_null_records":150000,"lopo_records":135,"supervised_people":9}
    for k,v in expected.items():
        if counts[k] != v: raise AssertionError("Incorrect coverage: "+k)
    results["replay"]=replay_selected(output,run,X,y,person,permutations) if replay else {"performed":False}
    results["audit_status"]="passed"
    results["limits"]=["All observed/LOPO/LDA prediction metrics and all saved H1/H2 statistics/assignments were audited. Null predictions are not stored; only selected null accuracies were replayed.","Selected replays use the original implementation, not an independent implementation of CCA. Analytical covariance/ridge tests provide a separate numerical cross-check.","This checks artifact consistency and selected deterministic reproduction; it does not create independent participants/activities or prove the study's assumptions."]
    return results


def replay_selected(output,run,X,y,person,permutations):
    from threadpoolctl import threadpool_limits
    from hdda_har.experiment import load_data,make_bases
    from hdda_har.linear import LinearMap,cca_grid,select_model
    cfg=run["config"]
    _,_,_,vectors=load_data(ROOT / "data/features/pamap2_features.npz",ROOT / "data/vectors",cfg["sources"])
    rows=[]
    with threadpool_limits(1):
        for group in [run["plan"][0],run["plan"][1]]:
            unseen=group["folds"][0]; seen=sorted(set(range(18))-set(unseen)); mask=np.isin(y,unseen)
            basis,inner=make_bases(X,y,person,seen,cfg)
            for source,V in vectors.items():
                d=read(output / "observed" / source / group["name"] / "fold_0.json")
                params,score,_=select_model(inner,V,cca_grid(cfg))
                if params != d["cca"]["params"]: raise AssertionError("Replayed tuning differs")
                same(score,d["cca"]["inner_score"],"Replay inner score")
                for method in ["cca","minimal","ridge"]:
                    model=LinearMap(basis,V,d[method]["params"],"ridge" if method=="ridge" else "cca")
                    np.testing.assert_array_equal(model.predict(mask,unseen),d[method]["predictions"])
                    rows.append(dict(kind=method,source=source,group=group["name"],fold=0,predictions="exact_match"))
                if group["name"] != "published":
                    for index in [0,cfg["permutations"]-1]:
                        vr=V[permutations[index]]
                        saved=read(output / "null" / source / group["name"] / "fold_0" / f"{index:04d}.json")
                        params,score,_=select_model(inner,vr,cca_grid(cfg))
                        if params != saved["params"]: raise AssertionError("Null replay tuning differs")
                        same(score,saved["inner_score"],"Null replay inner score")
                        pred=LinearMap(basis,vr,params).predict(mask,unseen)
                        same(accuracy(y[mask],pred),saved["accuracy"],"Null replay accuracy")
                        rows.append(dict(kind="null",source=source,group=group["name"],fold=0,index=index,accuracy="match"))
        for held in [101,109]:
            unseen=run["plan"][0]["folds"][0]; seen=sorted(set(range(18))-set(unseen)); mask=(person==held)&np.isin(y,unseen)
            basis,inner=make_bases(X,y,person,seen,cfg,holdout=held)
            for source,V in vectors.items():
                d=read(output / "lopo" / f"person_{held}" / source / "published/fold_0.json")
                params,score,_=select_model(inner,V,cca_grid(cfg))
                if params != d["cca"]["params"]: raise AssertionError("LOPO replay tuning differs")
                same(score,d["cca"]["inner_score"],"LOPO replay inner score")
                np.testing.assert_array_equal(LinearMap(basis,V,params).predict(mask,unseen),d["cca"]["predictions"])
                rows.append(dict(kind="lopo",source=source,person=held,fold=0,predictions="exact_match"))
    return {"performed":True,"checks":rows,"total":len(rows)}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output",type=Path,default=ROOT / "results/full")
    ap.add_argument("--replay",action="store_true")
    ap.add_argument("--workers",type=int,default=16)
    args=ap.parse_args()
    result=audit(args.output,args.replay,args.workers)
    (args.output / "AUDIT.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    lines=["# Completed-run audit","", "Date: 2026-11-05", "", "Status: **PASSED**", "",f"Run ID: `{result['run_id']}`", "", "## Coverage", "", "| Record type | Checked |", "|---|---:|"]
    lines += [f"| {k} | {v:,} |" for k,v in result["counts"].items()]
    lines += ["", "## Checks", "", "- Original code/input hashes, run digest, fixed settings, fold plan and numerical environment match.", "- All saved observed, LOPO and supervised metrics/confusion matrices recomputed from predictions.", "- Every H1/H2 permutation index and complete assignment checked against the fixed seed.", "- Group averages, raw p-values and Holm corrections independently recomputed.", f"- Selected deterministic replay checks: {result['replay'].get('total',0)}.", "", "## Limits", ""]
    lines += ["- "+x for x in result["limits"]]
    (args.output / "AUDIT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(json.dumps({"audit":"passed","counts":result["counts"],"replay_checks":result["replay"].get("total",0)},indent=2))


if __name__=="__main__": main()
