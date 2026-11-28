# SPDX-License-Identifier: GPL-3.0-or-later
"""Run with Python and NumPy: python test_transform.py"""
import importlib.util, pathlib, sys, unittest, numpy as np
root=pathlib.Path(__file__).resolve().parent
# Import numeric modules without importing bpy.
import types
pkg=types.ModuleType('llt_numeric'); pkg.__path__=[str(root)]; sys.modules[pkg.__name__]=pkg
from llt_numeric import geometry as g, transform as t


def coords(dims):
    return np.array([(u,v,w) for w in range(dims[2]) for v in range(dims[1]) for u in range(dims[0])],float)

def apply(d,p,m,tool='CIRCLE',sel=None,**kw):
    if sel is None: sel=list(range(len(p)))
    updates,warnings=t.calculate(d,p,sel,False,tool,m,**kw)
    q=p.copy()
    for i,v in updates.items(): q[i]=v
    return q,updates,warnings

class ScaleTests(unittest.TestCase):
    def circle_check(self,m,axis='Z',radius=3,space='SCALED',**kw):
        d=(5,5,5); p=coords(d); q,_,_=apply(d,p,m,plane=axis,custom_radius=True,radius=radius,space=space,**kw)
        k='XYZ'.index(axis); a,b=[i for i in range(3) if i!=k]
        v=q@m.T if space!='LOCAL' else q
        for layer in range(d[k]):
            mask=(p[:,k]==layer)&((p[:,a]==0)|(p[:,a]==d[a]-1)|(p[:,b]==0)|(p[:,b]==d[b]-1))
            ring=v[mask]; c=ring.mean(axis=0); delta=ring-c
            np.testing.assert_allclose(np.linalg.norm(delta,axis=1),radius,rtol=1e-10,atol=abs(radius)*1e-10)
            self.assertLess(np.linalg.svd(delta,compute_uv=False)[-1],abs(radius)*1e-9)
            if space=='SCALED':
                n=np.cross(m[:,a],m[:,b]); n/=np.linalg.norm(n)
                np.testing.assert_allclose(delta@n,0,atol=abs(radius)*1e-9)
        return q
    def test_nonuniform_xyz(self):
        for a in 'XYZ': self.circle_check(np.diag([2.,1.,3.]),axis=a)
    def test_uniform(self): self.circle_check(np.eye(3)*10)
    def test_negative(self): self.circle_check(np.diag([-2.,1.,-3.]))
    def test_rotation(self): self.circle_check(np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])@np.diag([2.,1.,3.]))
    def test_shear(self):
        for a in 'XYZ': self.circle_check(np.array([[2.,.7,.1],[.3,1.,.4],[.2,.6,3.]]),axis=a)
    def test_world(self): self.circle_check(np.array([[1.,.1,.4],[.2,2.,.3],[.3,.5,3.]]),space='WORLD')
    def test_local(self): self.circle_check(np.diag([2.,1.,3.]),space='LOCAL')
    def test_tiny(self): self.circle_check(np.diag([2e-15,1e-15,3e-15]),radius=3e-15)
    def test_large(self): self.circle_check(np.diag([2e15,1e15,3e15]),radius=3e15)
    def test_zero_and_near_singular(self):
        for m in (np.zeros((3,3)),np.diag([1.,0.,1.]),np.diag([1.,1e-12,1.])):
            with self.assertRaises(g.ToolError): apply((5,5,1),coords((5,5,1)),m,plane='Z')
    def test_zero_local_allowed(self): self.circle_check(np.zeros((3,3)),space='LOCAL')
    def test_world_lock(self):
        d=(5,5,1);p=coords(d);m=np.array([[1.,.1,.4],[.2,2.,.3],[.3,.5,3.]])
        q,_,_=apply(d,p,m,plane='Z',space='WORLD',locks=(False,True,False))
        np.testing.assert_allclose((q@m.T)[:,1],(p@m.T)[:,1],atol=1e-12)
    def test_local_lock(self):
        d=(5,5,1);p=coords(d);q,_,_=apply(d,p,np.diag([2.,3.,1.]),plane='Z',space='LOCAL',locks=(True,False,False)); np.testing.assert_array_equal(q[:,0],p[:,0])
    def test_scale_lock(self):
        d=(5,5,1);p=coords(d);q,_,_=apply(d,p,np.diag([-2.,3.,1.]),plane='Z',locks=(True,False,False)); np.testing.assert_array_equal(q[:,0],p[:,0])
    def test_all_locks_and_zero_influence(self):
        d=(5,5,1);p=coords(d)
        for kwargs in ({'locks':(True,True,True)},{'influence':0}): self.assertFalse(apply(d,p,np.diag([2.,1.,3.]),plane='Z',**kwargs)[1])
    def test_space_metric(self):
        d=(5,1,1);p=np.array([[0,0,0],[.5,0,0],[1,0,0],[1,1,0],[1,2,0]],float);m=np.diag([4.,1.,1.]);q,_,_=apply(d,p,m,tool='SPACE',axis='U'); np.testing.assert_allclose(q@m.T,[[0,0,0],[1.5,0,0],[3,0,0],[4,.5,0],[4,2,0]])
    def test_flatten_metric(self):
        d=(3,3,1);p=coords(d);p[4,2]=2.;m=np.diag([2.,1.,3.]);q,_,_=apply(d,p,m,tool='FLATTEN',plane='Z'); np.testing.assert_allclose((q@m.T)[:,2],2/3)
    def test_straighten_projection(self):
        d=(3,1,1);p=np.array([[0,0,0],[1,0,0],[2,2,0]],float);m=np.diag([2.,1.,1.]);q,_,_=apply(d,p,m,tool='STRAIGHTEN',axis='U',regular=False); np.testing.assert_allclose(q[1],[.8,.8,0])
    def test_affine_tools(self):
        d=(5,1,1);p=coords(d);p[1,1]=3.;p[3,1]=-2.;m=np.array([[2.,.7,.1],[.3,1.,.4],[.2,.6,3.]])
        for tool,sel in [('CURVE',None),('RELAX',None),('BRIDGE',[0,2,4]),('LOFT',[0,2,4])]:
            q,_,_=apply(d,p,m,tool=tool,sel=sel,axis='U');r,_,_=apply(d,p,m,tool=tool,sel=sel,axis='U',space='LOCAL'); np.testing.assert_allclose(q,r,atol=1e-12)
    def test_anchors_and_unselected_unchanged(self):
        d=(5,1,1);p=coords(d);p[2,1]=2.;q,up,_=apply(d,p,np.diag([2.,1.,3.]),tool='BRIDGE',sel=[0,2,4],axis='U');self.assertEqual(set(up),{1,3});np.testing.assert_array_equal(q[[0,2,4]],p[[0,2,4]])
    def test_already_flat_no_updates(self):
        d=(5,5,1);p=coords(d);q,up,_=apply(d,p,np.diag([2.,1.,3.]),tool='FLATTEN',plane='Z');self.assertFalse(up)
    def test_auto_shear(self):
        d=(5,5,1);p=coords(d);m=np.array([[2.,.7,.1],[.3,1.,.4],[.2,.6,3.]]);q,_,_=apply(d,p,m,plane='AUTO',radius=2.);ring=(q@m.T)[(p[:,0]==0)|(p[:,0]==4)|(p[:,1]==0)|(p[:,1]==4)];np.testing.assert_allclose(np.linalg.norm(ring-ring.mean(axis=0),axis=1),2.)
    def test_applied_scale_equivalence(self):
        d=(5,5,3);p=coords(d);m=np.diag([2.,1.,3.]);q,_,_=apply(d,p,m,plane='Z');r,_,_=apply(d,p@m.T,np.eye(3),plane='Z');np.testing.assert_allclose(q@m.T,r,atol=1e-12)
    def test_parent_transform(self):
        theta=.61; rot=np.array([[np.cos(theta),-np.sin(theta),0],[np.sin(theta),np.cos(theta),0],[0,0,1.]])
        m=np.diag([3.,1.,2.])@rot@np.diag([.8,1.3,1.]); self.circle_check(m)
    def test_best_fit_with_scale(self):
        d=(5,5,1);p=coords(d);m=np.diag([2.,1.,3.]);q,_,_=apply(d,p,m,plane='BEST');ring=(q@m.T)[(p[:,0]==0)|(p[:,0]==4)|(p[:,1]==0)|(p[:,1]==4)];r=np.linalg.norm(ring-ring.mean(axis=0),axis=1);np.testing.assert_allclose(r,r[0],rtol=1e-10)
    def test_invalid_transform(self):
        with self.assertRaises(g.ToolError): apply((5,5,1),coords((5,5,1)),np.diag([np.nan,1.,1.]),plane='Z')

if __name__=='__main__': unittest.main(verbosity=2)
