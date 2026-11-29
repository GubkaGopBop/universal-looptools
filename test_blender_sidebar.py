# SPDX-License-Identifier: GPL-3.0-or-later
import bpy,importlib.util,sys
from pathlib import Path
from types import SimpleNamespace
root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('ult_sidebar_test',root/'__init__.py',submodule_search_locations=[str(root)]);a=importlib.util.module_from_spec(spec);sys.modules[spec.name]=a;spec.loader.exec_module(a);a.register()
class Layout:
    def __init__(self):self.ops=[]
    def column(self,**kw):return self
    def row(self,**kw):return self
    def split(self,**kw):return self
    def box(self,**kw):return self
    def separator(self):pass
    def label(self,**kw):pass
    def prop(self,owner,name,**kw):assert name in owner.bl_rna.properties,name
    def prop_search(self,owner,name,*args,**kw):self.prop(owner,name)
    def operator(self,idname,**kw):
        p=SimpleNamespace();self.ops.append((idname,p));return p
try:
    for kind in ('MESH','LATTICE','CURVE'):
        bpy.ops.object.select_all(action='DESELECT')
        if kind=='MESH':bpy.ops.mesh.primitive_circle_add(vertices=8)
        elif kind=='LATTICE':bpy.ops.object.add(type='LATTICE')
        else:bpy.ops.curve.primitive_bezier_curve_add()
        bpy.ops.object.mode_set(mode='EDIT')
        wm=bpy.context.window_manager
        if kind=='MESH':
            pg=wm.universal_looptools_mesh
            for name in ('bridge','circle','curve','flatten','gstretch','loft','relax','space'):setattr(pg,'display_'+name,True)
        else:
            for mode,name,cls,op in a.sidebar.BINDINGS:
                if mode==kind:
                    pg=getattr(wm,name);pg.expanded=True;pg.influence=37
                    if kind=='LATTICE':pg.show_advanced=True
        layout=Layout();a.sidebar.VIEW3D_PT_universal_looptools.draw(SimpleNamespace(layout=layout),bpy.context)
        assert len(layout.ops)=={'MESH':8,'LATTICE':9,'CURVE':5}[kind],layout.ops
        if kind!='MESH':assert all(p.influence==37 for id,p in layout.ops)
        print('PASS: expanded sidebar RNA, button values and order',kind,flush=True)
        bpy.ops.object.mode_set(mode='OBJECT')
finally:a.unregister()
assert not hasattr(bpy.types,'VIEW3D_PT_universal_looptools')
assert all(not hasattr(bpy.types.WindowManager,name) for _,name,_,_ in a.sidebar.BINDINGS)
a.register();a.unregister();print('PASS: sidebar re-registration and full property cleanup')
