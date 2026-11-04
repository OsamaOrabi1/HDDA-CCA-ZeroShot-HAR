from __future__ import annotations

import csv
import importlib.metadata
import itertools
import platform
import time
from pathlib import Path

import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.metrics import confusion_matrix

from .io import ROOT, digest, identity, read_json, unit, write_json
from .linear import LinearMap, SensorBasis, cca_grid, macro_accuracy, select_model
from .protocol import NAMES, inner_folds, make_plan
from .statistics import holm, permutation_p, signed_rank


def load_data(feature_path, vector_dir, sources):
    with np.load(feature_path, allow_pickle=False) as f:
        X, y, person = f["X"].astype(float), f["y"].astype(int), f["person"].astype(int)
        if f["class_names"].tolist() != NAMES:
            raise ValueError("Feature class order mismatch")
    if X.shape[1] != 378 or not np.isfinite(X).all() or set(y) != set(range(18)):
        raise ValueError("Invalid feature table")
    vectors = {}
    for source in sources:
        p = Path(vector_dir) / f"{source}.npz"
        if not p.exists():
            raise FileNotFoundError(f"Missing {p}; run scripts/prepare.py mpnet if needed")
        with np.load(p, allow_pickle=False) as f:
            names = f["labels"].tolist()
            V = np.stack([f["emb"][names.index(n)] for n in NAMES]).astype(float)
        if not np.isfinite(V).all() or np.any(np.linalg.norm(V, axis=1) < 1e-12):
            raise ValueError(f"Invalid {source} vectors")
        vectors[source] = unit(V)
    return X, y, person, vectors


def bind_run(out, cfg, feature_path, vector_dir, sources, mode):
    """Bind resumption to code, frozen settings and exact input bytes."""
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    files = [Path(feature_path), *[Path(vector_dir) / f"{s}.npz" for s in sources]]
    code = [*sorted((ROOT / "src/hdda_har").glob("*.py")), ROOT / "scripts/run_study.py", ROOT / "scripts/prepare.py"]
    key = {"config": cfg, "mode": mode, "sources": sources,
           "inputs": {str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p): digest(p) for p in files},
           "code": {str(p.relative_to(ROOT)): digest(p) for p in code},
           "versions": {p: importlib.metadata.version(p) for p in ["numpy", "scipy", "scikit-learn"]},
           "python": platform.python_version()}
    run_id = identity(key)
    manifest = out / "run.json"
    if manifest.exists():
        if read_json(manifest)["run_id"] != run_id:
            raise RuntimeError("Run configuration/code/data changed. Use a new --output directory")
    else:
        write_json(manifest, {"run_id": run_id, **key, "plan": make_plan(cfg["regroupings"], cfg["seed"])})
    return run_id


def make_bases(X, y, person, seen, cfg, holdout=None, inner=True):
    eligible = np.ones(len(y), bool) if holdout is None else person != holdout
    seen = [c for c in seen if np.any(eligible & (y == c))]
    train = eligible & np.isin(y, seen)
    outer = SensorBasis(X, y, train, seen)
    bases = []
    if inner:
        for val in inner_folds(seen, cfg["seed"]):
            tr = sorted(set(seen) - set(val))
            vm = eligible & np.isin(y, val)
            if not all(np.any(vm & (y == c)) for c in val):
                raise ValueError("Inner fold lacks a class")
            bases.append((SensorBasis(X, y, eligible & np.isin(y, tr), tr), vm, val))
    return outer, bases


def one_result(model, mask, unseen, y, chosen, val_score=None):
    pred = model.predict(mask, unseen)
    yt = y[mask]
    return {"accuracy": macro_accuracy(yt, pred, unseen), "unseen": unseen, "n_test": int(mask.sum()),
            "class_support": [int(np.sum(yt == c)) for c in unseen], "params": chosen, "inner_score": val_score,
            "confusion": confusion_matrix(yt, pred, labels=unseen), "test_indices": np.flatnonzero(mask), "predictions": pred,
            "regularized_singular_values": model.rho}


def h1(X, y, vectors, cfg, output, start=0, stop=None):
    output = Path(output)
    stop = cfg["permutations"] if stop is None else min(stop, cfg["permutations"])
    basis = SensorBasis(X, y, np.ones(len(y), bool), list(range(18)))
    rng = np.random.default_rng(cfg["permutation_seed"])
    perms = [rng.permutation(18) for _ in range(stop)]
    for source, V in vectors.items():
        path = output / "h1" / source
        observed_path = path / "observed.json"
        if not observed_path.exists():
            scores = {}
            for r in cfg["h1_ranks"]:
                p = dict(x_components=cfg["h1_x_components"], y_components=r, alpha_x=cfg["h1_alpha_x"], alpha_y=cfg["h1_alpha_y"])
                m = LinearMap(basis, V, p)
                scores[str(r)] = {"statistic": float(np.sum(m.rho**2)), "rho": m.rho}
            # Unregularized full-rank spectrum invariant to descriptions, including permutations.
            p = dict(x_components=None, y_components=None, alpha_x=0., alpha_y=0.)
            true = LinearMap(basis, V, p).rho
            shuffled = LinearMap(basis, V[perms[0] if perms else np.arange(18)[::-1]], p).rho
            onehot = LinearMap(basis, np.eye(18), p).rho
            error = float(max(np.max(np.abs(true-shuffled)), np.max(np.abs(true-onehot))))
            if error > 1e-6:
                raise RuntimeError(f"CCA invariance check failed: {error}")
            write_json(observed_path, {"ranks": scores, "invariance_max_abs_error": error,
                                       "rho_description": true, "rho_onehot": onehot})
        for i in range(start, stop):
            f = path / "permutations" / f"{i:04d}.json"
            if f.exists():
                continue
            scores = {}
            for r in cfg["h1_ranks"]:
                p = dict(x_components=cfg["h1_x_components"], y_components=r, alpha_x=cfg["h1_alpha_x"], alpha_y=cfg["h1_alpha_y"])
                scores[str(r)] = float(np.sum(LinearMap(basis, V[perms[i]], p).rho**2))
            write_json(f, {"index": i, "permutation": perms[i], "statistics": scores})
        print(f"H1 {source}: requested permutations [{start}, {stop}) complete", flush=True)


def transfer(X, y, person, vectors, cfg, output, groups=None, lopo=False, limit_folds=None):
    plan = make_plan(cfg["regroupings"], cfg["seed"])
    if groups:
        plan = [g for g in plan if g["name"] in groups]
    people = sorted(np.unique(person)) if lopo else [None]
    if lopo:
        plan = [g for g in plan if g["name"] == "published"]
    grid = cca_grid(cfg)
    ridge_grid = [dict(x_components=None, y_components=None, alpha_x=a) for a in cfg["ridge_alphas"]]
    counter = 0
    for held in people:
        for group in plan:
            for fold, unseen in enumerate(group["folds"]):
                if limit_folds is not None and counter >= limit_folds:
                    return
                counter += 1
                seen = sorted(set(range(18))-set(unseen))
                prefix = Path(output) / ("lopo" if lopo else "observed")
                if held is not None:
                    prefix = prefix / f"person_{held}"
                destinations = {s: prefix / s / group["name"] / f"fold_{fold}.json" for s in vectors}
                if all(p.exists() for p in destinations.values()):
                    continue
                mask = np.isin(y, unseen) & ((person == held) if held is not None else True)
                present = [c for c in unseen if np.any(mask & (y == c))]
                if not present:
                    for dest in destinations.values():
                        write_json(dest, {"skipped": "held-out participant has no windows of these activities", "unseen": unseen})
                    continue
                # Unrecorded LOPO test activities remain candidate descriptions; macro averages supported classes only.
                basis, inner = make_bases(X, y, person, seen, cfg, held)
                for source, V in vectors.items():
                    dest = destinations[source]
                    if dest.exists():
                        continue
                    tick = time.perf_counter()
                    chosen, val, _ = select_model(inner, V, grid)
                    model = LinearMap(basis, V, chosen)
                    result = {"group": group["name"], "fold": fold, "source": source, "held_out_person": held,
                              "chance": 1/len(unseen), "supported_classes": present,
                              "training_classes": basis.classes,
                              "unavailable_training_classes": sorted(set(seen)-set(basis.classes)),
                              "cca": one_result(model, mask, unseen, y, chosen, val)}
                    # Store feature weights from the actual seen-only fit for interpretation.
                    weights_path = dest.with_suffix(".weights.npz")
                    weights_path.parent.mkdir(parents=True, exist_ok=True)
                    np.savez_compressed(weights_path, weights=model.feature_weights(), rho=model.rho)
                    if not lopo:
                        minimal = LinearMap(basis, V, cfg["minimal"])
                        rp, rv, _ = select_model(inner, V, ridge_grid, "ridge")
                        ridge = LinearMap(basis, V, rp, "ridge")
                        result["minimal"] = one_result(minimal, mask, unseen, y, cfg["minimal"])
                        result["ridge"] = one_result(ridge, mask, unseen, y, rp, rv)
                    result["seconds"] = time.perf_counter()-tick
                    write_json(dest, result)
                    print(f"{'LOPO' if lopo else 'Transfer'} {held} {source} {group['name']} fold {fold}: saved ({result['seconds']:.1f}s)", flush=True)


def null_transfer(X, y, person, vectors, cfg, output, start=0, stop=None, groups=None, limit_folds=None):
    stop = cfg["permutations"] if stop is None else min(stop, cfg["permutations"])
    rng = np.random.default_rng(cfg["permutation_seed"])
    perms = [rng.permutation(18) for _ in range(stop)]
    plan = make_plan(cfg["regroupings"], cfg["seed"])
    plan = [g for g in plan if g["name"] != "published" and (not groups or g["name"] in groups)]
    grid = cca_grid(cfg)
    counter = 0
    for group in plan:
        for fold, unseen in enumerate(group["folds"]):
            if limit_folds is not None and counter >= limit_folds:
                return
            counter += 1
            prefix = Path(output) / "null"
            def dest(s, i):
                return prefix / s / group["name"] / f"fold_{fold}" / f"{i:04d}.json"
            pending = [(s, i) for s in vectors for i in range(start, stop) if not dest(s, i).exists()]
            if not pending:
                continue
            seen = sorted(set(range(18))-set(unseen))
            basis, inner = make_bases(X, y, person, seen, cfg)
            mask = np.isin(y, unseen)
            for source, i in pending:
                tick = time.perf_counter()
                # Reassign ALL rows and use that same assignment for fit, inner validation, and test candidates.
                V = vectors[source][perms[i]]
                chosen, val, _ = select_model(inner, V, grid)
                model = LinearMap(basis, V, chosen)
                pred = model.predict(mask, unseen)
                write_json(dest(source, i), {"index": i, "permutation": perms[i], "accuracy": macro_accuracy(y[mask], pred, unseen),
                                             "params": chosen, "inner_score": val, "seconds": time.perf_counter()-tick})
                if i % 10 == 0:
                    print(f"Null {source} {group['name']} fold {fold}, permutation {i}: saved", flush=True)


def ceiling(X, y, person, cfg, output):
    """Supervised reference, with labelled ALL-class training on other participants.

    Separate task from zero-shot; no overlapping windows cross the person split.
    """
    path = Path(output) / "supervised_lda.json"
    if path.exists():
        return
    rows = []
    for held in sorted(np.unique(person)):
        train = person != held; test = ~train
        mean, sd = X[train].mean(0), X[train].std(0)
        sd[sd < 1e-12] = 1
        m = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto")
        m.fit((X[train]-mean)/sd, y[train])
        pred = m.predict((X[test]-mean)/sd)
        rows.append({"person": int(held), "accuracy": macro_accuracy(y[test], pred, range(18)),
                     "training_classes": m.classes_,
                     "test_indices": np.flatnonzero(test), "predictions": pred, "confusion": confusion_matrix(y[test], pred, labels=range(18))})
    write_json(path, {"protocol": "LOPO supervised all-class reference; not an upper bound theorem or matched record-ZSL score", "people": rows,
                      "participant_mean": float(np.mean([r["accuracy"] for r in rows]))})


def summarize(output, cfg, sources):
    output = Path(output)
    summary = {"status": "partial", "H1": [], "H2": [], "H3": [], "transfer": [], "LOPO": []}
    plan = make_plan(cfg["regroupings"], cfg["seed"])
    complete_h1 = complete_h2 = True
    published_complete = True
    for source in sources:
        obs_path = output / "h1" / source / "observed.json"
        null_paths = [output / "h1" / source / "permutations" / f"{i:04d}.json" for i in range(cfg["permutations"])]
        if obs_path.exists():
            obs = read_json(obs_path)
            for r in cfg["h1_ranks"]:
                null = [read_json(p)["statistics"][str(r)] for p in null_paths if p.exists()]
                ready = len(null) == cfg["permutations"]
                summary["H1"].append({"source": source, "rank": r, "statistic": obs["ranks"][str(r)]["statistic"],
                                      "n_permutations": len(null), "p": permutation_p(obs["ranks"][str(r)]["statistic"], null) if ready else None})
                complete_h1 &= ready
        else:
            complete_h1 = False
        by_group = {}
        for g in plan:
            paths = [output / "observed" / source / g["name"] / f"fold_{f}.json" for f in range(5)]
            if not all(p.exists() for p in paths):
                continue
            data = [read_json(p) for p in paths]
            means = {method: float(np.mean([d[method]["accuracy"] for d in data])) for method in ["cca", "minimal", "ridge"]}
            means["chance"] = float(np.mean([d["chance"] for d in data]))
            by_group[g["name"]] = means
            summary["transfer"].append({"source": source, "group": g["name"], **means})
        random_groups = [g["name"] for g in plan if g["name"] != "published"]
        ready_obs = all(g in by_group for g in random_groups)
        published_complete &= "published" in by_group
        if ready_obs:
            cca = np.array([by_group[g]["cca"] for g in random_groups])
            chance = np.array([by_group[g]["chance"] for g in random_groups])
            minimal = np.array([by_group[g]["minimal"] for g in random_groups])
            null_rows = []
            for i in range(cfg["permutations"]):
                row = []
                for g in random_groups:
                    paths = [output / "null" / source / g / f"fold_{f}" / f"{i:04d}.json" for f in range(5)]
                    if not all(p.exists() for p in paths):
                        break
                    row.append(np.mean([read_json(p)["accuracy"] for p in paths]))
                if len(row) == len(random_groups):
                    null_rows.append(row)
            ready_null = len(null_rows) == cfg["permutations"]
            summary["H2"].append({"source": source, "accuracy": float(cca.mean()), "chance": float(chance.mean()),
                                  "group_accuracies": cca, "group_chance": chance, "n_permutations": len(null_rows),
                                  "p_pairing": permutation_p(cca.mean(), np.mean(null_rows, axis=1)) if ready_null else None,
                                  "p_pairing_by_group": [permutation_p(cca[j], np.array(null_rows)[:, j]) for j in range(len(cca))] if ready_null else None,
                                  "p_chance": signed_rank(cca-chance, "greater") if len(cca) >= 2 else None})
            summary["H3"].append({"source": source, "group_differences": cca-minimal, "mean_difference": float(np.mean(cca-minimal)),
                                  "p": signed_rank(cca-minimal) if len(cca) >= 2 else None})
            complete_h2 &= ready_null
        else:
            complete_h2 = False
        for pd in sorted((output / "lopo").glob("person_*")):
            paths = list((pd / source / "published").glob("fold_*.json"))
            if len(paths) == 5:
                rows = [read_json(p) for p in paths]
                valid = [d for d in rows if "cca" in d]
                if valid:
                    summary["LOPO"].append({"source": source, "person": pd.name, "accuracy": float(np.mean([d["cca"]["accuracy"] for d in valid])), "folds_with_windows": len(valid)})
    # Do not emit multiplicity-adjusted p-values for an incomplete family.
    for section, key in [("H1", "p"), ("H2", "p_pairing"), ("H2", "p_chance"), ("H3", "p")]:
        rows = summary[section]
        expected = len(cfg["sources"])*len(cfg["h1_ranks"]) if section == "H1" else len(cfg["sources"])
        if len(rows) == expected and all(r[key] is not None for r in rows):
            for row, p in zip(rows, holm([r[key] for r in rows])):
                row[key+"_holm"] = p
    has_lda = (output / "supervised_lda.json").exists()
    lopo_complete = len(summary["LOPO"]) == 9*len(sources)
    summary["status"] = "primary_complete" if complete_h1 and complete_h2 else "partial"
    summary["supervised_reference_complete"] = has_lda
    summary["lopo_complete"] = lopo_complete
    summary["sources"] = sources
    summary["all_planned_sources"] = set(sources) == set(cfg["sources"])
    summary["published_complete"] = published_complete
    summary["full_study_complete"] = bool(complete_h1 and complete_h2 and published_complete and has_lda and lopo_complete and summary["all_planned_sources"])
    summary["inference_note"] = "Regroupings reuse activities and windows. Wilcoxon tests are descriptive sensitivity tests, not independent population replications."
    write_json(output / "summary.json", summary)
    flat = summary["transfer"]
    if flat:
        with open(output / "transfer.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(flat[0])); w.writeheader(); w.writerows(flat)
    return summary
