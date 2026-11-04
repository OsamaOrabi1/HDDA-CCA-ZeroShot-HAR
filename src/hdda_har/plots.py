from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .features import FEATURE_NAMES
from .io import read_json, write_json
from .protocol import NAMES


def make_plots(output, X, y, vectors, cfg):
    output = Path(output)
    dest = output / "figures"; dest.mkdir(parents=True, exist_ok=True)
    sd = X.std(0); sd[sd < 1e-12] = 1
    Z = (X-X.mean(0))/sd
    cov = Z.T @ Z / (len(Z)-1)
    eig = np.maximum(np.linalg.eigvalsh(cov)[::-1], 0)
    positive = eig[eig > max(eig[0], 1e-15)*1e-12]
    diagnostics = {"feature_count": X.shape[1], "window_count": len(X), "numerical_rank": len(positive),
                   "condition_number": float(eig[0]/eig[-1]) if eig[-1] > eig[0]*1e-12 else "singular_at_relative_tolerance_1e-12",
                   "condition_on_numerical_support": float(positive[0]/positive[-1]),
                   "scope": "All-class descriptive exploration only. Outer models fit their own seen-only preprocessing.",
                   "description_pca": {}}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot(np.arange(1, len(eig)+1), np.cumsum(eig)/eig.sum(), label="Sensor features")
    axes[0].set(xlabel="Principal components", ylabel="Cumulative explained variance", title="PAMAP2 sensor features")
    for source, V in vectors.items():
        s = np.linalg.svd(V-V.mean(0), compute_uv=False)
        frac = np.cumsum(s*s)/np.sum(s*s)
        axes[1].plot(np.arange(1, len(s)+1), frac, marker=".", label=source)
        diagnostics["description_pca"][source] = frac.tolist()
    axes[1].set(xlabel="Principal components", ylabel="Cumulative explained variance", title="Frozen descriptions")
    axes[1].legend()
    for ax in axes: ax.grid(alpha=.2); ax.set_ylim(0, 1.03)
    fig.tight_layout(); fig.savefig(dest / "pca.png", dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 6))
    image = ax.imshow(np.clip(cov, -1, 1), vmin=-1, vmax=1, cmap="coolwarm", rasterized=True)
    ax.set(title="Feature correlations (all classes; descriptive)", xlabel="Feature index", ylabel="Feature index")
    fig.colorbar(image, ax=ax, label="Pearson correlation")
    fig.tight_layout(); fig.savefig(dest / "feature_correlations.png", dpi=150); plt.close(fig)
    write_json(output / "diagnostics.json", diagnostics)
    summary = read_json(output / "summary.json")
    sources = list(vectors)
    if summary["transfer"]:
        fig, ax = plt.subplots(figsize=(9, 4))
        for i, source in enumerate(sources):
            rows = [r for r in summary["transfer"] if r["source"] == source and r["group"] != "published"]
            for j, method in enumerate(["cca", "minimal", "ridge"]):
                vals = [r[method] for r in rows]
                if vals:
                    pos = i*4+j
                    ax.scatter(np.full(len(vals), pos), vals, alpha=.7, s=20)
                    ax.scatter([pos], [np.mean(vals)], color="black", marker="_", s=220)
        ax.set_xticks([i*4+j for i in range(len(sources)) for j in range(3)], [f"{s}\n{m}" for s in sources for m in ["CCA", "minimal", "ridge"]], rotation=30, ha="right")
        ax.axhline(17/60, linestyle="--", color="gray", label="Mean fold chance (28.33%)")
        ax.set(ylabel="Mean per-class accuracy", title="Random class regroupings (each dot averages five folds)", ylim=(0, 1))
        ax.legend(); fig.tight_layout(); fig.savefig(dest / "transfer.png", dpi=160); plt.close(fig)
    for source in sources:
        h1_dir = output / "h1" / source
        if (h1_dir / "observed.json").exists():
            obs = read_json(h1_dir / "observed.json")
            null = [read_json(p) for p in sorted((h1_dir / "permutations").glob("*.json"))]
            if null:
                fig, axes = plt.subplots(1, len(cfg["h1_ranks"]), figsize=(11, 3), squeeze=False)
                for ax, r in zip(axes[0], cfg["h1_ranks"]):
                    ax.hist([d["statistics"][str(r)] for d in null], bins=min(30, max(3, len(null)//10)), color="#669bbc")
                    ax.axvline(obs["ranks"][str(r)]["statistic"], color="#c1121f", label="True pairing")
                    ax.set(title=f"r={r}, B={len(null)}", xlabel="Sum of squared canonical correlations")
                axes[0, 0].legend(); fig.suptitle(source); fig.tight_layout(); fig.savefig(dest / f"h1_{source}.png", dpi=160); plt.close(fig)
        # Published folds cover each activity once. No duplicate predictions are pooled.
        paths = [output / "observed" / source / "published" / f"fold_{f}.json" for f in range(5)]
        if all(p.exists() for p in paths):
            cm = np.zeros((18, 18))
            for p in paths:
                d = read_json(p)["cca"]
                cm[np.ix_(d["unseen"], d["unseen"])] += np.array(d["confusion"])
            norm = cm / np.maximum(cm.sum(1, keepdims=True), 1)
            fig, ax = plt.subplots(figsize=(9, 8))
            im = ax.imshow(norm, vmin=0, vmax=1, cmap="Blues")
            ax.set_xticks(range(18), NAMES, rotation=90); ax.set_yticks(range(18), NAMES)
            ax.set(xlabel="Predicted activity", ylabel="True activity", title=f"{source}: published-fold CCA (within-fold candidates)")
            fig.colorbar(im, ax=ax); fig.tight_layout(); fig.savefig(dest / f"confusion_{source}.png", dpi=160); plt.close(fig)
            write_json(output / f"confusion_{source}.json", {"classes": NAMES, "counts": cm})
            wp = paths[0].with_suffix(".weights.npz")
            if wp.exists():
                with np.load(wp, allow_pickle=False) as f:
                    weights = f["weights"]
                importance = np.linalg.norm(weights, axis=1)
                top = np.argsort(importance)[-15:]
                fig, ax = plt.subplots(figsize=(10, 6))
                ax.barh(np.arange(len(top)), importance[top]); ax.set_yticks(range(len(top)), [FEATURE_NAMES[i] for i in top])
                ax.set(title=f"{source}: canonical weight norms, published fold 0", xlabel="Coefficient norm in original feature units (unit dependent)")
                fig.tight_layout(); fig.savefig(dest / f"weights_{source}.png", dpi=160); plt.close(fig)
    lines = ["# HDDA run report", "", f"Status: **{summary['status']}**. Full study complete: **{summary['full_study_complete']}**.", "",
             "Figures and tables are generated from saved records. A partial run has no completed confirmatory conclusions.", "",
             "## Transfer", "", "| Source | Group | CCA | Minimal CCA | Ridge | Chance |", "|---|---|---:|---:|---:|---:|"]
    for r in summary["transfer"]:
        lines.append(f"| {r['source']} | {r['group']} | {r['cca']:.3f} | {r['minimal']:.3f} | {r['ridge']:.3f} | {r['chance']:.3f} |")
    lines += ["", "## Statistical output", "", "See `summary.json` for raw and Holm-adjusted p-values, differences, and permutation counts.",
              "Missing permutations produce null p-values, never an approximate confirmatory result.", "", summary["inference_note"], "",
              "H3 compares the tuned PCA/ridge CCA family against full-rank minimal-ridge CCA. It does not isolate a single ridge penalty.",
              "The supervised LDA reference uses all-class labels from other participants. Its LOPO task differs from record-based zero-shot evaluation.", "",
              "## Artifacts", "", "- `transfer.csv`: one row per completed five-fold grouping", "- `observed/`: chosen parameters, inner scores, test indices, predictions and confusion matrices",
              "- `h1/`, `null/`: indexed permutation assignments and statistics", "- `lopo/`, `supervised_lda.json`: participant robustness and supervised reference",
              "- `figures/`: PCA, correlations, H1 null histograms, transfer, confusion and canonical coefficients", ""]
    (output / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
