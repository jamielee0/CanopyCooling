import unittest
import numpy as np
from src.scale_transfer.alignment_check import shoreline_scores


class AlignmentTests(unittest.TestCase):
    def test_known_one_pixel_direction(self):
        water=np.zeros((80,80),bool);water[20:50,20:55]=True
        temp=np.where(water,290.,310.)
        score,n=shoreline_scores(temp,water)
        self.assertEqual(np.unravel_index(np.nanargmax(score),score.shape),(1,1))
        score_shifted,n_shifted=shoreline_scores(np.roll(temp,1,axis=1),water)
        self.assertEqual(np.unravel_index(np.nanargmax(score_shifted),score.shape),(1,2))
        self.assertEqual(n,n_shifted)

    def test_missing_values_use_shared_edge_samples(self):
        water=np.zeros((80,80),bool);water[20:50,20:55]=True
        temp=np.where(water,290.,310.)
        score,n=shoreline_scores(temp,water)
        temp[20:25,19:23]=np.nan
        missing,n_missing=shoreline_scores(temp,water)
        self.assertLess(n_missing,n)
        self.assertTrue(np.isfinite(missing).all())
        flat,_=shoreline_scores(np.ones((80,80))*300,water)
        np.testing.assert_array_equal(flat,np.zeros((3,3)))


if __name__=='__main__':unittest.main()
