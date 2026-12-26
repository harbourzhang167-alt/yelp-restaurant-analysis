"""Synthetic tests. No Yelp data required."""
import unittest
import numpy as np
import pandas as pd
from calibration import train_mask,apply_map,learn_map,recalibrate,calibration_pool,reliability
from backtest import matrix,selection,at_origin
from panel import END


class ForecastTests(unittest.TestCase):
    def test_disjoint_time_and_group(self):
        years=np.repeat([2016,2017,2018,2019],5)
        folds=np.tile(np.arange(5),4)
        train=train_mask(years,folds,2018,2017,[2,3])
        np.testing.assert_array_equal(np.flatnonzero(train),[5,6,9])

    def test_future_labels_cannot_affect_calibration(self):
        rng=np.random.default_rng(2026)
        years=np.repeat(np.arange(2010,2017),100)
        groups=np.tile(np.arange(5),140)
        x=rng.normal(size=(len(years),2))
        y=(x[:,0]+rng.normal(size=len(years))>0).astype(float)
        other=y.copy()
        use=(groups==2)|(years>2015)
        other[use]=1-other[use]
        for truth in (y,other):
            p=calibration_pool(x,truth,years,groups,2015,2010)
            if truth is y:
                ref=p[2]
            else:
                np.testing.assert_allclose(p[2],ref)

    def test_probability_mapping(self):
        p=np.repeat([.1,.3,.6,.8],10)
        y=np.concatenate([np.arange(10)<k for k in (1,3,6,8)]).astype(float)
        a,b=learn_map(p,y)
        np.testing.assert_allclose(apply_map(p,a,b),p,atol=1e-8)
        with self.assertRaises(ValueError):
            learn_map(p,np.zeros(len(y)))

    def test_calendar_map_uses_only_two_years(self):
        s=np.repeat([.2,.4,.6,.8],5)
        y=np.concatenate([np.arange(5)<k for k in [1,2,3,4]]).astype(float)
        pool={yr:[(s,y)]*5 for yr in (2018,2019)}
        result,audit=recalibrate(pool,np.arange(1,6)/6,np.arange(5),2020)
        self.assertEqual(len(audit),5)
        np.testing.assert_allclose(result,np.arange(1,6)/6,atol=1e-8)

    def test_no_future_status(self):
        for k in ("is_open","business_stars","r_later","gap_c","gap_t_days","c_next","back","silent"):
            with self.assertRaises(ValueError):
                matrix(pd.DataFrame({k:[1.]}),"silent",[k])
        with self.assertRaises(ValueError):
            matrix(pd.DataFrame({"r_later":[1.]}),"back",["r_later"])

    def test_tied_scores(self):
        y=np.array([1,0,1,0,0],float)
        self.assertEqual(selection(y,np.array([4,3,3,3,0]),.4)["selected"],2)
        self.assertAlmostEqual(selection(y,np.array([4,3,3,3,0]),.4)["hits"],1+1/3)

    def test_unobserved_outcomes(self):
        frame=pd.DataFrame(dict(target_year=[END-1,END,END+1],business_id=["a","b","c"],
            silent=[1.,1.,np.nan],back=[0.,np.nan,np.nan],store_fold=[0,1,2],city_fold=[0,1,2]))
        for target,name in [("back","b"),("silent","c")]:
            h,f=at_origin(frame,target)
            self.assertEqual(list(f.business_id),[name])
            self.assertTrue(h.outcome.le(END).all())

    def test_bins_keep_endpoints(self):
        cells=reliability(np.array([0,0,1,1]),np.array([0.,.1,.95,1.]))
        self.assertEqual(sum(r["n"] for r in cells),4)
        self.assertEqual(cells[-1]["bin"],9)


if __name__=="__main__":
    unittest.main()
