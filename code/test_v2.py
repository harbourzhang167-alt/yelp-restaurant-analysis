"""Fast regression tests. No private files or network required."""
import unittest
import numpy as np
import pandas as pd
from economics import threshold, profits
from spatial import neighbors
from mapkit import Projector
from v2 import contrast, city_key, groups
from regression import fit_apply, metric


class Methods(unittest.TestCase):
    def test_longitude_and_colocated_stores(self):
        # At 60 degrees latitude, 0.017 degrees longitude is less than 1 km.
        points=pd.DataFrame({"latitude":[60.,60.,60.,60.],"longitude":[0.,0.,.017,.10]})
        count,_,same = neighbors(points,np.array(["A","B","A","B"]))
        np.testing.assert_array_equal(count,[[1,2,2],[1,2,2],[0,2,2],[0,0,0]])
        np.testing.assert_array_equal(same,[1,0,1,0])

    def test_projection_contains_all_corners(self):
        proj = Projector.from_bounds((5,40,505,405),[-125,-114],[32,42])
        for lon in [-125,-114]:
            for lat in [32,42]:
                x,y=proj(lon,lat)
                self.assertTrue(5<=x<=505 and 40<=y<=405)

    def test_unknown_is_separate(self):
        f=pd.DataFrame({"is_open":[1,1,0,0,1],"is_delivery":[1,1,0,0,np.nan]})
        row=contrast(f,"is_delivery",np.random.default_rng(0))
        self.assertEqual((row["n_unknown"],row["n_false"],row["diff"]),(1,2,-1))

    def test_cities_and_ties(self):
        f=pd.DataFrame({"city":["St. Louis","Saint Louis ","St Louis"],"state":["MO","MO","IL"]})
        self.assertEqual(city_key(f).nunique(),2)
        labels=groups(pd.Series([1,1,1,1,2,3,4,4]),2)
        self.assertEqual(labels.iloc[:4].nunique(),1)

    def test_exact_threshold(self):
        for span in [39.,55.]:
            t=pd.DataFrame({"M":np.linspace(39,span,10),"V":np.linspace(20,90,10),"t":[2.]*10})
            k=threshold(t,1800)
            p=profits(t,1800,k=k)
            self.assertAlmostEqual(p[-1],p[0],places=5)
            more=profits(t,1800,k=k+.1)
            self.assertLess(more[-1],more[0])

    def test_training_only_and_tied_auc(self):
        x=np.array([[1.],[2.],[3.],[np.nan],[5.]])
        y=np.array([0,0,1,0,1])
        a=fit_apply(x,y,np.array([[np.nan]]))
        b=fit_apply(x,y,np.array([[2.75],[1.e10]]))
        self.assertAlmostEqual(a[0],b[0])
        self.assertEqual(metric(y,np.full(len(y),.4))["AUC"],.5)


if __name__=="__main__":
    unittest.main()
