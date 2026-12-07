import unittest
import numpy as np
from scipy.optimize import curve_fit
from src.scale_transfer.benchmark_reproduction import power_fit, read_workbook, SOURCE
from src.scale_transfer.inventory import solar_class, design_summary, PREDICTORS
import pandas as pd


class BenchmarkTests(unittest.TestCase):
    def test_known_power_law_and_units(self):
        x=np.array([120,360,600,840,1080,2760.])
        for b in [-.3,0.,.17]:
            y=.08*x**b
            f=power_fit(x,y); g=power_fit(x,y*10)
            np.testing.assert_allclose([f['k'],f['beta']],[.08,b],atol=1e-8)
            np.testing.assert_allclose([g['k'],g['beta']],[.8,b],atol=1e-8)

    def test_negative_values_retained(self):
        x=np.array([210.,420,840,1680,2520]);y=np.array([-.1,.1,.2,.25,.3])
        f=power_fit(x,y)
        self.assertEqual(len(f['fitted']),5)
        independent,_=curve_fit(lambda s,a,b:a*(s/840)**b,x,y,p0=[.2,.4],maxfev=10000)
        np.testing.assert_allclose([f['amplitude_at_840'],f['beta']],independent,rtol=1e-4)
        z=power_fit(x,-np.ones(5))
        self.assertTrue(np.isnan(z['beta']));self.assertEqual(z['k'],0)

    def test_invalid_support_fails(self):
        for x,y in [([1,1,2],[1,2,3]),([0,1,2],[1,2,3]),([1,2,3],[1,np.nan,3])]:
            with self.assertRaises(ValueError):power_fit(x,y)

    def test_workbook_header_identity(self):
        d=read_workbook(SOURCE/'ScaleeffectofCE_data_sharing_J.Wang.xlsx')
        a=d[(d.city=='Sacramento')&(d.excel_row==2)].iloc[0]
        b=d[(d.city=='Baltimore')&(d.excel_row==2)].iloc[0]
        self.assertAlmostEqual(a.Wind,1.7832533333333334)
        self.assertAlmostEqual(b.Wind,1.90328)
        self.assertGreater(a.Humidity,40);self.assertGreater(b.Humidity,60)
        self.assertEqual(len(d[d.city.isin(['Sacramento','Baltimore'])]),240)

    def test_time_bin_boundaries(self):
        self.assertEqual([solar_class(v) for v in [8.99,9,11.99,12,13.99,14,17.99,18]],
            ['outside_09_18','morning','morning','midday','midday','afternoon','afternoon','outside_09_18'])

    def test_rank_detects_redundancy(self):
        rng=np.random.default_rng(21);d=pd.DataFrame(rng.normal(size=(200,7)),columns=PREDICTORS)
        self.assertEqual(design_summary(d)[0],8)
        d['bare_fraction']=1-d.canopy_fraction-d.impervious_fraction
        self.assertEqual(design_summary(d)[0],7)


if __name__=='__main__':unittest.main()
