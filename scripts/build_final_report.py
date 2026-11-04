"""Build the final narrative and portable tables from independently audited results."""
from __future__ import annotations

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT / "results/full"
PUBLIC=ROOT / "reports/final"
LABELS={"pe_text":"PE text","mpnet_text":"MPNet text","pe_video":"PE video"}


def read(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def pct(v): return f"{100*v:.2f}%"
def pp(v): return f"{100*v:+.2f}"
def pv(v): return f"{v:.6f}"


def main():
    audit=read(OUT / "AUDIT.json"); summary=read(OUT / "summary.json")
    if audit["audit_status"]!="passed" or not summary["full_study_complete"] or not audit["replay"]["performed"]:
        raise SystemExit("Require complete, independently audited results and deterministic replays")
    sources=summary["sources"]
    rows=[]
    for source in sources:
        d=audit["sources"][source]
        h2=next(r for r in summary["H2"] if r["source"]==source)
        h3=next(r for r in summary["H3"] if r["source"]==source)
        rows.append(dict(source=source,**{m:d["random_summary"][m]["mean"] for m in ["cca","minimal","ridge"]},
                         cca_sd=d["random_summary"]["cca"]["sd"],null_mean=d["null_summary"]["mean"],
                         h2_p_holm=h2["p_pairing_holm"],h3_difference=h3["mean_difference"],h3_p_holm=h3["p_holm"],
                         lopo_participant_mean=d["lopo"]["participant_mean"],lopo_pooled_class_macro=d["lopo"]["pooled_class_macro"]))
    PUBLIC.mkdir(parents=True,exist_ok=True)
    with (PUBLIC / "main_metrics.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    lines=["# Final report: linear sensor-description alignment and zero-shot HAR", "", "Date: **5 November 2026**", "",
           f"Audited run: `{audit['run_id']}`", "", "## Findings in plain words", "",
           "Activity descriptions contain useful information about wearable sensor patterns. A linear map can use that information to recognize activities excluded from its training classes. MPNet text gives the highest observed average CCA accuracy: **55.46%**, against **28.33%** mean fold chance. All three sources beat their complete shuffled-description null after correction.", "",
           "The regularized/PCA CCA family scores higher than minimal CCA on average, but **none of those improvements passes the planned Holm-corrected H3 test at 0.05**. The study therefore supports useful linear transfer, while it does not establish that this regularization/tuning family is necessary or reliably better.", "",
           "These are 3- or 4-candidate unseen-activity decisions within each fold, not 18-way all-activity accuracy. Source rankings and CCA-versus-ridge differences below are descriptive; no new confirmatory source-comparison test was introduced after seeing the results.", "",
           "## 1. Completion and evidence checks", "",
           "All planned stages are complete: all three sources, the five published folds, ten random regroupings, 1,000 pairing permutations, nine held-out participants, and the supervised LDA reference. `full_study_complete` is true and was checked against the underlying records.", "",
           "| Evidence | Audited count |", "|---|---:|",
           f"| Observed outer-fold records | {audit['counts']['observed_folds']} |",
           f"| Observed model-prediction records (CCA/minimal/ridge) | {audit['counts']['observed_method_predictions']} |",
           f"| H1 observed records | {audit['counts']['h1_observed']} |",
           f"| H1 permutation records (each contains ranks 2/3/5) | {audit['counts']['h1_permutations']:,} |",
           f"| H2 null records | {audit['counts']['h2_null_records']:,} |",
           f"| LOPO records | {audit['counts']['lopo_records']} |",
           f"| LOPO empty-test-fold skips | {audit['counts']['lopo_skips']} |",
           f"| Supervised participant evaluations | {audit['counts']['supervised_people']} |",
           f"| Selected deterministic replay checks | {audit['replay']['total']} |", "",
           "The audit verified the original code/input hashes, configuration, fold plan, run digest and numerical environment. It recalculated all observed/LOPO/LDA prediction metrics and confusion matrices, checked every permutation ID and assignment, and independently recalculated group means, p-values and Holm corrections. Selected observed, null and participant-held-out fits were replayed, including inner CCA selection. All checks passed.", "",
           "Audit limits: null files do not store their window predictions, so all 150,000 null accuracies cannot be recomputed from saved predictions alone. Six selected null fits were replayed. Replays use the recorded implementation; the separate analytical CCA/ridge tests provide another numerical check. Consistency checks do not validate every modelling assumption or create new independent data.", "",
           "## 2. Data and evaluation", "",
           "- PAMAP2: 5,146 windows, 378 fixed statistics, 18 activities, nine restored participant identities.",
           "- Inputs: 18 accelerometer/gyroscope axes plus six magnitudes; 5.21-second windows at 100 Hz, 0.10-second overlap.",
           "- Descriptions: separate PE text (1,024 dimensions), frozen MPNet text (768), and PE video (1,024). No neural model was trained in this study.",
           "- Each model is fitted on seen activities only. Three inner pseudo-unseen activity groups select among 36 CCA candidates. Scaling and PCA are fitted inside each appropriate training split.",
           "- Primary score: macro recall within each unseen fold; average the five folds within a regrouping, then average the ten random regroupings. Published folds are reported separately.",
           "- Chance is 1/4 or 1/3 depending on fold size; the equal five-fold average is 28.3333%.",
           "- Standard deviation below describes variation across the ten dependent regroupings. It is not a confidence interval or variation across independent datasets.", "",
           "See [the fixed methods](docs/METHODS.md) and [proposal/code review](docs/PROPOSAL_REVIEW.md) for exact preprocessing, rank, grid and protocol choices.", "",
           "## 3. Primary transfer results: ten random regroupings", "",
           "| Description source | Tuned CCA, mean ± SD | Minimal CCA | Ridge | Shuffled CCA mean | H2 pairing p, Holm |", "|---|---:|---:|---:|---:|---:|"]
    for r in rows:
        lines.append(f"| {LABELS[r['source']]} | {100*r['cca']:.2f} ± {100*r['cca_sd']:.2f}% | {pct(r['minimal'])} | {pct(r['ridge'])} | {pct(r['null_mean'])} | {pv(r['h2_p_holm'])} |")
    lines += ["", "CCA is above chance and above the fully retuned shuffled-pairing null for all sources. All three H2 pairing p-values are 0.002997 after correcting across sources. The planned one-sided chance comparisons also pass correction (0.002930), but the overlapping regroupings make these Wilcoxon results sensitivity evidence rather than ten independent replications.", "",
              "MPNet text is the highest-scoring observed CCA source. Its mean is 4.99 percentage points above PE text and 2.56 above PE video. Its CCA mean is 2.85 points above its ridge mean. These comparisons were not tested as new confirmatory hypotheses.", "",
              "## 4. H1: rank-restricted shared structure", "",
              "Statistic: sum of squared canonical correlations after retaining 2, 3 or 5 description PCs. The nine source/rank tests form one Holm family.", "",
              "| Source | Description rank | True statistic | Null mean | Raw p | Holm p | Passes 0.05? |", "|---|---:|---:|---:|---:|---:|---|"]
    for r in summary["H1"]:
        d=next(x for x in audit["sources"][r["source"]]["h1"] if x["rank"]==r["rank"])
        lines.append(f"| {LABELS[r['source']]} | {r['rank']} | {r['statistic']:.4f} | {d['null_mean']:.4f} | {pv(r['p'])} | {pv(r['p_holm'])} | {'Yes' if r['p_holm']<.05 else 'No'} |")
    lines += ["", "MPNet text passes at all three ranks. PE text passes at ranks 2 and 3, but not 5 after correction. PE video does not pass H1 at these predefined ranks. This does not prove that video descriptions lack every useful linear relation: H1 measures a particular all-class rank-restricted alignment, while H2 measures a tuned classifier's unseen-activity transfer.", "",
              "The full-rank unregularized CCA spectrum also matches one-hot class-indicator CCA. The largest recorded invariance discrepancy across sources is " + f"{max(audit['sources'][s]['invariance_max_abs_error'] for s in sources):.3g}" + ". This confirms why unrestricted CCA correlations alone cannot establish semantic alignment.", "",
              "H1 supports low-rank text alignment. It does not by itself show that the smallest representation is optimal for classification.", "",
              "## 5. H3: does the regularized/PCA family improve accuracy?", "",
              "| Source | Mean CCA minus minimal CCA, percentage points | Groupings with positive difference | Raw paired p | Holm p | Supported improvement? |", "|---|---:|---:|---:|---:|---|"]
    for r in summary["H3"]:
        lines.append(f"| {LABELS[r['source']]} | {pp(r['mean_difference'])} | {audit['sources'][r['source']]['h3_positive_groupings']}/10 | {pv(r['p'])} | {pv(r['p_holm'])} | No |")
    lines += ["", "MPNet has the clearest average gain (+3.65 points), and its unadjusted p-value is 0.027344. The planned corrected value is 0.082031, so it does not meet the 0.05 threshold. Do not report H3 as confirmed or describe this as proof that regularization has no effect.", "",
              "This comparison changes PCA truncation, penalties and possibly rho weighting together. It is not an isolated experiment on one ridge penalty. Ten regroupings reuse the same 18 activities, which limits the strength of the signed-rank interpretation.", "",
              "## 6. Published folds: a separate sensitivity view", "",
              "| Source | Tuned CCA | Minimal CCA | Ridge |", "|---|---:|---:|---:|"]
    for source in sources:
        d=audit["sources"][source]["groups"]["published"]
        lines.append(f"| {LABELS[source]} | {pct(d['cca'])} | {pct(d['minimal'])} | {pct(d['ridge'])} |")
    lines += ["", "The published split can tell a different story. In particular, PE video's minimal CCA scores 58.02%, while its tuned CCA scores 45.37%. Seen-only model selection does not guarantee an improvement on every unseen grouping. This is a reason to retain the fixed regrouping analysis and report the negative cases, not choose whichever split is most favourable.", "",
              "## 7. New-participant robustness and supervised reference", "",
              "| Source | LOPO mean over participant/fold averages | Pooled LOPO class-macro recall (exploratory) |", "|---|---:|---:|"]
    for source in sources:
        d=audit["sources"][source]["lopo"]
        lines.append(f"| {LABELS[source]} | {pct(d['participant_mean'])} | {pct(d['pooled_class_macro'])} |")
    lines += ["", "The first column reproduces the planned participant summary. The second is a clearly labelled exploratory reaggregation of the same saved predictions: each window is counted once and the 18 class recalls are equally weighted. It is not a new model or independently validated experiment.", "",
              "Coverage matters. Watching TV and car driving appear only for participant 101. They are unavailable for training when that person is held out. Participant 109 has only five represented activities in the prepared windows, so its test folds have much narrower observed class coverage than a participant with all 18. Empty folds are skipped and supported classes are explicit. Do not interpret a higher LOPO number than a record score as proof of improved generalization under an identical task.", "",
              f"The all-class supervised shrinkage-LDA reference reaches **{pct(audit['lda']['participant_mean'])}** as the mean participant macro score. Its pooled class-macro score is {pct(audit['lda']['pooled_class_macro'])}. It has labelled training activities and predicts among all 18 labels; it is not a matched upper bound for 3-/4-candidate zero-shot evaluation. Classes absent from all other participants cannot be learned by that reference.", "",
              "## 8. Feature geometry and failure analysis", ""]
    diagnostics=read(OUT / "diagnostics.json")
    lines += [f"The standardized 378-feature covariance has numerical rank **{diagnostics['numerical_rank']}** at the recorded relative tolerance. Its condition number on the retained numerical support is **{diagnostics['condition_on_numerical_support']:.3g}**; the full matrix is treated as singular. This confirms substantial collinearity, but collinearity alone does not establish an accuracy gain from a particular regularizer.", "",
              "The following are the weakest and strongest MPNet CCA activities on the published folds. These recalls use only each activity's original fold candidates, not an 18-way classifier. Full per-class data, including LOPO, are in the audit JSON.", "",
              "| Activity | Published-fold recall | Windows |", "|---|---:|---:|"]
    pc=audit["sources"]["mpnet_text"]["published_per_class"]
    ordered=sorted(pc,key=lambda n:pc[n]["recall"])
    for name in [*ordered[:4],*ordered[-4:]]:
        lines.append(f"| {name} | {pct(pc[name]['recall'])} | {pc[name]['support']} |")
    lines += ["", "Selected CCA settings over all 55 observed folds per source (published plus random):", "",
              "| Source | X PCA choices: 32 / 128 / full | Y PCA choices: 3 / 5 / full | rho weighting enabled |", "|---|---|---|---:|"]
    for source in sources:
        counts={k:Counter() for k in ["x_components","y_components","rho_weighted"]}
        for key,n in audit["sources"][source]["selected_parameters"].items():
            params=json.loads(key)
            for k in counts: counts[k][str(params[k])] += n
        x=" / ".join(str(counts["x_components"][str(v)]) for v in [32,128,None])
        yy=" / ".join(str(counts["y_components"][str(v)]) for v in [3,5,None])
        lines.append(f"| {LABELS[source]} | {x} | {yy} | {counts['rho_weighted']['True']}/55 |")
    lines += ["", "Canonical coefficient norms in the existing weight plots are expressed in original feature units. They are sensitive to units and correlated predictors; do not label the largest coefficient as a uniquely important physical cause.", "",
              "## 9. Conclusions and limits", "",
              "1. **H1: supported for low-rank text alignment**, with the source/rank qualifications above. It is not supported for PE video at these three predefined ranks.",
              "2. **H2: supported within this fixed PAMAP2 evaluation** for all three sources, including the fully retuned pairing null.",
              "3. **H3: not confirmed after the planned correction.** Positive average gains remain uncertain and do not justify a claim of necessity or reliable superiority.",
              "4. **MPNet text is the best observed CCA source**, descriptively. The same data were used to compare sources, so that ranking needs external validation before a general claim.",
              "5. The study concerns linear structure in fixed features, few activities and dependent regroupings. It does not establish nonlinear limitations, all-activity deployment accuracy, superiority to unmatched neural benchmarks, or generalization to new datasets.", "",
              "No extra experiment is required to finish the planned course study: complete the written scientific presentation using these audited outcomes. Optional next tests should address participant/class coverage and isolate regularization effects, or validate a fixed method on another dataset. See [the next-stage plan](docs/NEXT_STAGE_PLAN.md). Do not rerun or expand the old test search until a favourable H3 p-value appears.", "",
              "## 10. Reproducibility and files", "",
              "- [Readable audit](reports/final/AUDIT.md) and [full audit/derived metrics](reports/final/AUDIT.json).",
              "- [Primary metric table](reports/final/main_metrics.csv), [saved summary](reports/final/summary.json), [all grouping scores](reports/final/transfer.csv), and [original run manifest](reports/final/run.json).",
              "- [Figures](reports/final/figures/) and [reproducibility notebook](notebooks/HDDA_CCA_Study.ipynb).",
              "- The complete final `results/full` tree is preserved in `artifacts/final_results_2026-11-05.zip`, with an adjacent file/SHA256 manifest. The earlier partial archive remains historical evidence.",
              "- Raw data, numerical inputs, original implementation and configuration remain unchanged. New audit/report scripts are separate from the recorded numerical code.", "",
              "To recheck the completed local run:", "", "```powershell", ".\\.venv\\Scripts\\python.exe scripts\\audit_results.py --replay", ".\\.venv\\Scripts\\python.exe scripts\\build_final_report.py", "```", "",
              "The audit does not rerun the full 150,000-fit null. It reads every saved null record and replays the fixed sample described above. Extracted results must match the original environment/path/code identity before trying to resume or rerun stages; never bypass the run guards.", ""]
    text="\n".join(lines)
    (ROOT / "FINAL_REPORT.md").write_text(text,encoding="utf-8")
    archived_text=text.replace("](docs/","](../../docs/").replace("](reports/","](../../reports/").replace("](notebooks/","](../../notebooks/")
    (OUT / "FINAL_REPORT.md").write_text(archived_text,encoding="utf-8")
    for name in ["AUDIT.md","AUDIT.json","summary.json","transfer.csv","diagnostics.json","supervised_lda.json","run.json","REPORT.md",*[f"confusion_{s}.json" for s in sources]]:
        shutil.copy2(OUT / name,PUBLIC / name)
    shutil.copytree(OUT / "figures",PUBLIC / "figures",dirs_exist_ok=True)
    identities={name:hashlib.sha256((OUT / name).read_bytes()).hexdigest() for name in ["run.json","summary.json","AUDIT.json"]}
    (PUBLIC / "evidence_identity.json").write_text(json.dumps(identities,indent=2)+"\n",encoding="utf-8")
    print("Wrote FINAL_REPORT.md and reports/final/ from audited evidence")


if __name__=="__main__": main()
