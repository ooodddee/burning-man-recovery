import pickle
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from src.paired import (
    validate,
    spectral,
    read_array,
    distance,
    representations,
    sites,
    TARGET,
)
from src.grid import crop, X, Y
from src.evaluate import summarize


class Recovery(unittest.TestCase):
    def setUp(self):
        self.a = np.full((8, 8, 4), 3000, np.float32)

    def test_points(self):
        points = sites()
        self.assertEqual(len(points), 33)
        self.assertEqual((points[TARGET] > 1).sum(), 21)

    def test_missing(self):
        for value in (0, np.nan, np.inf, -1, 10001):
            b = self.a.copy()
            b[1, 1, 0] = value
            with self.assertRaises(ValueError):
                validate([self.a, b])

    def test_grid(self):
        with self.assertRaises(ValueError):
            validate([self.a, self.a[:-1]])
        np.testing.assert_equal(crop(self.a, X + 35, Y - 35), self.a[:7, :7])
        with self.assertRaises(ValueError):
            crop(self.a, X, Y)

    def test_band_order(self):
        b = self.a.copy()
        b[..., 3] += 400
        scores = spectral(validate([self.a, b]))
        self.assertEqual(scores["rgb_mae"], 0)
        self.assertAlmostEqual(scores["nir_mae"], 0.04)
        self.assertAlmostEqual(scores["four_mae"], 0.01)

    def test_cache(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "a.pkl"
            p.write_bytes(pickle.dumps(self.a, protocol=4))
            np.testing.assert_equal(read_array(p), self.a)
            p.write_bytes(pickle.dumps(None))
            with self.assertRaises(ValueError):
                read_array(p)

    def test_tokens(self):
        tok = np.ones((2, 257, 3))
        tok[1, 0] *= -1
        cnn = np.ones((2, 2048))
        scores = representations(tok, cnn)
        self.assertAlmostEqual(scores["cls"], 2)
        for k in ("pooled", "local", "resnet"):
            self.assertAlmostEqual(scores[k], 0)
        with self.assertRaises(ValueError):
            representations(tok[:, 1:], cnn)
        with self.assertRaises(ValueError):
            distance(np.zeros(3), np.ones(3))

    def test_paired(self):
        df = pd.DataFrame({TARGET: [1, 2, 2, 3, 4, 5], "a": [0, 1, 1, 2, 3, 4]})
        df["b"] = df.a - 0.18
        rows = summarize(df, ["a", "b"], 500)
        self.assertAlmostEqual(rows[1]["delta_low"], 0)
        self.assertAlmostEqual(rows[1]["rho"], 1)


class SceneQuality(unittest.TestCase):
    def test_local_cloud_and_missing(self):
        from unittest.mock import patch
        from src.grid import check

        a = np.full((500, 700, 5), 3000, dtype=np.int16)
        a[..., 4] = 5
        with patch("src.grid.scene", return_value=a):
            self.assertTrue(check(None).status.eq("ok").all())
            a[..., 4] = 3
            self.assertTrue(check(None).status.eq("SCL").all())
            a[..., 4] = 9
            self.assertTrue(check(None).status.eq("SCL").all())
            a[..., 4] = 5
            a[..., 0] = 0
            self.assertTrue(check(None).status.eq("DN").all())

    def test_rgb(self):
        from src.features import patch_to_pil

        a = np.full((8, 8, 4), 2000, dtype=float)
        a[..., 2] = 5500
        a[..., 3] = 5500
        self.assertEqual(patch_to_pil(a).getpixel((0, 0)), (255, 0, 0))

    def test_token_order(self):
        tok = np.ones((2, 257, 2))
        tok[0, 1::2] = [1, 0]
        tok[0, 2::2] = [0, 1]
        tok[1, 1:] = tok[0, 1:][::-1]
        result = representations(tok, np.ones((2, 2048)))
        self.assertAlmostEqual(result["local"], 1)
        self.assertAlmostEqual(result["pooled"], 0)


class PublishedPanel(unittest.TestCase):
    def test_manifest(self):
        from src.paired import ROOT

        a = pd.read_csv(ROOT / "reports/windows.csv")
        b = pd.read_csv(ROOT / "reports/scores.csv")
        keys = ["site_id", "buffer_m", "sha256", "height", "width"]
        self.assertEqual(len(a.merge(b, on=keys, validate="1:1")), 165)
        self.assertTrue(a.aligned.all() and b.status.eq("ok").all())

    def test_family(self):
        from src.paired import ROOT
        from src.spatial import family

        a = pd.read_csv(ROOT / "reports/scores.csv")
        b = family(a)
        self.assertEqual(len(b), 38)
        self.assertAlmostEqual(b.query("method=='legacy'").rho.item(), 0.0558388413)
        pd.testing.assert_frame_equal(b, pd.read_csv(ROOT / "reports/family.csv"))
