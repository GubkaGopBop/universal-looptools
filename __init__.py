# SPDX-License-Identifier: GPL-3.0-or-later
"""Universal LoopTools: separate Mesh and Lattice engines, one native interface."""
import bpy
from bpy.props import PointerProperty
from . import mesh_engine as mesh
from . import lattice_engine as lattice
from . import translations

bl_info = {'name':'Universal LoopTools','author':'Bart Crouch, Vladimir Spivak (Mesh); Lattice LoopTools contributors',
           'version':(1,0,0),'blender':(4,5,4),'location':'View3D > Sidebar > LoopTools',
           'description':'Mesh and lattice editing tools','category':'Mesh'}


def mode(context):
    obj = context.active_object
    if obj is None or obj.mode != 'EDIT':
        return None
    if obj.type == 'MESH' and context.mode == 'EDIT_MESH':
        return 'MESH'
    if obj.type == 'LATTICE' and context.mode == 'EDIT_LATTICE':
        return 'LATTICE'
    return None


class VIEW3D_PT_universal_looptools(bpy.types.Panel):
    bl_idname = 'VIEW3D_PT_universal_looptools'
    bl_label = 'Universal LoopTools'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'LoopTools'

    @classmethod
    def poll(cls, context):
        return mode(context) is not None

    def draw(self, context):
        if mode(context) == 'MESH':
            self.layout.label(text='Mesh', icon='MESH_DATA')
            self.layout.operator_context = 'INVOKE_DEFAULT'
            mesh.VIEW3D_PT_tools_looptools.draw(self, context)
            self.layout.label(text='F9: adjust last operation', icon='INFO')
        elif mode(context) == 'LATTICE':
            self.layout.label(text='Lattice', icon='LATTICE_DATA')
            lattice.LATTICE_PT_universal_looptools_internal.draw(self, context)


class VIEW3D_MT_universal_looptools_mesh(bpy.types.Menu):
    bl_idname = 'VIEW3D_MT_universal_looptools_mesh'
    bl_label = 'Universal LoopTools'

    def draw(self, context):
        self.layout.operator_context = 'INVOKE_DEFAULT'
        mesh.VIEW3D_MT_edit_mesh_looptools.draw(self, context)


def mesh_menu(self, context):
    if mode(context) == 'MESH':
        self.layout.menu(VIEW3D_MT_universal_looptools_mesh.bl_idname)


# Mesh caches are global in the original upstream code. Clear on history changes and file load.
@bpy.app.handlers.persistent
def clear_mesh_cache(*args):
    mesh.looptools_cache.clear()


_cleanup = []


def _rollback():
    errors = []
    while _cleanup:
        try:
            _cleanup.pop()()
        except Exception as exc:
            errors.append(str(exc))
    if errors:
        print('Universal LoopTools cleanup:', '; '.join(errors))


def register():
    if _cleanup:
        return
    lattice.compat.check_api(bpy)
    if hasattr(bpy.types.WindowManager, 'universal_looptools_mesh'):
        raise RuntimeError('Universal LoopTools is already registered.')
    try:
        # Lattice has its own catalog. Register only mesh-specific messages here.
        bpy.app.translations.register(__name__, translations.CATALOG)
        _cleanup.append(lambda: bpy.app.translations.unregister(__name__))
        for cls in mesh.CLASSES:
            bpy.utils.register_class(cls)
            _cleanup.append(lambda cls=cls: bpy.utils.unregister_class(cls))
        bpy.types.WindowManager.universal_looptools_mesh = PointerProperty(type=mesh.ULT_PG_mesh_settings)
        _cleanup.append(lambda: delattr(bpy.types.WindowManager, 'universal_looptools_mesh'))
        lattice.register()
        _cleanup.append(lattice.unregister)
        for cls in (VIEW3D_PT_universal_looptools, VIEW3D_MT_universal_looptools_mesh):
            bpy.utils.register_class(cls)
            _cleanup.append(lambda cls=cls: bpy.utils.unregister_class(cls))
        menu = bpy.types.VIEW3D_MT_edit_mesh_context_menu
        menu.append(mesh_menu)
        _cleanup.append(lambda: menu.remove(mesh_menu))
        for handlers in (bpy.app.handlers.undo_post, bpy.app.handlers.redo_post, bpy.app.handlers.load_post):
            handlers.append(clear_mesh_cache)
            _cleanup.append(lambda handlers=handlers: handlers.remove(clear_mesh_cache))
    except Exception:
        _rollback()
        raise


def unregister():
    _rollback()
    clear_mesh_cache()
