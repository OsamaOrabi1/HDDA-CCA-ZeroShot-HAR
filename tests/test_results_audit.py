"""Check the independent auditor rejects corrupted prediction evidence."""
import copy
import importlib.util
from pathlib import Path
import unittest

import numpy as np

path=Path(__file__).resolve().parents[1] / "scripts/audit_results.py"
spec=importlib.util.spec_from_file_location("results_auditor",path)
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class ResultsAuditTests(unittest.TestCase):
    def setUp(self):
        self.y=np.array([0,0,0,1,2])
        self.mask=np.array([True,True,True,True,False])
        self.record=dict(test_indices=[0,1,2,3],predictions=[0,0,0,0],accuracy=.5,
                         confusion=[[3,0],[1,0]],n_test=4,class_support=[3,1])

    def test_macro_not_window_weighted_accuracy(self):
        self.assertEqual(audit.accuracy(self.y[:4],np.array([0,0,0,0])),.5)
        audit.verify_predictions(self.record,self.mask,[0,1],self.y,"valid")

    def test_incorrect_accuracy_is_rejected(self):
        self.record["accuracy"]=.75
        with self.assertRaises(AssertionError): audit.verify_predictions(self.record,self.mask,[0,1],self.y,"wrong metric")

    def test_outside_candidate_prediction_is_rejected(self):
        self.record["predictions"][0]=2
        with self.assertRaises(AssertionError): audit.verify_predictions(self.record,self.mask,[0,1],self.y,"wrong candidate")

    def test_wrong_window_indices_are_rejected(self):
        self.record["test_indices"]=[0,1,2,4]
        with self.assertRaises(AssertionError): audit.verify_predictions(self.record,self.mask,[0,1],self.y,"wrong split")

    def test_wrong_confusion_is_rejected(self):
        self.record["confusion"]=[[2,1],[1,0]]
        with self.assertRaises(AssertionError): audit.verify_predictions(self.record,self.mask,[0,1],self.y,"wrong confusion")

    def test_plus_one_ties_and_multiplicity(self):
        self.assertEqual(audit.perm_p(3,[0,1,2]),.25)
        self.assertEqual(audit.perm_p(2,[0,1,2]),.5)
        np.testing.assert_allclose(audit.holm_independent([.01,.04,.03]),[.03,.06,.06])


if __name__=="__main__": unittest.main()
