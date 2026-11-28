# SPDX-License-Identifier: GPL-3.0-or-later
"""Run outside Blender: python test_geometry.py (requires NumPy)."""
import unittest, numpy as np
import geometry as g

def grid(d,sel=None,edit=None,outside=False):
    p=np.array([(u,v,w) for w in range(d[2]) for v in range(d[1]) for u in range(d[0])],float)
    if edit:
        for i,c in edit.items(): p[i]=c
    return g.Grid(d,p,range(len(p)) if sel is None else sel,outside)
def calc(gr,tool,**kw): return g.compute(gr,tool,**kw)[0]

class GeometryTests(unittest.TestCase):
    def close(self,a,b): np.testing.assert_allclose(a,b,atol=1e-8)
    def test_circle_all_axes(self):
        for a in range(3):
            with self.subTest(axis=a):
                gr=grid((5,5,5)); r=calc(gr,'CIRCLE',plane='XYZ'[a],radius=3)
                self.assertEqual(len(r),125)
                for i,t in r.items():
                    uv=gr.uvw[i]; self.assertAlmostEqual(t[a],uv[a]); other=[k for k in range(3) if k!=a]
                    if any(uv[k] in (0,4) for k in other): self.assertAlmostEqual(np.linalg.norm(t[other]-2),3)
                    elif all(uv[k]==2 for k in other): self.close(t[other],[2,2])
    def test_circle_auto(self):
        gr=grid((4,4,4)); r=calc(gr,'CIRCLE'); self.assertEqual(len(r),64)
        self.close([r[i][2] for i in sorted(r)],gr.xyz[:,2])
    def test_circle_perimeter_only(self):
        gr=grid((5,5,2)); r=calc(gr,'CIRCLE',plane='Z',interior='KEEP'); self.assertEqual(len(r),32)
    def test_circle_only_selected(self):
        sel=[i for i in range(50) if i%25%5 in (0,4) or i%25//5 in (0,4)]+[6]
        gr=grid((5,5,2),sel); r=calc(gr,'CIRCLE',plane='Z'); self.assertEqual(set(r),set(sel)); self.assertNotIn(12,r)
    def test_circle_collinear(self):
        gr=grid((5,1,1)); r=calc(gr,'CIRCLE',plane='Z'); p=np.array(list(r.values())); self.close(np.linalg.norm(p-[2,0,0],axis=1),[2]*5)
        r=calc(gr,'CIRCLE'); self.assertEqual(len(r),5)
    def test_circle_coincident(self):
        p=np.zeros((5,3)); gr=g.Grid((5,1,1),p,range(5)); r=calc(gr,'CIRCLE',plane='Z',radius=2); self.close(np.linalg.norm(list(r.values()),axis=1),[2]*5)
        with self.assertRaises(g.ToolError): calc(gr,'CIRCLE',plane='Z')
    def test_circle_partial_sections(self):
        gr=grid((3,3,2),list(range(9))+[9,10]); r,w=g.compute(gr,'CIRCLE',plane='Z'); self.assertEqual(set(r),set(range(9))); self.assertTrue(w)
    def test_circle_noop_2x2(self):
        gr=grid((2,2,2)); r=calc(gr,'CIRCLE',plane='Z'); self.close([r[i] for i in range(8)],gr.xyz)
    def test_circle_flatten_warped(self):
        gr=grid((5,5,1),edit={12:(2,2,1.3)}); r=calc(gr,'CIRCLE',plane='Z'); self.assertEqual(r[12][2],0)
        r=calc(gr,'CIRCLE',plane='Z',flatten=False); self.assertAlmostEqual(r[12][2],1.3)
    def test_circle_uniform_angles(self):
        gr=grid((5,5,1)); r=calc(gr,'CIRCLE',radius=2,interior='KEEP'); p=np.array(list(r.values())); t=np.sort(np.arctan2(p[:,1]-2,p[:,0]-2)); self.close(np.diff(np.r_[t,t[0]+2*np.pi]),[2*np.pi/16]*16)
    def test_circle_fit_modes(self):
        gr=grid((3,3,1));
        for mode,radius in [('INSIDE',1),('OUTSIDE',2**.5),('MEAN',(4+4*2**.5)/8)]:
            r=calc(gr,'CIRCLE',fit=mode,interior='KEEP'); self.close(np.linalg.norm(np.array(list(r.values()))-[1,1,0],axis=1),[radius]*8)
    def test_circle_near_line(self):
        p=np.array([[0,0,0],[1,.00001,0],[2,0,0],[3,.00001,0]]); gr=g.Grid((4,1,1),p,range(4)); r=calc(gr,'CIRCLE',plane='Z'); self.assertLess(np.max(np.abs(list(r.values()))),10)
    def test_flatten(self):
        gr=grid((3,3,1),edit={4:(1,1,.8)}); r=calc(gr,'FLATTEN'); self.close(np.array(list(r.values()))[:,2],[.8/9]*9)
    def test_flatten_two(self):
        gr=grid((2,1,1),edit={1:(1,0,2)}); r=calc(gr,'FLATTEN',plane='Z'); self.close(list(r.values()),[(0,0,1),(1,0,1)])
        r=calc(gr,'FLATTEN'); self.close(list(r.values()),gr.xyz)
    def test_space_open(self):
        gr=grid((5,2,1),edit={1:(.1,0,0),2:(2.8,0,0)}); r=calc(gr,'SPACE',axis='U'); self.close([r[i][0] for i in range(5)],range(5)); self.assertEqual(len(r),10)
        r=calc(gr,'SPACE'); self.assertEqual(len(r),10)
    def test_space_duplicate(self):
        gr=grid((5,1,1),edit={1:(0,0,0)}); r=calc(gr,'SPACE'); self.close(list(r.values()),[(i,0,0) for i in range(5)])
    def test_space_skip_bad_row(self):
        gr=grid((3,2,1),edit={1:(0,0,0),2:(0,0,0)}); r,w=g.compute(gr,'SPACE',axis='U'); self.assertEqual(set(r),{3,4,5}); self.assertTrue(w)
    def test_ambiguous_rows(self):
        gr=grid((3,3,1));
        with self.assertRaises(g.ToolError): calc(gr,'SPACE')
        gr=grid((3,3,1),edit={4:(1,1,1)}); r=calc(gr,'STRAIGHTEN',axis='ALL'); self.close(r[4],(1,1,0))
    def test_straighten(self):
        gr=grid((5,1,1),edit={1:(1,4,0),3:(3,-2,0)}); r=calc(gr,'STRAIGHTEN'); self.close(list(r.values()),[(i,0,0) for i in range(5)])
    def test_relax(self):
        gr=grid((5,1,1),edit={1:(1,4,0),3:(3,-2,0)}); r=calc(gr,'RELAX',iterations=1,strength=.5); self.close(r[1],(1,2,0)); self.close(r[0],gr.xyz[0]); self.close(r[4],gr.xyz[4])
    def test_relax_grid(self):
        gr=grid((3,3,1),edit={4:(1,1,2)}); r=calc(gr,'RELAX',iterations=1,strength=.5); self.close(r[4],(1,1,1)); self.assertNotIn(0,r)
    def test_curve_open(self):
        gr=grid((5,1,1),edit={1:(1,4,0),3:(3,-2,0)}); r=calc(gr,'CURVE',stride=2); self.close(list(r.values()),[(i,0,0) for i in range(5)])
    def test_curve_closed(self):
        gr=grid((3,3,1),[0,1,2,3,5,6,7,8],{1:(1,0,1)}); r=calc(gr,'CURVE',stride=2); self.assertEqual(len(r),8); self.assertTrue(np.all(np.isfinite(list(r.values())))); self.assertAlmostEqual(r[1][2],0)
    def test_bridge_sections(self):
        gr=grid((2,2,5),[0,1,2,3,16,17,18,19],{16:(2,0,4)}); r=calc(gr,'BRIDGE'); self.assertEqual(set(r),set(range(4,16))); self.close(r[8],(1,0,2))
    def test_bridge_multiple(self):
        gr=grid((5,1,1),[0,2,4],{2:(2,1,0)}); r=calc(gr,'BRIDGE'); self.close(r[1],(1,.5,0)); self.close(r[3],(3,.5,0))
    def test_loft_curve_anchor(self):
        gr=grid((5,1,1),[0,2,4],{2:(2,1,0)}); r=calc(gr,'LOFT'); self.close(r[1],(1,.6875,0)); self.close(r[3],(3,.6875,0)); self.assertEqual(set(r),{1,3}); r=calc(gr,'CURVE',anchors=True,interpolation='LINEAR'); self.close(r[1],(1,.5,0))
    def test_outside_gap(self):
        gr=grid((3,3,3),[4,22],outside=True)
        with self.assertRaises(g.ToolError): calc(gr,'BRIDGE',axis='W')
    def test_outside_circle(self):
        gr=grid((5,5,5),outside=True); r=calc(gr,'CIRCLE',plane='Z'); self.assertTrue(set(r)<=gr.visible)
    def test_no_selection(self):
        gr=grid((3,3,3),[])
        for tool in ('CIRCLE','CURVE','RELAX','FLATTEN','SPACE','STRAIGHTEN','BRIDGE','LOFT'):
            with self.subTest(tool=tool),self.assertRaises(g.ToolError): calc(gr,tool)
    def test_invalid_coordinates(self):
        with self.assertRaises(g.ToolError): g.Grid((1,1,1),[[float('nan'),0,0]],[0])
    def test_disjoint_selection(self):
        gr=grid((7,1,1),[0,1,2,4,5,6],{1:(1,2,0),5:(5,2,0)}); r=calc(gr,'STRAIGHTEN'); self.assertNotIn(3,r); self.close(r[1],(1,0,0)); self.close(r[5],(5,0,0))
    def test_random_finite(self):
        rng=np.random.default_rng(42)
        for _ in range(30):
            d=tuple(map(int,rng.integers(2,7,size=3))); gr=grid(d); gr.xyz+=rng.normal(0,.15,gr.xyz.shape)
            for tool,kw in [('CIRCLE',{'plane':'Z'}),('FLATTEN',{}),('RELAX',{}),('STRAIGHTEN',{'axis':'U'}),('SPACE',{'axis':'U'}),('CURVE',{'axis':'U'})]:
                try: r=calc(gr,tool,**kw)
                except g.ToolError: continue
                self.assertTrue(set(r)<=gr.sel); self.assertTrue(np.all(np.isfinite(list(r.values()))))
if __name__=='__main__': unittest.main(verbosity=2)
