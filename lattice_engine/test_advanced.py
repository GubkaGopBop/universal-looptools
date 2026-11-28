# SPDX-License-Identifier: GPL-3.0-or-later
import unittest
import numpy as np
from test_transform import apply,coords,g,t
from llt_numeric import guide as gu, intersections as it

class GuideTests(unittest.TestCase):
    def test_ordered_chain(self):
        p=np.array([[0,0,0],[2,0,0],[1,0,0]])
        np.testing.assert_array_equal(gu.ordered_chain(p,[(2,1),(0,2)]),p[[0,2,1]])
    def test_branched_closed_disconnected_guides(self):
        p=np.zeros((4,3))
        for edges in [[(0,1),(0,2),(0,3)],[(0,1),(1,2),(2,3),(3,0)],[(0,1),(2,3)]]:
            with self.assertRaises(g.ToolError):gu.ordered_chain(p,edges)
    def test_even(self):
        p=coords((5,1,1)); guide=[[0,0,0],[2,0,0],[2,2,0]]
        np.testing.assert_allclose(gu.stretch(p,guide),[[0,0,0],[1,0,0],[2,0,0],[2,1,0],[2,2,0]])
    def test_spread(self):
        p=[[0,0,0],[1,0,0],[4,0,0]]
        np.testing.assert_allclose(gu.stretch(p,[[0,0,0],[0,8,0]],'SPREAD'),[[0,0,0],[0,2,0],[0,8,0]])
    def test_project(self):
        p=[[0,2,0],[2,3,0],[1,1,0],[4,1,0]]
        np.testing.assert_allclose(gu.stretch(p,[[0,0,0],[4,0,0]],'PROJECT'),[[0,0,0],[2,0,0],[2,0,0],[4,0,0]])
    def test_reverse(self):
        p=coords((5,1,1)); path=[[4,1,0],[0,1,0]]
        np.testing.assert_allclose(gu.stretch(p,path,reverse=True),p[::-1]+[0,1,0])
    def test_duplicate_and_zero_guide(self):
        p=coords((5,1,1)); q=gu.stretch(p,[[0,1,0],[0,1,0],[4,1,0]])
        np.testing.assert_allclose(q,p+[0,1,0]);
        with self.assertRaises(g.ToolError):gu.stretch(p,[[0,1,0],[0,1,0]])
    def test_scale_and_locks(self):
        p=coords((5,1,1)); d=(5,1,1); m=np.diag([2.,1.,-3.]); path=[[0,0,0],[1,0,0],[1,2,0]]
        q,_,_=apply(d,p,m,tool='GSTRETCH',axis='U',guide=path,protection='OFF')
        np.testing.assert_allclose(q@m.T,[[0,0,0],[1,0,0],[2,0,0],[2,1,0],[2,2,0]],atol=1e-12)
        q,_,_=apply(d,p,m,tool='GSTRETCH',axis='U',guide=path,protection='OFF',locks=(False,True,False),influence=50)
        np.testing.assert_allclose(q[:,1],p[:,1]);np.testing.assert_allclose(q[:,0],(p[:,0]+[0,.5,1,1,1])/2)
    def test_reject_multi_and_closed_selection(self):
        for d in [(3,2,1),(2,2,1)]:
            with self.assertRaises(g.ToolError):apply(d,coords(d),np.eye(3),tool='GSTRETCH',axis='U',guide=[[0,0,0],[1,1,0]])
        with self.assertRaises(g.ToolError):apply((2,2,1),coords((2,2,1)),np.eye(3),tool='GSTRETCH',guide=[[0,0,0],[1,1,0]])
    def test_two_points_and_unselected_preserved(self):
        d=(3,2,1); p=coords(d)
        q,up,_=apply(d,p,np.eye(3),tool='GSTRETCH',axis='U',sel=[0,1],guide=[[0,0,1],[1,0,1]],protection='OFF')
        self.assertEqual(set(up),{0,1});np.testing.assert_array_equal(q[2:],p[2:])

class BoundaryTests(unittest.TestCase):
    def test_triangles_count(self):
        self.assertEqual(len(it.triangles((3,4,1))),12)
        self.assertEqual(len(it.triangles((2,2,2))),12)
        self.assertEqual(len(it.triangles((1,1,5))),0)
    def test_coplanar(self):
        a=np.array([[0,0,0],[2,0,0],[0,2,0]])
        self.assertTrue(it.overlap(a,a+[.2,.2,0]));self.assertFalse(it.overlap(a,a+[2,2,0]));self.assertFalse(it.overlap(a,a+[0,0,.1]))
    def test_noncoplanar(self):
        a=[[0,0,0],[2,0,0],[0,2,0]]; b=[[.5,.5,-1],[.5,.5,1],[.5,1,0]]
        self.assertTrue(it.overlap(a,b));self.assertFalse(it.overlap(a,np.asarray(b)+[3,0,0]))
    def test_new_contact_and_existing(self):
        d=(5,2,1); p=coords(d); up={4:(.2,.2,0),9:(.2,.8,0)}
        n,ok=it.new_intersections(d,p,up);self.assertGreater(n,0);self.assertTrue(ok)
        for i,v in up.items():p[i]=v
        self.assertEqual(it.new_intersections(d,p,up),(0,True))
    def test_translation_no_contact(self):
        d=(4,4,4); p=coords(d); self.assertEqual(it.new_intersections(d,p,{i:tuple(v+2) for i,v in enumerate(p)}),(0,True))
    def test_budget(self):
        d=(5,5,5); p=coords(d);self.assertFalse(it.new_intersections(d,p,{0:(0.,0.,.1)},budget=0)[1])
    def test_deep_modes(self):
        d=(5,2,1); p=coords(d); opts=dict(tool='GSTRETCH',axis='U',sel=[0,1,2,3,4],guide=[[0,0,0],[4,0,0],[0,1.5,0]])
        _,up,w=apply(d,p,np.eye(3),protection='WARN_DEEP',**opts)
        self.assertTrue(up); self.assertTrue(any('Boundary check' in msg for msg in w),w)
        with self.assertRaises(g.ToolError):apply(d,p,np.eye(3),protection='BLOCK_DEEP',**opts)
        _,base,_=apply(d,p,np.eye(3),protection='OFF',**opts); self.assertEqual(base,up)

if __name__=='__main__':unittest.main()
