# SPDX-License-Identifier: GPL-3.0-or-later
"""Fresh-process tests for Curve integration and attribute preservation."""
import bpy, importlib.util, sys, math
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('ult_curve_test',root/'__init__.py',submodule_search_locations=[str(root)])
a=importlib.util.module_from_spec(spec);sys.modules[spec.name]=a;spec.loader.exec_module(a);a.register()

def fixture(kind, cyclic=False):
    if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    data=bpy.data.curves.new('Curve test','CURVE');data.dimensions='3D'
    spline=data.splines.new(kind);pts=spline.bezier_points if kind=='BEZIER' else spline.points;pts.add(4)
    for i,p in enumerate(pts):
        co=(math.cos(i*math.tau/5)*2,math.sin(i*math.tau/5),.2*(i%2))
        p.co=co if kind=='BEZIER' else (*co,1+i*.1)
        p.radius=.5+i*.1;p.tilt=i*.05
        if kind=='BEZIER':
            p.handle_left_type=p.handle_right_type='FREE';p.handle_left=np.array(co)-(.1,0,0);p.handle_right=np.array(co)+(.1,0,0);p.select_control_point=True
        else:p.select=True
    spline.use_cyclic_u=cyclic
    obj=bpy.data.objects.new('Curve test',data);bpy.context.collection.objects.link(obj);obj.select_set(True);bpy.context.view_layer.objects.active=obj;obj.scale=(-2,1,3)
    bpy.ops.object.mode_set(mode='EDIT');bpy.context.view_layer.update()
    spline=obj.data.splines[0]
    pts=spline.bezier_points if kind=='BEZIER' else spline.points
    return obj,spline,pts

def attrs(pts):return [(p.radius,p.tilt,tuple(p.co)[3:] if len(p.co)==4 else (p.handle_left_type,p.handle_right_type)) for p in pts]
def coords(pts):return np.array([tuple(p.co)[:3] for p in pts])

try:
    bpy.context.preferences.edit.use_global_undo=True
    bpy.ops.ed.undo_push(message='initial')
    for kind in ('BEZIER','POLY','NURBS'):
        for tool in ('circle','flatten','relax','space','straighten'):
            obj,spline,pts=fixture(kind);before=attrs(pts);before_coords=coords(pts).copy()
            offsets=[(np.array(p.handle_left)-p.co,np.array(p.handle_right)-p.co) for p in pts] if kind=='BEZIER' else None
            assert getattr(bpy.ops.curve,'universal_looptools_'+tool)('INVOKE_DEFAULT',True)=={'FINISHED'},(kind,tool)
            spline=bpy.context.object.data.splines[0];pts=spline.bezier_points if kind=='BEZIER' else spline.points
            assert not np.allclose(coords(pts),before_coords),(kind,tool,'no movement')
            assert attrs(pts)==before and len(pts)==5 and np.isfinite(coords(pts)).all()
            if offsets:
                for p,(l,r) in zip(pts,offsets):
                    np.testing.assert_allclose(np.array(p.handle_left)-p.co,l,atol=1e-6);np.testing.assert_allclose(np.array(p.handle_right)-p.co,r,atol=1e-6)
            print('PASS:',kind,tool)
    for kind in ('BEZIER','POLY','NURBS'):
        obj,spline,pts=fixture(kind,True)
        assert bpy.ops.curve.universal_looptools_space()=={'FINISHED'}
        before=coords(pts).copy()
        assert bpy.ops.curve.universal_looptools_straighten()=={'CANCELLED'}
        np.testing.assert_array_equal(coords(pts),before)
        spline.use_cyclic_u=False
        if kind=='BEZIER':pts[4].select_control_point=False
        else:pts[4].select=False
        pts[0].hide=True;before=coords(pts).copy()
        assert bpy.ops.curve.universal_looptools_relax()=={'FINISHED'}
        np.testing.assert_array_equal(coords(pts)[[0,4]],before[[0,4]])
        print('PASS: cyclic and hidden/unselected',kind)
    obj,spline,pts=fixture('POLY')
    before=coords(pts).copy();bpy.ops.ed.undo_push(message='before Curve Circle')
    assert bpy.ops.curve.universal_looptools_circle('EXEC_DEFAULT',True)=={'FINISHED'}
    after=coords(bpy.context.object.data.splines[0].points).copy();assert not np.allclose(before,after)
    bpy.ops.ed.undo();np.testing.assert_allclose(coords(bpy.context.object.data.splines[0].points),before,atol=1e-6)
    bpy.ops.ed.redo();np.testing.assert_allclose(coords(bpy.context.object.data.splines[0].points),after,atol=1e-6)
    obj=bpy.context.object;pts=obj.data.splines[0].points
    print('PASS: actual Curve Undo/Redo')
    # Actual menu hook, no duplicate, no sidebar.
    hook=bpy.types.VIEW3D_MT_edit_curve_context_menu
    assert hook.draw._draw_funcs.count(a.context_menu)==1
    assert not hasattr(bpy.types,'VIEW3D_PT_universal_looptools')
    assert a.mode(bpy.context)=='CURVE'
    bpy.ops.object.mode_set(mode='OBJECT');obj.shape_key_add(name='Basis')
    bpy.ops.object.mode_set(mode='EDIT');before=coords(pts).copy()
    assert bpy.ops.curve.universal_looptools_space()=={'CANCELLED'}
    np.testing.assert_array_equal(coords(pts),before)
    print('PASS: shape-key guard, Curve mode routing and menu registration')
finally:a.unregister()
a.register();a.unregister()
print('PASS: Curve re-registration cleanup')
