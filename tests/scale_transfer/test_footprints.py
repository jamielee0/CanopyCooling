import unittest
import numpy as np
import pandas as pd
from src.scale_transfer.footprint_checks import area_mapping,common_support,block_sum,FACTORS
from src.scale_transfer.footprint_candidate import candidate_support


def cells(x,y,crs='EPSG:32612'):
    return pd.DataFrame(dict(native_x=x,native_y=y,native_crs=[crs]*len(x)))


class FootprintTests(unittest.TestCase):
    def test_aligned_area_and_pooling(self):
        m,meta=area_mapping(cells([35,105],[35,35]),32612)
        np.testing.assert_allclose(np.asarray(m.sum(axis=0)).ravel(),[4900,4900])
        self.assertEqual(m.nnz,2)
        sums=np.asarray(m@np.array([300.,310.])).reshape(meta['shape'])
        den=np.asarray(m@np.ones(2)).reshape(meta['shape'])
        pooled=block_sum(sums,3)/np.where(block_sum(den,3)>0,block_sum(den,3),1)
        self.assertEqual(pooled[0,0],305.)

    def test_offset_cell_splits_without_interpolation(self):
        m,_=area_mapping(cells([70],[70]),32612)
        np.testing.assert_allclose(m.data,[1225]*4)
        self.assertEqual(float(m.sum()),4900)

    def test_projected_cell_area_conserved(self):
        m,meta=area_mapping(cells([230035,230105],[3750035,3750035],'EPSG:32617'),32616)
        self.assertLess(meta['maximum_area_conservation_error_m2'],.001)
        self.assertLess(meta['projection_edge_density_relative_error'],1e-7)
        self.assertGreater(float(m.sum()),9700)

    def test_duplicate_footprints_rejected(self):
        with self.assertRaises(AssertionError):area_mapping(cells([35,35],[35,35]),32612)

    def test_complete_support_conserves_every_scale(self):
        a=np.full((72,72),4900.)
        mask,history=common_support(a)
        self.assertTrue(mask.all());self.assertEqual(len(history),1)
        self.assertEqual([int((block_sum(a,int(k))>0).sum()) for k in FACTORS],[5184,576,144,36,9,4])
        for k in FACTORS:self.assertEqual(block_sum(a,int(k)).sum(),a.sum())

    def test_literal_rule_propagates_holes_and_is_idempotent(self):
        a=np.full((72,72),4900.);a[20,20]=0
        mask,history=common_support(a)
        self.assertFalse(mask.any())
        self.assertGreater(len(history),1)
        again,_=common_support(a*mask);np.testing.assert_array_equal(mask,again)
        retained=[r['retained_70m_units'] for r in history]
        self.assertTrue(all(b<=a for a,b in zip(retained,retained[1:])))

    def test_exact_90_boundary(self):
        a=np.full((72,72),4410.)
        mask,_=common_support(a);self.assertTrue(mask.all())
        mask,_=common_support(a-.01);self.assertFalse(mask.any())

    def test_candidate_distinguishes_fixed_exclusions_from_missing_data(self):
        ref=np.full((72,72),4900.);ref[20,20]=0
        mask,_=candidate_support(ref,ref)
        self.assertEqual(mask.sum(),72*72-1)
        area=ref.copy();area[30,30]=0
        mask,_=candidate_support(area,ref)
        self.assertFalse(mask.any())


if __name__=='__main__':unittest.main()
