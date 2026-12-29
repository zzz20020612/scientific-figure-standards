import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import warnings
from PIL import Image
from types import SimpleNamespace
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.text import Text
from scripts.figure_style import apply_house_style, hide_text_preserve_layout, localized, save_figure
from scripts.map_style import lonlat_mesh, raster_lonlat_edges, save_map


class FigureHelperTests(unittest.TestCase):
    def test_pixel_centers(self):
        x, y = lonlat_mesh((0, 0, 4, 2), 2, 2)
        np.testing.assert_array_equal(x, [[1, 3], [1, 3]])
        np.testing.assert_array_equal(y, [[1.5, 1.5], [.5, .5]])

    def test_affine_edges(self):
        meta = dict(crs=SimpleNamespace(to_epsg=lambda: 4326),
                    transform=SimpleNamespace(a=2, b=0, c=0, d=0, e=-1, f=2),
                    height=2, width=2)
        x, y = raster_lonlat_edges(meta)
        np.testing.assert_array_equal(x, [0, 2, 4])
        np.testing.assert_array_equal(y, [2, 1, 0])
        with self.assertRaises(ValueError):
            raster_lonlat_edges(dict(meta, crs=None))
        with self.assertRaises(ValueError):
            raster_lonlat_edges(dict(meta, crs=SimpleNamespace(to_epsg=lambda: 3857)))
        meta['transform'].b = 1
        with self.assertRaises(ValueError):
            raster_lonlat_edges(meta)

    def test_labels(self):
        self.assertEqual(localized("zh", "Observed", "实测值"), "实测值")
        self.assertEqual(localized("en", "Observed", "实测值"), "Observed")
        with self.assertRaises(ValueError):
            localized("unknown", "a", "b")

    def test_both_versions(self):
        with TemporaryDirectory() as directory:
            for save in (save_figure, save_map):
                fig, ax = plt.subplots(figsize=(3, 2))
                self.addCleanup(plt.close, fig)
                ax.plot([1, 3], [0, 2])
                label = ax.set_ylabel("TN", color="navy", alpha=0.7)
                base = Path(directory) / save.__name__
                paths = save(fig, base, version="both", formats=iter(["png"]), dpi=80)
                self.assertEqual(paths, [base.with_name(base.name + s)
                                         for s in ("_with_text.png", "_no_text.png")])
                with Image.open(paths[0]) as first, Image.open(paths[1]) as second:
                    self.assertEqual(first.size, second.size)
                    self.assertFalse(np.array_equal(np.array(first), np.array(second)))
                self.assertEqual(label.get_alpha(), 0.7)
                self.assertEqual(label.get_color(), "navy")
                with self.assertRaises(ValueError):
                    save(fig, base, version="typo")

    def test_reject_latin_only_override(self):
        with matplotlib.rc_context(), self.assertRaises(RuntimeError):
            apply_house_style(language="zh", chinese_font="DejaVu Sans")

    def test_chinese_render(self):
        with matplotlib.rc_context(), warnings.catch_warnings():
            try:
                apply_house_style(language="zh")
            except RuntimeError as exc:
                self.skipTest(str(exc))
            warnings.filterwarnings("error", message="Glyph .*")
            fig, ax = plt.subplots()
            self.addCleanup(plt.close, fig)
            ax.set_ylabel("总氮浓度（mg/L）")
            ax.set_xlabel("实测值 TN")
            fig.canvas.draw()

    def test_no_text_preserves_layout(self):
        fig, ax = plt.subplots()
        ax.plot([1, 2], [1e7, 2e7], label="Line")
        old = ax.legend(title="First", loc="upper left")
        ax.add_artist(old)
        ax.legend(title="Second", loc="lower right")
        ax.set_title("Panel", loc="left")
        ax.set_ylabel("Value")
        fig.legend(["Line"], loc="upper center")
        fig.canvas.draw()
        before = fig.get_tightbbox(fig.canvas.get_renderer()).bounds
        hide_text_preserve_layout(fig)
        self.assertTrue(all(t.get_alpha() == 0 for t in fig.findobj(match=Text)))
        self.assertEqual(ax.get_ylabel(), "Value")
        self.assertTrue(ax.lines[0].get_visible())
        fig.canvas.draw()
        np.testing.assert_allclose(fig.get_tightbbox(fig.canvas.get_renderer()).bounds, before)
        plt.close(fig)


if __name__ == "__main__":
    unittest.main()
