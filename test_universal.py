# SPDX-License-Identifier: GPL-3.0-or-later
"""Local tests of package integration; mocks are not a real Blender run."""
import ast, importlib, importlib.util, math, sys, tomllib, types, unittest
import numpy  # Keep NumPy loaded before patch.dict snapshots sys.modules.
from pathlib import Path
from unittest.mock import patch
R = Path(__file__).parent


def load_fake():
    def module(name): return types.ModuleType(name)
    bpy = module('bpy'); bpytypes=module('bpy.types'); props=module('bpy.props')
    for n in ('Operator','Menu','Panel','PropertyGroup','AddonPreferences','WindowManager','Object'):
        setattr(bpytypes,n,type(n,(),{}))
    def rna(names): return types.SimpleNamespace(bl_rna=types.SimpleNamespace(properties={n:types.SimpleNamespace(is_readonly=False) for n in names}))
    bpytypes.Lattice=rna('points points_u points_v points_w use_outside shape_keys'.split()); bpytypes.LatticePoint=rna(('co_deform','select'))
    class MenuHook:
        def __init__(self): self.callbacks=[]
        def append(self,f): self.callbacks.append(f)
        def prepend(self,f): self.callbacks.insert(0,f)
        def remove(self,f): self.callbacks.remove(f)
    for n in ('VIEW3D_MT_edit_mesh_context_menu','VIEW3D_MT_edit_lattice','VIEW3D_MT_edit_lattice_context_menu','VIEW3D_MT_edit_curve_context_menu'):
        setattr(bpytypes,n,MenuHook())
    for n in ('BoolProperty','EnumProperty','FloatProperty','IntProperty','StringProperty','PointerProperty'):
        setattr(props,n,lambda **kw:kw)
    class Catalog:
        def __init__(self): self.entries={}
        def register(self,n,c):
            if n in self.entries: raise RuntimeError('duplicate catalog')
            self.entries[n]=c
        def unregister(self,n): del self.entries[n]
        def pgettext_tip(self,s): return s
    bpy.types=bpytypes; bpy.props=props
    bpy.app=types.SimpleNamespace(version=(5,2,4),translations=Catalog(),handlers=types.SimpleNamespace(persistent=lambda f:f,undo_post=[],redo_post=[],load_post=[]))
    classes=[]
    def register(c):
        if c in classes: raise RuntimeError('duplicate class')
        classes.append(c)
    bpy.utils=types.SimpleNamespace(register_class=register,unregister_class=classes.remove)
    extras=module('bpy_extras'); extras.view3d_utils=module('bpy_extras.view3d_utils')
    mathutils=module('mathutils')
    class Vector(tuple):
        def __new__(cls,v): return super().__new__(cls,v)
        def __sub__(self,o): return Vector(a-b for a,b in zip(self,o))
        @property
        def length(self): return math.sqrt(sum(x*x for x in self))
    mathutils.Vector=Vector
    return {'bpy':bpy,'bpy.types':bpytypes,'bpy.props':props,'bmesh':module('bmesh'),'mathutils':mathutils,'bpy_extras':extras},classes


class UniversalTests(unittest.TestCase):
    def setUp(self):
        modules,self.classes=load_fake(); self.bpy=modules['bpy']; self.p=patch.dict(sys.modules,modules); self.p.start()
        spec=importlib.util.spec_from_file_location('ult_test',R/'__init__.py',submodule_search_locations=[str(R)])
        self.addon=importlib.util.module_from_spec(spec); sys.modules[spec.name]=self.addon;spec.loader.exec_module(self.addon)
    def tearDown(self):
        self.addon.unregister()
        for n in list(sys.modules):
            if n=='ult_test' or n.startswith('ult_test.'): del sys.modules[n]
        self.p.stop()
    def clean(self):
        self.assertFalse(self.classes); self.assertFalse(self.bpy.app.translations.entries)
        self.assertFalse(hasattr(self.bpy.types.WindowManager,'universal_looptools_mesh'))
        for _,name,_,_ in self.addon.sidebar.BINDINGS:self.assertFalse(hasattr(self.bpy.types.WindowManager,name))
        for n in ('VIEW3D_MT_edit_mesh_context_menu','VIEW3D_MT_edit_lattice','VIEW3D_MT_edit_lattice_context_menu','VIEW3D_MT_edit_curve_context_menu'): self.assertFalse(getattr(self.bpy.types,n).callbacks)
        for n in ('undo_post','redo_post','load_post'): self.assertFalse(getattr(self.bpy.app.handlers,n))
    def test_registration_cycle(self):
        for _ in range(2):
            self.addon.register(); self.assertEqual(len(self.classes),39)
            self.assertEqual(len(self.bpy.app.translations.entries),2)
            self.addon.register(); self.assertEqual(len(self.classes),39)
            self.addon.unregister();self.clean()
    def test_registration_rollback(self):
        reg=self.bpy.utils.register_class
        def fail(c):
            if c is self.addon.VIEW3D_MT_universal_looptools: raise RuntimeError('simulated failure')
            reg(c)
        self.bpy.utils.register_class=fail
        with self.assertRaisesRegex(RuntimeError,'simulated'): self.addon.register()
        self.clean()
    def test_namespaced_operators(self):
        ids=[c.bl_idname for c in (*self.addon.mesh.OPERATORS,*self.addon.lattice.OPERATORS)]
        self.assertEqual(len(ids),16);self.assertEqual(len(set(ids)),16)
        self.assertTrue(all('.universal_looptools_' in i for i in ids))
        self.assertTrue(all('UNDO' in c.bl_options and c.bl_description for c in (*self.addon.mesh.OPERATORS,*self.addon.lattice.OPERATORS)))

    def test_original_style_sidebar(self):
        self.addon.register()
        self.assertIn(self.addon.sidebar.VIEW3D_PT_universal_looptools,self.classes)
        self.assertEqual(self.addon.sidebar.VIEW3D_PT_universal_looptools.bl_category,'Edit')
        self.assertIn(self.addon.VIEW3D_MT_universal_looptools, self.classes)
    def test_lattice_invoke_uses_standard_redo(self):
        calls = []
        op = types.SimpleNamespace(execute=lambda context: calls.append(context) or {'FINISHED'})
        context = object()
        self.assertEqual(self.addon.lattice.LatticeToolBase.invoke(op, context, None), {'FINISHED'})
        self.assertEqual(calls, [context])

    def test_curve_runs_wrap_without_crossing_gaps(self):
        self.assertEqual(self.addon.curve.runs([True, False, False, True], True), [([3, 0], False)])
        self.assertEqual(self.addon.curve.runs([True]*4, True), [([0, 1, 2, 3], True)])

    def test_curve_straighten_and_space_keep_ends(self):
        import numpy as np
        p=np.array([[0.,0,0],[.1,1,0],[3,0,0]])
        for tool in ('SPACE','STRAIGHTEN','RELAX'):
            q=self.addon.curve.calculate(p,tool,False)
            np.testing.assert_array_equal(q[[0,-1]],p[[0,-1]])
        np.testing.assert_allclose(self.addon.curve.calculate(p,'STRAIGHTEN',False)[1],[1.5,0,0])
        with self.assertRaises(ValueError):self.addon.curve.calculate(p,'STRAIGHTEN',True)

    def test_mode_routing(self):
        NS=types.SimpleNamespace
        for typ,mode,expected in [('MESH','EDIT_MESH','MESH'),('LATTICE','EDIT_LATTICE','LATTICE'),('CURVE','EDIT_CURVE','CURVE'),('MESH','OBJECT',None)]:
            ctx=NS(active_object=NS(type=typ,mode='OBJECT' if mode=='OBJECT' else 'EDIT'),mode=mode)
            self.assertEqual(self.addon.mode(ctx),expected)
        self.assertIsNone(self.addon.mode(NS(active_object=None)))
    def test_native_context_menu_order_and_cleanup(self):
        hooks = [getattr(self.bpy.types, n) for n in self.addon.CONTEXT_MENUS]
        sentinel = lambda *_: None
        for h in hooks: h.append(sentinel)
        try:
            self.addon.register(); self.addon.register()
            for h in hooks: self.assertEqual(h.callbacks, [self.addon.context_menu, sentinel])
            other = self.bpy.types.VIEW3D_MT_edit_lattice
            self.assertEqual(other.callbacks, [self.addon.context_menu])
            self.addon.unregister()
            for h in hooks: self.assertEqual(h.callbacks, [sentinel])
        finally:
            self.addon.unregister()
            for h in hooks: h.remove(sentinel)
        self.clean()

    def test_context_menu_routing_and_operator_order(self):
        N = types.SimpleNamespace
        class Layout:
            def __init__(self): self.entries=[]
            def operator(self, idname, **kw):
                props=N(); self.entries.append((idname,kw,props)); return props
            def menu(self, idname, **kw): self.entries.append((idname,kw))
            def separator(self): self.entries.append('separator')
        menu = self.addon.VIEW3D_MT_universal_looptools
        for kind, ctxmode, expected in (
            ('MESH','EDIT_MESH',['bridge','circle','curve','flatten','gstretch','bridge','relax','space']),
            ('LATTICE','EDIT_LATTICE',['bridge','circle','curve','flatten','gstretch','loft','relax','space','straighten']),
            ('CURVE','EDIT_CURVE',['circle','flatten','relax','space','straighten']),('MESH','OBJECT',[])):
            ctx=N(active_object=N(type=kind,mode='OBJECT' if ctxmode=='OBJECT' else 'EDIT'),mode=ctxmode)
            ui=N(layout=Layout()); self.addon.context_menu(ui,ctx)
            self.assertEqual(menu.poll(ctx),bool(expected))
            self.assertEqual(ui.layout.entries, [(menu.bl_idname,{'text':'Universal LoopTools','translate':False}),'separator'] if expected else [])
            ui=N(layout=Layout()); menu.draw(ui,ctx)
            self.assertEqual([x[0] for x in ui.layout.entries],[kind.lower()+'.universal_looptools_'+n for n in expected])
            self.assertEqual(ui.layout.operator_context,'INVOKE_DEFAULT')
            if kind=='MESH' and expected:
                self.assertFalse(ui.layout.entries[0][2].loft)
                self.assertTrue(ui.layout.entries[5][2].loft)
        self.assertFalse(menu.poll(N(active_object=None)))

    def test_menu_registration_rollback(self):
        hook = self.bpy.types.VIEW3D_MT_edit_lattice_context_menu
        def fail(_): raise RuntimeError('menu failure')
        hook.prepend=fail
        with self.assertRaisesRegex(RuntimeError,'menu failure'): self.addon.register()
        self.clean()

    def test_original_settings_isolation(self):
        sentinel=object(); self.bpy.types.WindowManager.looptools=sentinel
        self.addon.register(); self.addon.unregister()
        self.assertIs(self.bpy.types.WindowManager.looptools,sentinel);self.clean()
    def test_cache_handler(self):
        self.addon.register(); self.addon.mesh.looptools_cache['x']={}; self.bpy.app.handlers.undo_post[0](None)
        self.assertFalse(self.addon.mesh.looptools_cache)
    def test_manifest(self):
        m=tomllib.loads((R/'blender_manifest.toml').read_text()); self.assertEqual(m['id'],'universal_looptools');self.assertEqual(m['version'],'1.2.0')
        self.assertEqual(m['schema_version'],'1.0.0')
        self.assertEqual(m['license'],['SPDX:GPL-3.0-or-later'])
        self.assertEqual(m['blender_version_max'],'5.4.0')
    def test_mesh_translation_coverage(self):
        tree=ast.parse((R/'mesh_engine/__init__.py').read_text()); strings=set()
        for n in ast.walk(tree):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id.endswith('Property'):
                for k in n.keywords:
                    if k.arg in ('name','description') and isinstance(k.value,ast.Constant) and isinstance(k.value.value,str): strings.add(k.value.value)
                    if k.arg=='items' and isinstance(k.value,(ast.Tuple,ast.List)):
                        for e in k.value.elts:
                            if isinstance(e,ast.Tuple):
                                strings.update(v.value for v in e.elts[1:3] if isinstance(v,ast.Constant) and isinstance(v.value,str))
            elif isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('operator','prop','label'):
                strings.update(k.value.value for k in n.keywords if k.arg=='text' and isinstance(k.value,ast.Constant) and k.value.value)
        strings.update(c.bl_description for c in self.addon.mesh.OPERATORS)
        self.assertEqual(strings-set(self.addon.translations.RU)-{'X','Y','Z','1','3','5','10','25'},set())
    def test_guide_legacy_open(self):
        from ult_test.mesh_engine.stroke_adapter import read_strokes
        N=types.SimpleNamespace
        stroke=N(points=[N(co=(0,0,0)),N(co=(0,0,0)),N(co=(1,2,0))],display_mode='3DSPACE')
        ctx=N(annotation_data=N(layers=N(active=N(active_frame=N(strokes=[stroke])))))
        self.assertEqual(read_strokes(ctx,'Annotation',None),[[(0,0,0),(1,2,0)]])
    def test_guide_modern_open_and_transform(self):
        from ult_test.mesh_engine.stroke_adapter import read_strokes
        N=types.SimpleNamespace; V=sys.modules['mathutils'].Vector
        class Translate:
            def __init__(self,x):self.x=x
            def __matmul__(self,other):
                if isinstance(other,Translate):return Translate(self.x+other.x)
                return V((other[0]+self.x,*other[1:]))
        stroke=N(points=[N(position=(0,0,0)),N(position=(1,2,0))],cyclic=False)
        layer=N(matrix_local=Translate(2),current_frame=lambda:N(drawing=N(strokes=[stroke,N(points=stroke.points,cyclic=True)])))
        guide=N(type='GREASEPENCIL',matrix_world=Translate(10),data=N(layers=N(active=layer)))
        guide.evaluated_get=lambda dg:guide
        self.assertEqual(read_strokes(N(evaluated_depsgraph_get=lambda:None),'GPencil',guide),[[(12,0,0),(13,2,0)]])
    def test_guide_invalid(self):
        from ult_test.mesh_engine.stroke_adapter import read_strokes
        with self.assertRaises(ValueError):read_strokes(types.SimpleNamespace(),'GPencil',None)
        self.assertEqual(read_strokes(types.SimpleNamespace(),'None',None),[])
        self.assertEqual(read_strokes(types.SimpleNamespace(),'Annotation',None),[])

if __name__=='__main__':unittest.main()
