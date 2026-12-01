"""Physical-signal, legacy-regression and scoring checks; no model fitting."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import f0_compare as app
import f0_methods as methods
import f0_project as core


class PitchComparisonTests(unittest.TestCase):
    def test_harmonic_signal_recovers_known_period(self):
        # A harmonic-rich source, unlike a sinusoid with no harmonic comb.
        for fs in (16000, 44100):
            for f0 in (125., 200.):
                t = np.arange(round(.025*fs))/fs
                x = sum(np.sin(2*np.pi*f0*k*t)/k for k in range(1, 9))
                for method in methods.METHODS:
                    with self.subTest(fs=fs, f0=f0, method=method):
                        estimated = methods.frame_curve(x, fs, method)['f0']
                        self.assertLess(abs(estimated-f0)/f0, .025)

    def test_diagnostic_agrees_with_candidate_extraction(self):
        rng = np.random.default_rng(23)
        for fs in (16000, 44100):
            n = round(.025*fs)
            x = rng.normal(size=n)
            for method in methods.METHODS:
                for settings in methods.candidate_grid(method):
                    with self.subTest(fs=fs, method=method, settings=settings):
                        curve = methods.frame_curve(x, fs, method, settings)
                        z = methods.extract(x, fs, method, settings=settings)
                        self.assertAlmostEqual(curve['f0'], z['f'][0], places=8)

    def test_acf_and_amdf_preserve_original_candidates(self):
        fs = 16000
        rng = np.random.default_rng(7)
        t = np.arange(2000)/fs
        x = np.sin(2*np.pi*190*t) + .05*rng.normal(size=len(t))
        for method in ('acf', 'amdf'):
            old = core.frame_features(x, fs, 25, 10, method)
            new = methods.extract(x, fs, method)
            for key in ('t','f','s','e'):
                np.testing.assert_array_equal(old[key], new[key])

    def test_amdf_and_cepstrum_scale_invariance(self):
        fs = 16000
        t = np.arange(400)/fs
        x = sum(np.sin(2*np.pi*125*k*t)/k for k in range(1,9))
        for method in ('amdf', 'cepstrum'):
            a = methods.frame_curve(x, fs, method)
            b = methods.frame_curve(x*.05, fs, method)
            self.assertAlmostEqual(a['f0'], b['f0'], places=5)

    def test_zero_signal_does_not_become_voiced(self):
        fitted = dict(coefficients=[0.,0.,10.], feature_mean=[0.,0.],
                      feature_std=[1.,1.], probability_threshold=.5)
        for method in methods.METHODS:
            z = methods.extract(np.zeros(2000),16000,method)
            for postprocess in (False,True):
                f, p = app.predict(z,fitted,app.BASE,postprocess)
                self.assertTrue(np.isnan(f).all())
                self.assertTrue((p==0).all())

    def test_candidates_respect_frequency_bounds(self):
        rng = np.random.default_rng(4)
        for method in methods.METHODS:
            for settings in methods.candidate_grid(method):
                z = methods.extract(rng.normal(size=4410),44100,method,settings=settings)
                self.assertTrue(np.all((z['f']>=70)&(z['f']<=400)))

    def test_summary_uses_finite_frames_and_population_std(self):
        result = app.summary(np.array([100.,np.nan,120.,110.]))
        self.assertEqual(result['F0num'],3)
        self.assertEqual(result['F0mean'],110.)
        self.assertAlmostEqual(result['F0std'],np.sqrt(200/3))

    def test_three_component_mape(self):
        r = app.compare_summary(dict(F0mean=110.,F0std=18.,F0num=95),
                                dict(F0mean=100.,F0std=20.,F0num=100))
        self.assertEqual(r['ape_percent'],dict(F0mean=10.,F0std=10.,F0num=5.))
        self.assertAlmostEqual(r['average_mape_percent'],25/3)
        empty = app.compare_summary(app.summary(np.array([np.nan])),r['reference'])
        self.assertIsNone(empty['average_mape_percent'])


if __name__ == '__main__':
    unittest.main()
