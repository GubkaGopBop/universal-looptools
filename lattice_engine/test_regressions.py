# SPDX-License-Identifier: GPL-3.0-or-later
"""Additional regressions for 2.2. Run python -m unittest test_regressions."""
import unittest
import numpy as np
from test_transform import apply, coords, g, t
from llt_numeric import safety as s

class RegressionTests(unittest.TestCase):
    def test_distant_sections(self):
        d=(5,5,2); p=coords(d); p[25:,2]=1e20
        q,_,_=apply(d,p,np.diag([2.,1.,3.]),plane='Z',radius=2.)
        for start in (0,25):
            ids=[start+i for i in range(25) if i%5 in (0,4) or i//5 in (0,4)]
            ring=q[ids,:2]*[2,1]
            np.testing.assert_allclose(np.linalg.norm(ring-ring.mean(axis=0),axis=1),2.)
        np.testing.assert_array_equal(q[:,2],p[:,2])
    def test_tiny_section_next_to_large(self):
        d=(5,5,2); p=coords(d); p[25:,:2]*=1e15
        q,_,_=apply(d,p,np.eye(3),plane='Z')
        for start in (0,25):
            ids=[start+i for i in range(25) if i%5 in (0,4) or i//5 in (0,4)]
            ring=q[ids,:2]; radii=np.linalg.norm(ring-ring.mean(axis=0),axis=1)
            np.testing.assert_allclose(radii,radii[0],rtol=1e-12)
    def test_flatten_distant_groups(self):
        d=(3,3,2); p=coords(d); p[9:,0]+=1e20; p[4,2]=.3
        q,_,_=apply(d,p,np.eye(3),tool='FLATTEN',plane='Z',group='W')
        np.testing.assert_allclose(q[:9,2],.3/9)
    def test_distant_rows(self):
        d=(5,2,1); p=coords(d); p[5:,1]=1e20; p[1,0]=.1; p[6,0]=.1
        q,_,_=apply(d,p,np.diag([2.,1.,3.]),tool='SPACE',axis='U')
        np.testing.assert_allclose(q[:,0],np.tile(np.arange(5),2))
        np.testing.assert_array_equal(q[:,1],p[:,1])
    def test_extreme_gap_coordinates(self):
        d=(5,1,1); p=coords(d); p[1:4,0]=1e20
        q,_,_=apply(d,p,np.eye(3),tool='BRIDGE',axis='U',sel=[0,4])
        np.testing.assert_allclose(q,coords(d))
    def test_distant_bridge_rows(self):
        d=(5,2,1); p=coords(d); p[5:,1]=1e20; p[[1,2,3,6,7,8],0]=1e20
        q,_,_=apply(d,p,np.diag([2.,1.,3.]),tool='BRIDGE',axis='U',sel=[0,4,5,9])
        np.testing.assert_allclose(q[:,0],np.tile(np.arange(5),2))
        np.testing.assert_array_equal(q[:,1],p[:,1])
    def test_incomplete_border(self):
        d=(5,5,1); p=coords(d); ids=[i for i in range(25) if i!=0]
        with self.assertRaisesRegex(g.ToolError,'Incomplete'):
            apply(d,p,np.eye(3),sel=ids,plane='Z')
        _,up,_=apply(d,p,np.eye(3),sel=ids,plane='Z',strict_perimeter=False)
        self.assertTrue(up); self.assertNotIn(0,up)
    def test_strict_groups(self):
        d=(3,3,2); p=coords(d); sel=list(range(9))+[9,10]
        _,up,w=apply(d,p,np.eye(3),sel=sel,plane='Z'); self.assertTrue(up); self.assertTrue(w)
        with self.assertRaises(g.ToolError): apply(d,p,np.eye(3),sel=sel,plane='Z',strict_groups=True)
    def test_outside_interpolation(self):
        d=(3,3,3); p=coords(d); updates={12:(-3.,1.,1.)}
        r=s.outside_updates(d,p,updates); self.assertEqual(set(r),{13}); np.testing.assert_allclose(r[13],[.5,1,1])
    def test_outside_integration(self):
        d=(5,5,5); p=coords(d); ids=[i for i,x in enumerate(p) if any(v in (0,4) for v in x)]
        up,_=t.calculate(d,p,ids,True,'CIRCLE',np.diag([2.,1.,3.]),plane='Z',radius=2.)
        q=p.copy()
        for i,v in up.items(): q[i]=v
        for i in set(range(125))-set(ids):
            u,v,w=map(int,p[i]); a=q[w*25+v*5]*(1-u/4)+q[w*25+v*5+4]*u/4
            b=q[w*25+u]*(1-v/4)+q[w*25+20+u]*v/4
            c=q[v*5+u]*(1-w/4)+q[100+v*5+u]*w/4
            np.testing.assert_allclose(q[i],(a+b+c)/3,atol=2e-7)
    def test_outside_noop(self):
        d=(3,3,3); p=coords(d); p[13]+=2
        up,_=t.calculate(d,p,[0,1,2],True,'STRAIGHTEN',np.eye(3),axis='U')
        self.assertFalse(up)
    def test_safety_cube(self):
        d=(2,2,2); p=coords(d)
        self.assertEqual(s.risky_cells(d,p,{7:(1.,1.,-1.)}),1)
        self.assertEqual(s.risky_cells(d,p,{7:(1.,1.,2.)}),0)
        self.assertEqual(s.risky_cells(d,p,{i:tuple(x+100) for i,x in enumerate(p)}),0)
    def test_safety_2d_and_line(self):
        for d in [(2,2,1),(2,1,1)]:
            p=coords(d); self.assertEqual(s.risky_cells(d,p,{1:tuple(p[0])}),1)
    def test_protection_modes(self):
        d=(3,3,3); p=coords(d)
        _,up,w=apply(d,p,np.eye(3),tool='FLATTEN',plane='Z',group='ALL',protection='WARN')
        self.assertTrue(up); self.assertTrue(any('Potential collapse' in msg for msg in w))
        _,up2,w2=apply(d,p,np.eye(3),tool='FLATTEN',plane='Z',group='ALL',protection='OFF')
        self.assertEqual(up,up2); self.assertFalse(w2)
        with self.assertRaisesRegex(g.ToolError,'Potential collapse'):
            apply(d,p,np.eye(3),tool='FLATTEN',plane='Z',group='ALL',protection='BLOCK')
    def test_periodic_curve_large_stride(self):
        p=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0]],float)
        q=g.periodic_curve(p,64,True); self.assertFalse(np.array_equal(p,q)); self.assertTrue(np.isfinite(q).all())
    def test_iterator_selection(self):
        d=(5,5,1); p=coords(d)
        _,up,_=apply(d,p,np.eye(3),sel=iter(range(25)),plane='Z');self.assertTrue(up)
    def test_wrong_lock_count(self):
        d=(5,5,1); p=coords(d)
        with self.assertRaises(g.ToolError): apply(d,p,np.eye(3),locks=(True,False),plane='Z')
    def test_noop_no_protection(self):
        d=(3,3,3); p=coords(d)
        up,w=t.calculate(d,p,range(27),False,'FLATTEN',np.eye(3),influence=0)
        self.assertEqual((up,w),({},[]))

if __name__=='__main__': unittest.main(verbosity=2)
