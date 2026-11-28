# SPDX-License-Identifier: GPL-3.0-or-later
"""Run in a new Blender process, never in the user's working scene.
blender --background --factory-startup --python-exit-code 1 --python test_blender_undo.py
"""
import importlib.util, pathlib, sys
import bpy
import numpy as np
root=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('llt_undo',root/'__init__.py',submodule_search_locations=[str(root)])
addon=importlib.util.module_from_spec(spec); sys.modules[spec.name]=addon; spec.loader.exec_module(addon)
addon.register()
try:
    bpy.context.preferences.edit.use_global_undo=True
    # Initialize the memfile undo stack explicitly in background mode.
    assert bpy.ops.ed.undo_push(message='LLT initial state')=={'FINISHED'}
    bpy.ops.object.select_all(action='DESELECT')
    d=bpy.data.lattices.new('LLT undo lattice');d.points_u=d.points_v=d.points_w=3
    o=bpy.data.objects.new('LLT undo lattice',d);bpy.context.collection.objects.link(o)
    o.select_set(True);bpy.context.view_layer.objects.active=o;o.scale=(2,1,3)
    bpy.context.view_layer.update();assert bpy.ops.ed.undo_push(message='LLT object created')=={'FINISHED'}
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.lattice.select_all(action='SELECT')
    def snapshot(stage):
        # Never retain Blender RNA pointers across Undo/Redo.
        ob=bpy.context.active_object
        actual = (ob.name, ob.type, ob.mode) if ob is not None else None
        print(f'{stage}: active={actual}, context.mode={bpy.context.mode}', flush=True)
        assert ob is not None and ob.name=='LLT undo lattice' and ob.type=='LATTICE' and ob.mode=='EDIT', f'{stage}: unexpected active object or mode: {actual}'
        return np.array([tuple(p.co_deform) for p in ob.data.points]),[p.select for p in ob.data.points],tuple(ob.scale)
    before,selection,scale=snapshot('Before Circle');assert bpy.ops.ed.undo_push(message='LLT before operator')=={'FINISHED'}
    # Python operator calls default to undo=False. Opt in to the same
    # automatic undo handling as an interactive operator invocation.
    assert 'UNDO' in next(cls for cls in addon.OPERATORS if cls.tool=='CIRCLE').bl_options
    assert bpy.ops.lattice.universal_looptools_circle('EXEC_DEFAULT', True, plane='Z',custom_radius=True,radius=.75,protection='OFF')=={'FINISHED'}
    after,sel,s=snapshot('After Circle');assert not np.allclose(before,after);assert sel==selection and s==scale
    # No manual undo push after the operation: test its own UNDO flag.
    assert bpy.ops.ed.undo()=={'FINISHED'}
    q,sel,s=snapshot('After Undo');np.testing.assert_allclose(q,before,atol=1e-6);assert sel==selection and s==scale
    assert bpy.ops.ed.redo()=={'FINISHED'}
    q,sel,s=snapshot('After Redo');np.testing.assert_allclose(q,after,atol=1e-6);assert sel==selection and s==scale
    print('PASS: operator Undo/Redo with selection and scale in actual Blender',bpy.app.version_string)
finally:
    if bpy.context.object and bpy.context.object.mode=='EDIT':bpy.ops.object.mode_set(mode='OBJECT')
    addon.unregister()
