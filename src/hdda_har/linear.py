from __future__ import annotations

from itertools import product

import numpy as np

from .io import unit


def inverse_root(cov, alpha=0):
    """Symmetric pseudoinverse square root; ridge is relative to mean variance."""
    eig, vec = np.linalg.eigh(cov)
    ridge = alpha * max(float(np.trace(cov) / len(cov)), 1e-15)
    val = eig + ridge
    keep = val > max(float(val.max()), 1e-15) * 1e-12
    return (vec[:, keep] / np.sqrt(val[keep])) @ vec[:, keep].T


class SensorBasis:
    """Fit X preprocessing once per training mask; cache class sufficient statistics.

    Coordinates of held-out rows use only the training mean, scale and rotation.
    Y has one row per class; no replicated N x 1024 matrix is ever needed.
    """
    def __init__(self, X, y, train_mask, classes):
        self.classes = np.asarray(sorted(classes), dtype=int)
        self.y = y
        self.mask = np.asarray(train_mask, dtype=bool)
        tr = X[self.mask]
        if len(tr) < 3:
            raise ValueError("Too few training windows")
        self.mean = tr.mean(0)
        self.scale = tr.std(0)
        self.scale[self.scale < 1e-12] = 1
        Z = (tr - self.mean) / self.scale
        cov = Z.T @ Z / (len(Z)-1)
        eig, vec = np.linalg.eigh(cov)
        order = np.argsort(eig)[::-1]
        self.eig = np.maximum(eig[order], 0)
        self.rotation = vec[:, order]
        self.coordinates = ((X - self.mean) / self.scale) @ self.rotation
        self.n = len(tr)
        self.counts = np.array([np.sum(self.mask & (y == c)) for c in self.classes])
        if np.any(self.counts == 0):
            raise ValueError("Training classes without windows")
        self.sums = np.stack([self.coordinates[self.mask & (y == c)].sum(0) for c in self.classes])


class DescriptionBasis:
    def __init__(self, V, classes, r=None):
        self.mean = V[classes].mean(0)
        _, s, vt = np.linalg.svd(V[classes] - self.mean, full_matrices=False)
        rank = int(np.sum(s > max(s[0], 1e-15) * 1e-12))
        r = rank if r is None else min(r, rank)
        if r < 1:
            raise ValueError("Rank-zero descriptions")
        self.rotation = vt[:r].T
        self.coordinates = (V - self.mean) @ self.rotation


class LinearMap:
    def __init__(self, sensor, V, params, kind="cca", description_basis=None):
        self.sensor = sensor
        self.params = dict(params)
        self.kind = kind
        k = params.get("x_components") or len(sensor.eig)
        self.k = k = min(k, len(sensor.eig))
        self.desc = description_basis or DescriptionBasis(V, sensor.classes, params.get("y_components"))
        Y = self.desc.coordinates[sensor.classes]
        self.ymean = np.average(Y, weights=sensor.counts, axis=0)
        Yc = Y - self.ymean
        yy = (Yc.T * sensor.counts) @ Yc / (sensor.n-1)
        xy = sensor.sums[:, :k].T @ Yc / (sensor.n-1)
        if kind == "ridge":
            self.raw_vectors = V
            self.raw_ymean = np.average(V[sensor.classes], weights=sensor.counts, axis=0)
            lam = params["alpha_x"] * max(float(sensor.eig[:k].mean()), 1e-15)
            self.A = xy / np.maximum(sensor.eig[:k, None] + lam, 1e-15)
            self.B = np.eye(len(yy))
            self.rho = np.ones(len(yy))
        else:
            lam = params["alpha_x"] * max(float(sensor.eig[:k].mean()), 1e-15)
            val = sensor.eig[:k] + lam
            dx = np.zeros(k)
            ok = val > max(float(val.max()), 1e-15) * 1e-12
            dx[ok] = 1 / np.sqrt(val[ok])
            wy = inverse_root(yy, params["alpha_y"])
            u, s, vt = np.linalg.svd(dx[:, None] * xy @ wy, full_matrices=False)
            good = s > max(float(s[0]), 1e-15) * 1e-10
            self.rho = np.clip(s[good], 0, 1)
            self.A = dx[:, None] * u[:, good]
            self.B = wy @ vt[good].T

    def embeddings(self, mask, candidates):
        if self.kind == "ridge":
            xs = (self.sensor.coordinates[mask, :self.k] @ self.A) @ self.desc.rotation.T + self.raw_ymean
            return xs, self.raw_vectors[candidates]
        xs = self.sensor.coordinates[mask, :self.k] @ self.A
        ys = (self.desc.coordinates[candidates] - self.ymean) @ self.B
        if self.params.get("rho_weighted", False):
            # sqrt on both sides gives rho-weighted inner products and norms.
            w = np.sqrt(self.rho)
            xs = xs * w; ys = ys * w
        return xs, ys

    def predict(self, mask, candidates):
        if self.kind == "ridge":
            # Exact original-description-space cosine ranking, without N x q allocation.
            # The predicted-vector norm is constant across candidates for each test row.
            z = self.sensor.coordinates[mask, :self.k] @ self.A
            v = self.raw_vectors[candidates]
            scores = (z @ (v @ self.desc.rotation).T + self.raw_ymean @ v.T) / np.maximum(np.linalg.norm(v, axis=1), 1e-15)
            return np.asarray(candidates)[np.argmax(scores, axis=1)]
        xs, ys = self.embeddings(mask, candidates)
        return np.asarray(candidates)[np.argmax(unit(xs) @ unit(ys).T, axis=1)]

    def feature_weights(self):
        return (self.sensor.rotation[:, :self.k] @ self.A) / self.sensor.scale[:, None]


def macro_accuracy(y, pred, classes):
    scores = [float(np.mean(pred[y == c] == c)) for c in classes if np.any(y == c)]
    if not scores:
        raise ValueError("No evaluation windows")
    return float(np.mean(scores))


def cca_grid(config):
    g = config["grid"]
    return [{"x_components": k, "y_components": r, "alpha_x": a, "alpha_y": b, "rho_weighted": w}
            for k, r, (a, b), w in product(g["x_components"], g["y_components"], g["alpha_pairs"], g["rho_weighted"])]


def select_model(bases, V, params, kind="cca"):
    """Equal mean over three pseudo-unseen groups. Fixed grid order breaks ties."""
    scores = []
    descriptions, fitted = {}, {}
    for p in params:
        vals = []
        for i, (basis, val_mask, candidates) in enumerate(bases):
            dk = (i, p.get("y_components"))
            if dk not in descriptions:
                descriptions[dk] = DescriptionBasis(V, basis.classes, p.get("y_components"))
            fk = (i, p.get("x_components"), p.get("y_components"), p["alpha_x"], p.get("alpha_y"))
            if fk not in fitted:
                fitted[fk] = LinearMap(basis, V, p, kind, descriptions[dk])
            model = fitted[fk]
            model.params["rho_weighted"] = p.get("rho_weighted", False)
            pred = model.predict(val_mask, candidates)
            vals.append(macro_accuracy(basis.y[val_mask], pred, candidates))
        scores.append(float(np.mean(vals)))
    best = int(np.argmax(scores))
    return params[best], scores[best], scores
