"""Generate LaTeX tables/numeric macros directly from audited result artifacts."""
from pathlib import Path
import json
import hashlib
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT / "reports/submission"
SOURCES=["pe_text","mpnet_text","pe_video"]
LABELS={"pe_text":"PE text","mpnet_text":"MPNet text","pe_video":"PE video"}


def read(p):return json.loads(Path(p).read_text(encoding="utf-8"))
def write(name,lines):(DEST / "tables" / name).write_text("\n".join(lines)+"\n",encoding="utf-8")


def main():
    (DEST / "tables").mkdir(parents=True,exist_ok=True)
    audit=read(ROOT / "reports/final/AUDIT.json");summary=read(ROOT / "reports/final/summary.json")
    if audit["audit_status"]!="passed" or not summary["full_study_complete"]:raise RuntimeError("Require audited complete data")
    rows=[r"\begin{tabular}{lrrrrr}",r"\toprule",r"Source & Tuned CCA & Minimal CCA & Ridge & Shuffled CCA & $p_{\rm H2,Holm}$ \\",r"\midrule"]
    for source in SOURCES:
        d=audit["sources"][source];r=next(x for x in summary["H2"] if x["source"]==source)
        nums=[f"${100*d['random_summary'][m]['mean']:.2f} \\pm {100*d['random_summary'][m]['sd']:.2f}$" for m in ["cca","minimal","ridge"]]
        rows.append(" & ".join([LABELS[source],*nums,f"{100*d['null_summary']['mean']:.2f}",f"{r['p_pairing_holm']:.6f}"])+r" \\")
    write("primary.tex",rows+[r"\bottomrule",r"\end{tabular}"])
    rows=[r"\begin{tabular}{lrrrrr}",r"\toprule",r"Source & $r$ & $T_{\rm true}$ & Null mean & Raw $p$ & Holm $p$ \\",r"\midrule"]
    for r in summary["H1"]:
        d=next(x for x in audit["sources"][r["source"]]["h1"] if x["rank"]==r["rank"])
        rows.append(f"{LABELS[r['source']]} & {r['rank']} & {r['statistic']:.4f} & {d['null_mean']:.4f} & {r['p']:.6f} & {r['p_holm']:.6f}"+r" \\")
    write("h1.tex",rows+[r"\bottomrule",r"\end{tabular}"])
    rows=[r"\begin{tabular}{lrrrr}",r"\toprule",r"Source & Mean gain (pp) & Positive groups & Raw $p$ & Holm $p$ \\",r"\midrule"]
    for r in summary["H3"]:
        rows.append(f"{LABELS[r['source']]} & {100*r['mean_difference']:+.2f} & {audit['sources'][r['source']]['h3_positive_groupings']}/10 & {r['p']:.6f} & {r['p_holm']:.6f}"+r" \\")
    write("h3.tex",rows+[r"\bottomrule",r"\end{tabular}"])
    rows=[r"\begin{tabular}{lrrr}",r"\toprule",r"Source & Tuned CCA & Minimal CCA & Ridge \\",r"\midrule"]
    for s in SOURCES:
        d=audit["sources"][s]["groups"]["published"]
        rows.append(" & ".join([LABELS[s],*[f"{100*d[m]:.2f}" for m in ["cca","minimal","ridge"]]])+r" \\")
    write("published.tex",rows+[r"\bottomrule",r"\end{tabular}"])
    rows=[r"\begin{tabular}{lrr}",r"\toprule",r"Source & Participant mean $\pm$ SD & Pooled class-macro recall \\",r"\midrule"]
    for s in SOURCES:
        d=audit["sources"][s]["lopo"]
        rows.append(f"{LABELS[s]} & ${100*d['participant_mean']:.2f} \\pm {100*d['participant_sd']:.2f}$ & {100*d['pooled_class_macro']:.2f}"+r" \\")
    write("lopo.tex",rows+[r"\bottomrule",r"\end{tabular}"])
    with np.load(ROOT / "data/features/pamap2_features.npz",allow_pickle=False) as f:y,person,names=f["y"],f["person"],f["class_names"].tolist()
    plan=read(ROOT / "configs/folds.json");fold_of={c:i+1 for i,g in enumerate(plan[0]["folds"]) for c in g}
    rows=[r"\begin{tabular}{rlrrr}",r"\toprule",r"Class ID & Activity & Windows & Participants & Published fold \\",r"\midrule"]
    for i,name in enumerate(names):rows.append(f"{i} & {name} & {int(np.sum(y==i))} & {len(np.unique(person[y==i]))} & {fold_of[i]}"+r" \\")
    write("class_support.tex",rows+[r"\bottomrule",r"\end{tabular}"])
    rows=[r"\begin{tabular}{lr}",r"\toprule",r"Evidence & Audited count \\",r"\midrule"]
    labels={"observed_folds":"Observed outer-fold records","observed_method_predictions":"Observed model/prediction records","h1_observed":"H1 observed records","h1_permutations":"H1 permutation records","h2_null_records":"H2 null records","lopo_records":"LOPO records (including six empty-fold skips)","supervised_people":"Supervised participant evaluations"}
    for k,label in labels.items():rows.append(f"{label} & {audit['counts'][k]:,}"+r" \\")
    rows.append(f"Selected deterministic replay checks & {audit['replay']['total']}"+r" \\")
    write("audit.tex",rows+[r"\bottomrule",r"\end{tabular}"])
    macros={"MPNetAccuracy":f"{100*audit['sources']['mpnet_text']['random_summary']['cca']['mean']:.2f}",
        "MPNetSD":f"{100*audit['sources']['mpnet_text']['random_summary']['cca']['sd']:.2f}",
        "MPNetGain":f"{100*next(r for r in summary['H3'] if r['source']=='mpnet_text')['mean_difference']:.2f}",
        "MPNetHThreeP":f"{next(r for r in summary['H3'] if r['source']=='mpnet_text')['p_holm']:.6f}",
        "TransferP":f"{summary['H2'][0]['p_pairing_holm']:.6f}",
        "LDAMean":f"{100*audit['lda']['participant_mean']:.2f}","LDAPooled":f"{100*audit['lda']['pooled_class_macro']:.2f}"}
    (DEST / "results_macros.tex").write_text("% Generated from audited results; values are percentages unless specified.\n"+"\n".join("\\newcommand{\\"+k+"}{"+v+"}" for k,v in macros.items())+"\n",encoding="utf-8")
    manifest={"run_id":audit["run_id"],"audit_sha256":hashlib.sha256((ROOT / "reports/final/AUDIT.json").read_bytes()).hexdigest(),"generated_tables":sorted(p.name for p in (DEST / "tables").glob("*.tex")),"macros":macros}
    (DEST / "tables_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print("Generated seven data-bound tables and numeric macros")


if __name__=="__main__":main()
