"""Offline regression test for the notebook's data selection and reporting."""
import contextlib
import io
import json
from pathlib import Path
import types
import unittest
from unittest.mock import patch

import mne
import numpy as np

NOTEBOOK = Path(__file__).resolve().parents[1] / "motor_imagery_csp_svm.ipynb"


class NotebookTests(unittest.TestCase):
    def test_imagery_runs_labels_and_filter_summary(self):
        cells = json.loads(NOTEBOOK.read_text())["cells"]
        ns = {}
        # Real MNE RawArray data and annotations, not real EEG or accuracy data.
        def fake_read(filename, preload=True):
            rng = np.random.default_rng(0)
            raw = mne.io.RawArray(
                rng.standard_normal((2, 1600)) * 1e-6,
                mne.create_info(["C3", "C4"], 160, "eeg"),
            )
            # No T0 annotation: explicit label mapping must still work.
            raw.set_annotations(mne.Annotations([2, 6], [0, 0], ["T1", "T2"]))
            return raw

        def execute(index):
            exec("".join(cells[index]["source"]), ns)

        with mne.use_log_level("ERROR"), patch(
            "mne.datasets.eegbci.load_data", return_value=["synthetic_a", "synthetic_b"]
        ) as load, patch("mne.io.read_raw_edf", side_effect=fake_read), contextlib.redirect_stdout(io.StringIO()):
            execute(0)
            execute(1)
            load.assert_called_once_with(1, [4, 8])
            execute(4)
            execute(5)
            execute(7)
            np.testing.assert_array_equal(ns["y"], [0, 1, 0, 1])

        ns["grid"] = types.SimpleNamespace(best_score_=0.0, best_params_={})
        with contextlib.redirect_stdout(io.StringIO()) as out:
            execute(10)
        info = ns["raw_filtered"].info
        self.assertIn(f"{info['highpass']:g}-{info['lowpass']:g} Hz", out.getvalue())


if __name__ == "__main__":
    unittest.main()
