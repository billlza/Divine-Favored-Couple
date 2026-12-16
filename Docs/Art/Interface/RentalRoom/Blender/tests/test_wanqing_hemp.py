"""Numerical checks for the three distinct plain-weave cuts, without Blender."""

import unittest
from dataclasses import replace

import numpy as np
from wanqing_hemp import CUTS, swatch


class HempTests(unittest.TestCase):
    def test_every_map_is_periodic_across_both_seams(self):
        u = np.arange(61, dtype=float)[None, :] / 64
        v = np.arange(43, dtype=float)[:, None] / 64
        for name, cut in CUTS.items():
            base = swatch(cut, u, v)
            for du, dv in ((1, 0), (0, -1)):
                other = swatch(cut, u + du, v + dv)
                for channel, shifted in zip(base, other, strict=True):
                    np.testing.assert_allclose(channel, shifted, atol=2.e-6, rtol=0, err_msg=name)

    def test_distinct_weaves_with_darker_smoother_wet_regions(self):
        t = (np.arange(448) + .5) / 448
        relief = []
        for name, cut in CUTS.items():
            colour, height, rough = swatch(cut, t[None, :], t[:, None])
            self.assertTrue(np.all((colour > 0) & (colour < 1)), name)
            self.assertTrue(np.all((rough > 0) & (rough < 1)), name)
            self.assertGreater(np.std(height), .06, name)
            for older in relief:
                self.assertLess(abs(np.corrcoef(older.ravel(), height.ravel())[0, 1]), .25, name)
            relief.append(height)
            wet, dry = np.percentile(rough, [10, 90])
            self.assertGreater(dry - wet, .14, name)
            self.assertLess(colour[rough < wet].mean(), colour[rough > dry].mean() * .90, name)

    def test_soaking_a_piece_lowers_the_same_ridges_in_all_three_maps(self):
        # Keep seed, weave and wear constant. Only the absorbed rain changes.
        t = (np.arange(192) + .5) / 192
        for name, cut in CUTS.items():
            cloth = (t[None, :], t[:, None])
            dye, height, roughness = swatch(cut, *cloth)
            dry, lifted, matte = swatch(replace(cut, saturation=0.), *cloth)
            soaked = matte - roughness > .19
            self.assertGreater(soaked.mean(), .12, name)
            self.assertTrue(np.all(dye[soaked] < dry[soaked]), name)
            self.assertTrue(np.all(height[soaked] < lifted[soaked] - .04), name)
            self.assertTrue(np.all(roughness <= matte), name)

    def test_incomplete_weave_is_rejected(self):
        for count in (0, -4, 13):
            with self.assertRaises(ValueError):
                swatch(replace(CUTS["RainHemp"], threads=(count, 180)), np.zeros((1, 1)), np.zeros((1, 1)))
