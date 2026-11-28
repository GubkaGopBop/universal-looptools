# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional integration smoke test. Run only in a NEW Blender process:
blender --background --factory-startup --python-exit-code 1 --python test_blender.py
Extract archive first. This script creates a temporary lattice in a factory scene.
"""
import importlib.util, pathlib, sys
import bpy
import numpy as np
root=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('llt_smoke',root/'__init__.py',submodule_search_locations=[str(root)])
addon=importlib.util.module_from_spec(spec); sys.modules[spec.name]=addon; spec.loader.exec_module(addon)
addon.register()
try:
    bpy.ops.object.select_all(action='DESELECT')
    data=bpy.data.lattices.new('LLT smoke lattice'); data.points_u=5; data.points_v=5; data.points_w=5
    obj=bpy.data.objects.new('LLT smoke lattice',data); bpy.context.collection.objects.link(obj)
    obj.select_set(True); bpy.context.view_layer.objects.active=obj
    obj.scale=(2.,1.,3.)
    bpy.context.view_layer.update()
    matrix=np.array([list(r) for r in obj.matrix_world.to_3x3()])
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.lattice.select_all(action='SELECT')
    assert len(data.points)==125 and all(p.select for p in data.points)
    original=np.array([tuple(p.co_deform) for p in data.points])
    op=bpy.ops.lattice.universal_looptools_circle
    assert op('EXEC_DEFAULT',plane='Z',custom_radius=True,radius=1.0,lock_z=True)=={'FINISHED'}
    after=np.array([tuple(p.co_deform) for p in data.points]); assert not np.allclose(original,after)
    np.testing.assert_allclose(original[:,2],after[:,2],atol=1e-6)
    for w in range(5):
        ids=[w*25+v*5+u for v in range(5) for u in range(5) if u in (0,4) or v in (0,4)]
        ring=(after@matrix.T)[ids,:2]; np.testing.assert_allclose(np.linalg.norm(ring-ring.mean(axis=0),axis=1),1.,atol=1e-5)
    np.testing.assert_array_equal(obj.scale,(2.,1.,3.))
    # Bridge gap and selection preservation, in actual edit mode.
    bpy.ops.lattice.select_all(action='DESELECT')
    data.points[0].select=True; data.points[100].select=True
    p=np.array(data.points[100].co_deform); p[0]+=0.4; data.points[100].co_deform=tuple(p)
    a=np.array(data.points[0].co_deform); b=np.array(data.points[100].co_deform)
    assert bpy.ops.lattice.universal_looptools_bridge('EXEC_DEFAULT',axis='W')=={'FINISHED'}
    np.testing.assert_allclose(data.points[50].co_deform,(a+b)/2,atol=1e-6)
    assert [i for i,p in enumerate(data.points) if p.select]==[0,100]
    bpy.ops.object.mode_set(mode='OBJECT')
    np.testing.assert_allclose(data.points[50].co_deform,(a+b)/2,atol=1e-6)
    np.testing.assert_array_equal(obj.scale,(2.,1.,3.))
    # Exercise every operator on a reset non-uniformly scaled lattice.
    # Check actual RNA writeback, selection and Edit Mode persistence.
    configs = [
        ('CIRCLE', dict(plane='Z', custom_radius=True, radius=0.8), 'all'),
        ('CURVE', dict(axis='W', stride=2), 'row'),
        ('FLATTEN', dict(plane='Z', group='ALL'), 'row'),
        ('RELAX', dict(axis='W'), 'row'),
        ('SPACE', dict(axis='W'), 'row'),
        ('STRAIGHTEN', dict(axis='W'), 'row'),
        ('BRIDGE', dict(axis='W'), 'ends'),
        ('LOFT', dict(axis='W'), 'anchors'),
    ]
    for tool, kwargs, selection in configs:
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.lattice.select_all(action='DESELECT')
        source=np.array(original,copy=True)
        # Offset the middle points of one W row to produce a nontrivial target.
        source[25,0]+=0.31; source[50,1]-=0.19; source[75,0]-=0.24
        ids={'all':list(range(125)), 'row':[0,25,50,75,100],
             'ends':[0,100], 'anchors':[0,50,100]}[selection]
        for i,p in enumerate(data.points):
            p.co_deform=tuple(source[i]); p.select=i in ids
        source=np.array([tuple(p.co_deform) for p in data.points])
        op=getattr(bpy.ops.lattice,'universal_looptools_'+tool.lower())
        assert op('EXEC_DEFAULT',protection='OFF',**kwargs)=={'FINISHED'},tool
        actual=np.array([tuple(p.co_deform) for p in data.points])
        assert np.isfinite(actual).all() and not np.allclose(source,actual),tool
        # All tools preserve selection, and gap tools keep their anchors.
        assert [i for i,p in enumerate(data.points) if p.select]==ids,tool
        if selection in ('ends','anchors'):
            np.testing.assert_array_equal(actual[ids],source[ids])
        bpy.ops.object.mode_set(mode='OBJECT')
        np.testing.assert_allclose([tuple(p.co_deform) for p in data.points],actual,atol=1e-6)
        np.testing.assert_array_equal(obj.scale,(2.,1.,3.))
    # Guide object conversion, world placement, and selected row only.
    guide_data=bpy.data.meshes.new('LLT guide data')
    guide_data.from_pydata([(0,0,0),(1,0,0),(1,1,0)],[(0,1),(1,2)],[])
    guide_data.update(); guide=bpy.data.objects.new('LLT guide',guide_data)
    bpy.context.collection.objects.link(guide); guide.location=(0.4,0.2,0.1)
    guide.scale=(2,2,1); bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.lattice.select_all(action='DESELECT')
    ids=[0,1,2,3,4]
    for i,p in enumerate(data.points): p.co_deform=tuple(original[i]); p.select=i in ids
    pre=np.array([tuple(p.co_deform) for p in data.points])
    assert bpy.ops.lattice.universal_looptools_gstretch('EXEC_DEFAULT',guide_name=guide.name,axis='U',protection='OFF')=={'FINISHED'}
    after=np.array([tuple(p.co_deform) for p in data.points]); world=after@matrix.T
    # Auto direction chooses the closer endpoints, which for this row is forward.
    expected=np.array([(0,0,0),(1,0,0),(2,0,0),(2,1,0),(2,2,0)])+[.4,.2,.1]
    np.testing.assert_allclose(world[ids],expected,atol=2e-6)
    np.testing.assert_array_equal(pre[5:],after[5:])
    assert [i for i,p in enumerate(data.points) if p.select]==ids
    bpy.ops.object.mode_set(mode='OBJECT')
    # A legacy Curve with a single open POLY spline is also a valid guide.
    cd=bpy.data.curves.new('LLT curve guide','CURVE');cd.dimensions='3D'
    spline=cd.splines.new('POLY');spline.points.add(2)
    for i,co in enumerate([(0,0,0,1),(1,0,0,1),(1,1,0,1)]):spline.points[i].co=co
    curve=bpy.data.objects.new('LLT curve guide',cd);bpy.context.collection.objects.link(curve)
    curve.location=guide.location;curve.scale=guide.scale;bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.lattice.select_all(action='DESELECT')
    for i,p in enumerate(data.points):p.co_deform=tuple(original[i]);p.select=i in ids
    assert bpy.ops.lattice.universal_looptools_gstretch('EXEC_DEFAULT',guide_name=curve.name,axis='U',protection='OFF')=={'FINISHED'}
    actual=np.array([tuple(p.co_deform) for p in data.points])@matrix.T
    np.testing.assert_allclose(actual[ids],expected,atol=2e-6)
    bpy.ops.object.mode_set(mode='OBJECT')
    # Reset to the rest cage and test dependent modifier evaluation in Edit Mode.
    for i,p in enumerate(data.points): p.co_deform=tuple(original[i])
    mesh=bpy.data.meshes.new('LLT modifier probe'); mesh.from_pydata([(.2,.15,.25)],[],[]); mesh.update()
    probe=bpy.data.objects.new('LLT modifier probe',mesh); bpy.context.collection.objects.link(probe)
    mod=probe.modifiers.new('LLT deformation','LATTICE'); mod.object=obj
    def evaluated_probe():
        bpy.context.view_layer.update()
        ev=probe.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return np.array(tuple(ev.data.vertices[0].co))
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.lattice.select_all(action='SELECT')
    before_probe=evaluated_probe()
    assert bpy.ops.lattice.universal_looptools_flatten('EXEC_DEFAULT',plane='Z',group='ALL',protection='OFF')=={'FINISHED'}
    after_probe=evaluated_probe(); assert not np.allclose(before_probe,after_probe),'Lattice modifier did not update in Edit Mode'
    bpy.ops.object.mode_set(mode='OBJECT')
    np.testing.assert_allclose(evaluated_probe(),after_probe,atol=2e-6)
    # Editing a non-Basis key must preserve Basis and other keys. A locked
    # active key must cancel before writing any control points.
    for i,p in enumerate(data.points): p.co_deform=tuple(original[i])
    basis=obj.shape_key_add(name='Basis',from_mix=False)
    other=obj.shape_key_add(name='Other',from_mix=False)
    key=obj.shape_key_add(name='LLT edit key',from_mix=False)
    obj.active_shape_key_index=2; key.value=1.0
    basis_before=np.array([tuple(p.co) for p in basis.data]); other_before=np.array([tuple(p.co) for p in other.data])
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.lattice.select_all(action='SELECT')
    pre=np.array([tuple(p.co_deform) for p in data.points]); key.lock_shape=True
    assert bpy.ops.lattice.universal_looptools_flatten('EXEC_DEFAULT',plane='Z',group='ALL',protection='OFF')=={'CANCELLED'}
    np.testing.assert_array_equal([tuple(p.co_deform) for p in data.points],pre)
    key.lock_shape=False
    assert bpy.ops.lattice.universal_looptools_flatten('EXEC_DEFAULT',plane='Z',group='ALL',protection='OFF')=={'FINISHED'}
    after=np.array([tuple(p.co_deform) for p in data.points]); assert not np.allclose(pre,after)
    bpy.ops.object.mode_set(mode='OBJECT')
    np.testing.assert_array_equal([tuple(p.co) for p in basis.data],basis_before)
    np.testing.assert_array_equal([tuple(p.co) for p in other.data],other_before)
    np.testing.assert_allclose([tuple(p.co) for p in key.data],after,atol=2e-6)
    print('PASS: Gstretch mesh guide, modifier refresh, shape key lock and isolation')
    print('PASS: all eight operators, selection, scale and Edit Mode persistence')
    print('PASS: actual Blender',bpy.app.version_string,'operator registration, Circle Z, axis lock, Bridge and Edit Mode persistence')
finally:
    if bpy.context.object and bpy.context.object.mode=='EDIT': bpy.ops.object.mode_set(mode='OBJECT')
    addon.unregister()

# Verify registration can be repeated after a clean disable.
addon.register(); addon.unregister()
print("PASS: re-registration")
