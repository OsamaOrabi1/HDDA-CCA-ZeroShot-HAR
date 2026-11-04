from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hdda_har.features import COLUMNS, FEATURE_NAMES, extract_window, segments, starts
from hdda_har.io import read_json
from hdda_har.linear import LinearMap, SensorBasis, inverse_root, macro_accuracy, select_model
from hdda_har.protocol import NAMES, OPTIONAL_PERSON, inner_folds, make_plan
from hdda_har.statistics import holm, permutation_p, signed_rank


class ScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.threads = threadpool_limits(1)
        cls.cfg = read_json(ROOT / "configs/study.json")
        rng = np.random.default_rng(71)
        cls.V = rng.normal(size=(8, 16))
        cls.y = np.repeat(np.arange(8), 25)
        cls.X = cls.V[cls.y] @ rng.normal(size=(16, 12)) + rng.normal(size=(200, 12))

    @classmethod
    def tearDownClass(cls): cls.threads.restore_original_limits()

    def test_378_features_and_parseval(self):
        cfg = self.cfg["features"]
        x = np.tile(np.sin(2*np.pi*2*np.arange(521)/100)[:, None], (1, 18))
        out = extract_window(x, cfg)
        self.assertEqual(len(FEATURE_NAMES), 378)
        self.assertEqual(len(set(FEATURE_NAMES)), 378)
        self.assertEqual(out.shape, (378,))
        stats = out[:360].reshape(24, 15)
        np.testing.assert_allclose(stats[:, 11:].sum(1), stats[:, 1]**2, rtol=1e-12, atol=1e-12)
        self.assertLess(abs(stats[0, 10]-2), 100/521)
        self.assertTrue(np.isfinite(extract_window(np.ones((521, 18)), cfg)).all())

    def test_correct_raw_sensor_columns(self):
        self.assertEqual(COLUMNS, [4,5,6,10,11,12,21,22,23,27,28,29,38,39,40,44,45,46])
        self.assertEqual(OPTIONAL_PERSON[110], 101)
        self.assertEqual(OPTIONAL_PERSON[114], 109)

    def test_segment_boundaries_and_window_compatibility(self):
        raw = np.array([[0,1],[.01,1],[.02,0],[.03,1],[.04,1],[.2,1],[.21,1]])
        got = [i.tolist() for i in segments(raw, self.cfg["features"])]
        self.assertEqual(got, [[0,1],[3,4],[5,6]])
        for length in [521,522,1032,2200]:
            expected = np.arange(0, max(length-521,0), 511)[:-1]
            np.testing.assert_array_equal(starts(length, self.cfg["features"]), expected)

    def test_full_rank_invariance_to_onehot_and_permutation(self):
        basis = SensorBasis(self.X, self.y, np.ones(len(self.y), bool), range(8))
        p = dict(x_components=None, y_components=None, alpha_x=0, alpha_y=0)
        a = LinearMap(basis, self.V, p)
        b = LinearMap(basis, self.V[::-1], p)
        c = LinearMap(basis, np.eye(8), p)
        np.testing.assert_allclose(a.rho, b.rho, atol=1e-9)
        np.testing.assert_allclose(a.rho, c.rho, atol=1e-9)

    def test_cca_matches_direct_covariance_solution(self):
        basis = SensorBasis(self.X, self.y, np.ones(len(self.y), bool), range(8))
        p = dict(x_components=None, y_components=3, alpha_x=.1, alpha_y=.2)
        m = LinearMap(basis, self.V, p)
        x = basis.coordinates
        y = m.desc.coordinates[self.y]; y -= y.mean(0)
        xx = x.T @ x / (len(x)-1); yy = y.T @ y/(len(y)-1); xy = x.T @ y/(len(y)-1)
        s = np.linalg.svd(inverse_root(xx, .1) @ xy @ inverse_root(yy, .2), compute_uv=False)
        np.testing.assert_allclose(m.rho, s, atol=1e-10)

    def test_rank_restriction_uses_semantic_geometry(self):
        basis = SensorBasis(self.X, self.y, np.ones(len(self.y), bool), range(8))
        p = dict(x_components=None, y_components=2, alpha_x=0, alpha_y=0)
        a = np.sum(LinearMap(basis, self.V, p).rho**2)
        b = np.sum(LinearMap(basis, self.V[::-1], p).rho**2)
        self.assertGreater(abs(a-b), 1e-4)

    def test_no_outer_feature_or_description_leakage(self):
        seen = list(range(6)); mask = self.y < 6
        a = SensorBasis(self.X, self.y, mask, seen)
        altered = self.X.copy(); altered[~mask] = 1e8
        b = SensorBasis(altered, self.y, mask, seen)
        np.testing.assert_allclose(a.mean, b.mean)
        np.testing.assert_allclose(a.rotation, b.rotation)
        p = dict(x_components=5, y_components=3, alpha_x=.1, alpha_y=.1)
        v = self.V.copy(); v[6:] = 1e8
        ma = LinearMap(a, self.V, p); mb = LinearMap(b, v, p)
        np.testing.assert_allclose(ma.A, mb.A)
        np.testing.assert_allclose(ma.B, mb.B)
        self.assertTrue(all(set(f) <= set(seen) for f in inner_folds(seen, 5)))

    def test_ridge_matches_closed_form(self):
        b = SensorBasis(self.X, self.y, np.ones(len(self.y), bool), range(8))
        p = dict(x_components=None, y_components=None, alpha_x=.1)
        m = LinearMap(b, self.V, p, "ridge")
        x = b.coordinates; y = m.desc.coordinates[self.y]-m.ymean
        lam = .1*np.mean(b.eig)
        ref = np.linalg.solve(x.T @ x/(len(x)-1)+lam*np.eye(x.shape[1]), x.T @ y/(len(x)-1))
        np.testing.assert_allclose(m.A, ref, atol=1e-10)

    def test_ridge_prediction_preserves_unseen_orthogonal_components(self):
        train = self.y < 6
        b = SensorBasis(self.X, self.y, train, range(6))
        m = LinearMap(b, self.V, dict(x_components=None, y_components=None, alpha_x=.1), "ridge")
        x = b.coordinates[train]
        Y = self.V[self.y[train]]
        mu = Y.mean(0)
        coef = np.linalg.solve(x.T @ x/(len(x)-1)+.1*b.eig.mean()*np.eye(x.shape[1]), x.T @ (Y-mu)/(len(x)-1))
        pred_vectors = b.coordinates[~train] @ coef + mu
        candidates = [6,7]
        from hdda_har.io import unit
        expected = np.array(candidates)[(unit(pred_vectors) @ unit(self.V[candidates]).T).argmax(1)]
        np.testing.assert_array_equal(m.predict(~train, candidates), expected)

    def test_folds_and_chance(self):
        a = make_plan(); self.assertEqual(a, make_plan())
        self.assertEqual(len(a), 11)
        for g in a:
            self.assertEqual(sorted(sum(g["folds"], [])), list(range(18)))
            self.assertEqual([len(f) for f in g["folds"]], [4,4,4,3,3])
        self.assertAlmostEqual(np.mean([1/len(f) for f in a[0]["folds"]]), .2833333333333333)

    def test_macro_metric_and_statistics(self):
        self.assertEqual(macro_accuracy(np.array([0,0,0,1]), np.array([0,0,0,0]), [0,1]), .5)
        self.assertEqual(permutation_p(3, [0,1,2]), .25)
        self.assertEqual(signed_rank([0,0,0]), 1)
        np.testing.assert_allclose(holm([.01,.04,.03]), [.03,.06,.06])


if __name__ == "__main__": unittest.main(verbosity=2)
