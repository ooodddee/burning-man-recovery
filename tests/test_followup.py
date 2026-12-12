import unittest
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from src.footprint import AREA, RADIUS, weights, measure, CACHE, PAIRS, SPECTRAL
from src.followup import generate, REPORTS, chart
from src.diagnostics import plot
from src.sampling import REPLACED, ROLES
from src.paired import sites, spectral, TARGET
from src.grid import X, Y


class Geometry(unittest.TestCase):
    def test_area(self):
        self.assertAlmostEqual(AREA, 404.68564224)
        for dx in [0, 0.001, 1, 4.52, 9.999]:
            w = weights(X + dx, Y - 2.72)
            self.assertAlmostEqual(w.sum(), AREA)
            self.assertTrue(np.all((w >= 0) & (w <= 100.0000001)))

    def test_corner(self):
        w = weights(X, Y, r=5)
        self.assertEqual((w > 0).sum(), 4)
        np.testing.assert_allclose(w[w > 0], np.pi * 25 / 4)
        self.assertFalse(np.allclose(weights(X, Y), weights(X + 0.1, Y)))

    def test_fractional(self):
        a = np.full((1, 2, 5), 3000.0)
        a[..., 4] = 5
        b = a.copy()
        b[0, 0, :4] += 1000
        w = np.array([[25.0, 75.0]])
        self.assertAlmostEqual(measure(a, b, w)["four_mae"], 0.025)
        for k, v in [(0, 0), (2, np.nan), (3, 10001), (4, 9), (4, 3)]:
            bad = b.copy()
            bad[0, 1, k] = v
            result = measure(a, bad, w)
            self.assertEqual(result["coverage"], 0.25)
            self.assertEqual(result["status"], "partial")
            self.assertAlmostEqual(result["four_mae"], 0.1)
        b[..., 4] = 0
        empty = measure(a, b, w)
        self.assertTrue(np.isnan(empty["nir_mae"]))
        self.assertEqual(empty["valid_m2"], 0)


class Followup(unittest.TestCase):
    def test_roles(self):
        self.assertEqual(
            sites().category.value_counts().to_dict(),
            dict(
                CG_exceeding=9,
                CG_exceeding_backup=2,
                backup_passed=7,
                replaced_excluded=9,
                POI=6,
            ),
        )
        a = pd.read_csv(REPORTS / "inspection_inventory.csv", index_col=0)
        self.assertEqual(a.official.sum(), 120)
        self.assertEqual((a.official & a.lat.isna()).sum(), 102)
        self.assertEqual((a.official & (a.appendix_b_ft2_per_acre > 1)).sum(), 11)
        matched = a.dropna(subset=["appendix_b_ft2_per_acre", TARGET])
        np.testing.assert_allclose(
            matched[TARGET], matched.appendix_b_ft2_per_acre, atol=0.005
        )
        self.assertEqual(
            set(a.index[a.official & a.lat.notna()]),
            set(sites().query("category not in ['POI','replaced_excluded']").index),
        )

    def test_replacements(self):
        a = pd.read_csv(REPORTS / "inspection_inventory.csv", index_col=0)
        self.assertEqual(len(set(REPLACED.values())), 9)
        for old, new in REPLACED.items():
            self.assertFalse(a.at[old, "official"])
            self.assertTrue(a.at[new, "official"])
            self.assertEqual(a.at[old, "replacement_partner"], new)
            self.assertEqual(a.at[new, "replacement_partner"], old)
            self.assertIn(new, sites().at[old, "notes"])

    def test_cache(self):
        old = pd.read_csv(REPORTS / "native_grid.csv").set_index(["site_id", "pre"])
        with np.load(CACHE) as f:
            for pre, post in PAIRS:
                pair = np.stack([f[pre], f[post]])
                for i, key in enumerate(f["ids"]):
                    expected = old.loc[(key, int(pre))]
                    actual = spectral(pair[:, i, :, :, :4])
                    for name in SPECTRAL:
                        self.assertAlmostEqual(expected[name], actual[name])

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            generate(path)
            for file in list(path.glob("*.csv")):
                pd.testing.assert_frame_equal(
                    pd.read_csv(file), pd.read_csv(REPORTS / file.name)
                )
            for name in ["roles.png", "footprint_comparison.png"]:
                self.assertGreater((path / name).stat().st_size, 10000)

    def test_figure_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plot.png"
            table = pd.read_csv(REPORTS / "footprint_comparison.csv")
            fig = chart(table, path)
            for ax, (pre, _) in zip(fig.axes, PAIRS):
                for method, container in zip(SPECTRAL, ax.containers):
                    frame = table[
                        (table.pre == int(pre)) & (table.method == method)
                    ].set_index("support")
                    support = [t.get_text() for t in ax.get_yticklabels()]
                    np.testing.assert_allclose(
                        container.lines[0].get_xdata(orig=False), frame.loc[support, "rho"]
                    )
            fig = plot(pd.read_csv(REPORTS / "scores.csv"), path)
            counts = sites().category.value_counts()
            for role, mark in zip(ROLES, fig.axes[0].collections):
                self.assertEqual(len(mark.get_offsets()), counts[role])
                self.assertIn(f"({counts[role]})", mark.get_label())
            summary = pd.read_csv(REPORTS / "role_centering_sensitivity.csv")
            for ax, scheme in zip(fig.axes[1:], ["four", "five"]):
                result = summary[
                    (summary.scheme == scheme) & (summary.support == "35 m")
                ]
                self.assertEqual(result.group_n.sum(), 33)
                self.assertIn(f"{result.centered_rank_r.iloc[0]:.3f}", ax.get_title())
