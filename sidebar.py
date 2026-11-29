# SPDX-License-Identifier: GPL-3.0-or-later
"""Original-style foldout sidebar; uses the same RNA properties as the operators."""
import bpy
from bpy.props import BoolProperty
from . import mesh_engine as mesh, lattice_engine as lattice, curve_engine as curve

LATTICE_ORDER = (6, 0, 1, 2, 8, 7, 3, 4, 5)
BINDINGS = []
for kind, operators in (('LATTICE', [lattice.OPERATORS[i] for i in LATTICE_ORDER]), ('CURVE', curve.OPERATORS)):
    for op in operators:
        name = 'universal_looptools_'+kind.lower()+'_'+op.tool.lower()
        props = dict(op.__annotations__)
        props['expanded'] = BoolProperty(name=op.bl_label, description=op.bl_description, default=False)
        cls = type('ULT_PG_'+kind.lower()+'_'+op.tool.lower(), (bpy.types.PropertyGroup,), {
            '__module__': __name__, '__annotations__': props,
            'tool': op.tool, 'option_names': getattr(op, 'option_names', ()),
        })
        BINDINGS.append((kind, name, cls, op))


class VIEW3D_PT_universal_looptools(bpy.types.Panel):
    bl_idname = 'VIEW3D_PT_universal_looptools'
    bl_label = 'Universal LoopTools'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Edit'

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return obj is not None and obj.mode == 'EDIT' and obj.type in {'MESH', 'LATTICE', 'CURVE'}

    def draw(self, context):
        if context.active_object.type == 'MESH':
            self.layout.operator_context = 'INVOKE_DEFAULT'
            mesh.VIEW3D_PT_tools_looptools.draw(self, context)
            return
        col = self.layout.column(align=True)
        for kind, name, cls, op in BINDINGS:
            if kind != context.active_object.type: continue
            settings = getattr(context.window_manager, name)
            row = col.split(factor=.15, align=True)
            row.prop(settings, 'expanded', text='', icon='DOWNARROW_HLT' if settings.expanded else 'RIGHTARROW')
            row.operator_context = 'EXEC_DEFAULT'
            button = row.operator(op.bl_idname)
            for prop in op.__annotations__:
                setattr(button, prop, getattr(settings, prop))
            if settings.expanded:
                box = col.column(align=True).box().column()
                if kind == 'LATTICE': lattice.draw_settings(box, settings, context)
                else: curve.draw_settings(box, settings, context)


CLASSES = tuple(item[2] for item in BINDINGS) + (VIEW3D_PT_universal_looptools,)
