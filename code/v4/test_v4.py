"""Data-free regression tests for the V4 time boundaries."""
import unittest
import numpy as np
import pandas as pd
from activity import FIRST
from allocation import allocate,SCHEDULES
from persistence import labels,at_return,train_index
from states import classify
from stress import shift
from landmarks import known_signals,quota_weights


class TestV4(unittest.TestCase):
    def test_return_month_is_not_a_followup_block(self):
        a=np.zeros((4,24),int)
        a[0,[0,1,3]]=1
        a[1,[0,1,4]]=1
        a[2,[11,12,23]]=1
        a[3,12:]=1
        r,m,t,l=labels(a)
        np.testing.assert_array_equal(r,[1,1,1,0])
        np.testing.assert_array_equal(m,[1,1,12,0])
        np.testing.assert_array_equal(t,[0,1,1,0])
        np.testing.assert_array_equal(l,[0,0,1,0])

    def test_first_review_precedes_busiest_month(self):
        a=np.zeros((1,24))
        a[0,[2,5,6]]=[1,20,4]
        self.assertEqual(labels(a)[1].item(),3)
        self.assertTrue(labels(a)[2].item())

    def test_partial_followup_rejected(self):
        with self.assertRaises(ValueError):
            labels(np.ones((3,23)))

    def test_return_features_stop_at_first_month(self):
        streams={k:np.ones((2,12)) for k in "rct"}
        delay=np.array([3,6])
        before=at_return(streams,delay)
        for v in streams.values():
            v[0,3:]=99
            v[1,6:]=88
        np.testing.assert_array_equal(before,at_return(streams,delay))
        with self.assertRaises(ValueError):
            at_return(streams,np.array([0,6]))

    def test_forecast_excludes_last_unfinished_gap_and_entire_group(self):
        y=np.array([2015,2016,2017,2017,2018,2019])
        f=np.array([1,2,1,3,2,3])
        m=train_index(y,f,2019,1,2)
        np.testing.assert_array_equal(np.flatnonzero(m),[1,3])

    def test_no_repeat_or_refund(self):
        a=np.array([[.9,np.nan,np.nan,np.nan],[.7,.85,.81,.8],
                    [.6,.90,.95,.9],[.3,.20,.20,.1]])
        np.testing.assert_array_equal(allocate(a,3,SCHEDULES["march"]),[0,3,3,-1])
        np.testing.assert_array_equal(allocate(a,4,SCHEDULES["quarterly"]),[0,6,3,9])

    def test_unfilled_quota(self):
        a=np.array([[.8,np.nan,np.nan,np.nan],[.3,.2,.11,.1]])
        np.testing.assert_array_equal(allocate(a,2,SCHEDULES["june_only"]),[-1,6])

    def test_all_four_transitions(self):
        np.testing.assert_array_equal(classify(np.array([1,0,0,1]),np.array([0,1,0,1]),
                                               np.array([1,1,0,0])),[0,1,2,3])

    def test_only_observed_months_enter_alert(self):
        d=pd.DataFrame({"outcome":[2019],"latest_before":[17000]})
        data={k:(np.zeros((1,204)),np.full((1,204),-1)) for k in "ct"}
        j=(2019-FIRST)*12
        def features():
            return known_signals(d,np.array([0]),np.array([j]),data,3,"silent")
        x,days=features()
        data["c"][0][0,j+3]=2
        data["c"][1][0,j+3]=np.datetime64("2019-04-01","D").astype(int)
        np.testing.assert_array_equal(features()[0],x)
        np.testing.assert_array_equal(features()[1],days)

    def test_shift_preserves_rank(self):
        p=np.array([.81,.65,.08,.3])
        q=shift(p,.33)
        self.assertAlmostEqual(q.mean(),.33)
        np.testing.assert_array_equal(np.argsort(p),np.argsort(q))

    def test_equal_boundary_weight(self):
        np.testing.assert_allclose(quota_weights(np.array([3.,2.,2.,1.]),2),[1,.5,.5,0])


if __name__=="__main__":
    unittest.main()
