# SPDX-License-Identifier: GPL-3.0-or-later
"""Run in a fresh Blender process. No user scenes are opened or saved."""
import importlib.util, math, sys
from types import SimpleNamespace
from pathlib import Path
import bpy, bmesh
import numpy as np
R=Path(__file__).parent
spec=importlib.util.spec_from_file_location('ult_smoke',R/'__init__.py',submodule_search_locations=[str(R)])
a=importlib.util.module_from_spec(spec);sys.modules[spec.name]=a;spec.loader.exec_module(a)
a.register()

# Verify menu dispatch with real Blender contexts, without requiring a GUI.
def check_context_menu(kind):
    cls = a.VIEW3D_MT_universal_looptools
    assert getattr(bpy.types, cls.bl_idname) is cls
    assert cls.poll(bpy.context)
    hook = getattr(bpy.types, 'VIEW3D_MT_edit_'+kind.lower()+'_context_menu')
    assert hook.draw._draw_funcs.count(a.context_menu) == 1
    assert not hasattr(bpy.types, 'VIEW3D_PT_universal_looptools')
    class Layout:
        def __init__(self): self.entries = []
        def menu(self, idname, **kw): self.entries.append(idname)
        def separator(self): pass
        def operator(self, idname, **kw):
            props = SimpleNamespace()
            self.entries.append((idname, props))
            return props
    ui = SimpleNamespace(layout=Layout())
    a.context_menu(ui, bpy.context)
    assert ui.layout.entries == [cls.bl_idname]
    ui = SimpleNamespace(layout=Layout())
    cls.draw(ui, bpy.context)
    assert len(ui.layout.entries) == (8 if kind == 'MESH' else 9)
    assert all(idname.startswith(kind.lower()+'.universal_looptools_') for idname, _ in ui.layout.entries)
    if kind == 'MESH':
        assert ui.layout.entries[0][1].loft is False and ui.layout.entries[5][1].loft is True
    print('PASS: native context menu routing for '+kind)


def fixture(verts,edges):
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    mesh=bpy.data.meshes.new('ULT test');mesh.from_pydata(verts,edges,[]);mesh.update()
    ob=bpy.data.objects.new('ULT test',mesh);bpy.context.collection.objects.link(ob);ob.select_set(True);bpy.context.view_layer.objects.active=ob
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_mode(type='VERT');bpy.ops.mesh.select_all(action='SELECT')
    assert a.mode(bpy.context)=='MESH';assert a.VIEW3D_MT_universal_looptools.poll(bpy.context)
    assert bpy.ops.mesh.universal_looptools_circle.poll() and not bpy.ops.lattice.universal_looptools_circle.poll()
    return ob

def points(ob):
    bm=bmesh.from_edit_mesh(ob.data);bm.verts.ensure_lookup_table()
    return np.array([tuple(v.co) for v in bm.verts])

def op(name,**kw):
    r=getattr(bpy.ops.mesh,'universal_looptools_'+name)('EXEC_DEFAULT',True,**kw);assert r=={'FINISHED'},(name,r)

try:
    bpy.context.preferences.edit.use_global_undo=True
    assert bpy.ops.ed.undo_push(message='ULT initial state')=={'FINISHED'}
    ring=[(2*math.cos(i*math.tau/8),math.sin(i*math.tau/8),0) for i in range(8)]
    edge=[(i,(i+1)%8) for i in range(8)]
    ob=fixture(ring,edge);check_context_menu('MESH');before=points(ob);assert bpy.ops.ed.undo_push(message='ULT before Circle')=={'FINISHED'};op('circle',custom_radius=True,radius=1.)
    after=points(ob);assert not np.allclose(before,after);np.testing.assert_allclose(np.linalg.norm(after-after.mean(0),axis=1),1.,atol=2e-4)
    bpy.ops.ed.undo();ob=bpy.context.active_object;assert ob and ob.mode=='EDIT';np.testing.assert_allclose(points(ob),before,atol=1e-6)
    bpy.ops.ed.redo();ob=bpy.context.active_object;np.testing.assert_allclose(points(ob),after,atol=1e-6)
    print('PASS: Mesh Circle and Undo/Redo')
    ob=fixture([(0,0,0),(2,0,0),(2,2,.5),(0,2,0)],[(0,1),(1,2),(2,3),(3,0)]);op('flatten');q=points(ob);assert np.linalg.svd(q-q.mean(0))[1][-1]<1e-5
    row=[(0,0,0),(.3,.4,0),(1.2,-.2,0),(2,.6,0),(4,0,0)]
    for name in ('space','relax','curve','gstretch'):
        ob=fixture(row,[(i,i+1) for i in range(4)])
        if name=='curve':
            bm=bmesh.from_edit_mesh(ob.data);bm.verts.ensure_lookup_table();bpy.ops.mesh.select_all(action='DESELECT')
            for i in (0,2,4):bm.verts[i].select=True
            bm.select_flush_mode();bmesh.update_edit_mesh(ob.data)
        op(name);assert np.isfinite(points(ob)).all()
        print('PASS: Mesh '+name)
    for loft in (False,True):
        n=3 if loft else 2
        vertices=[(math.cos(i*math.tau/4),math.sin(i*math.tau/4),z*2.) for z in range(n) for i in range(4)]
        edges=[(z*4+i,z*4+(i+1)%4) for z in range(n) for i in range(4)]
        ob=fixture(vertices,edges);op('bridge',loft=loft,segments=1,remove_faces=False)
        assert len(bmesh.from_edit_mesh(ob.data).faces)>0
        print('PASS: Mesh '+('Loft' if loft else 'Bridge'))
    bpy.ops.object.mode_set(mode='OBJECT');bpy.ops.object.select_all(action='DESELECT')
    data=bpy.data.lattices.new('ULT lattice');data.points_u=5;data.points_v=5;data.points_w=3
    ob=bpy.data.objects.new('ULT lattice',data);bpy.context.collection.objects.link(ob);ob.select_set(True);bpy.context.view_layer.objects.active=ob;ob.scale=(2.,1.,3.)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.lattice.select_all(action='SELECT')
    assert a.mode(bpy.context)=='LATTICE';assert a.VIEW3D_MT_universal_looptools.poll(bpy.context)
    check_context_menu('LATTICE')
    assert bpy.ops.lattice.universal_looptools_circle.poll() and not bpy.ops.mesh.universal_looptools_circle.poll()
    assert bpy.ops.lattice.universal_looptools_circle('INVOKE_DEFAULT',True,plane='Z')=={'FINISHED'}
    view=bpy.context.preferences.view;orig=(view.language,view.use_translate_interface,view.use_translate_tooltips)
    try:
        view.language='ru_RU'
        for iface,tip in ((True,True),(False,True),(True,False),(False,False)):
            view.use_translate_interface=iface;view.use_translate_tooltips=tip
            # Blender has its own translation for "Mesh"; use an add-on-specific label.
            label='Bridge / Loft';msg='Connect two loops with faces.'
            assert bpy.app.translations.pgettext_iface(label)==(a.translations.RU[label] if iface else label)
            assert bpy.app.translations.pgettext_tip(msg)==(a.translations.RU[msg] if tip else msg)
    finally:view.language,view.use_translate_interface,view.use_translate_tooltips=orig
    print('PASS: unified mode switching and native localization')
finally:a.unregister()
a.register();a.unregister();print('PASS: combined re-registration')
