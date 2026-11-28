# SPDX-License-Identifier: GPL-3.0-or-later
"""Lattice LoopTools: edit existing control points, never change lattice topology."""
import math
import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty
from . import compatibility as compat
from . import translations
from . import geometry as geo
from . import guide as guides
from . import transform as metric
import numpy as np

bl_info = {'name':'Lattice LoopTools','author':'OpenAI','version':(2,5,0),'blender':compat.MIN_BLENDER,'location':'View3D > Sidebar > Lattice Tools','description':'LoopTools-inspired operations for lattice control points','category':'Lattice'}

AXIS_ITEMS = [('AUTO','Auto','Follow selected chains; for interpolation detect the unique gap direction'),('U','U','Along U rows'),('V','V','Along V rows'),('W','W','Along W rows')]
GROUP_ITEMS = [('AUTO','Connected','Separate connected selections'),('ALL','All selected','Fit all selected points together'),('U','U slices','Fit each constant-U cross-section'),('V','V slices','Fit each constant-V cross-section'),('W','W slices','Fit each constant-W cross-section')]
INTERP_ITEMS = [('CUBIC','Cubic','Natural cubic interpolation'),('LINEAR','Linear','Piecewise linear interpolation')]


def active_lattice(context):
    obj=context.active_object
    return obj if obj and obj.type=='LATTICE' and obj.mode=='EDIT' else None


class LatticeToolBase:
    @classmethod
    def poll(cls, context):
        return active_lattice(context) is not None

    @classmethod
    def description(cls, context, properties):
        # Quick axis buttons need distinct tooltips; Blender controls translation.
        message = cls.bl_description
        if cls.tool == 'CIRCLE':
            message = {'X':'Round YZ sections.', 'Y':'Round XZ sections.',
                       'Z':'Round XY sections.'}.get(getattr(properties, 'plane', 'AUTO'), message)
        return bpy.app.translations.pgettext_tip(message)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=380)

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        obj = active_lattice(context)
        if obj:
            row = layout.row()
            row.label(text='Selected')
            row.label(text=str(sum(p.select for p in obj.data.points)), translate=False)
        # Keep the commonly used controls visible; advanced settings remain editable.
        advanced = {'group', 'strict_perimeter', 'interior', 'fit', 'angle'} if self.tool == 'CIRCLE' else set()
        def draw_option(parent, name):
            if name == 'radius' and not self.custom_radius: return
            if name == 'stride' and self.anchors: return
            if name in ('interior', 'strict_perimeter') and not self.perimeter_only: return
            if name == 'guide_name': parent.prop_search(self, name, bpy.data, 'objects')
            else: parent.prop(self, name)
        col = layout.column(align=True)
        for name in self.option_names:
            if name not in advanced: draw_option(col, name)
        layout.separator()
        col = layout.column(align=True)
        col.prop(self, 'space')
        col.prop(self, 'influence')
        row = col.row(align=True)
        row.label(text='Lock axes')
        for a in 'xyz': row.prop(self, 'lock_'+a, text=a.upper(), toggle=True)
        layout.prop(self, 'show_advanced', text='Advanced', toggle=True)
        if self.show_advanced:
            col = layout.box().column(align=True)
            for name in self.option_names:
                if name in advanced: draw_option(col, name)
            col.prop(self, 'protection')
            col.prop(self, 'strict_groups')
        if self.tool == 'CIRCLE':
            layout.label(text='Use 3 or more points per side.', icon='INFO')
        if self.tool == 'GSTRETCH':
            layout.label(text='Select one open row and an open guide.', icon='INFO')
        if self.tool in ('BRIDGE', 'LOFT') or (self.tool == 'CURVE' and self.anchors):
            layout.label(text='Select anchors; gaps move.', icon='INFO')
            layout.label(text='Reveal hidden points (Alt-H).')
        if obj and obj.data.use_outside:
            layout.label(text='Outside: interior follows surface.', icon='INFO')
        if obj and obj.data.shape_keys:
            layout.label(text='Editing active shape key.', icon='INFO')

    def execute(self, context):
        obj=active_lattice(context)
        if obj is None: return {'CANCELLED'}
        data=obj.data
        key=obj.active_shape_key
        if key is not None and getattr(key,'lock_shape',False):
            self.report({'WARNING'},'Active shape key is locked. Unlock it before editing.'); return {'CANCELLED'}
        points=data.points
        dims=(data.points_u,data.points_v,data.points_w)
        if len(points)!=math.prod(dims):
            self.report({'ERROR'},'Lattice resolution mismatch. Exit and re-enter Edit Mode before retrying.'); return {'CANCELLED'}
        coords=[tuple(p.co_deform) for p in points]
        selected=[i for i,p in enumerate(points) if p.select]
        opts={name:getattr(self,name) for name in self.option_names}
        if self.tool=='CIRCLE' and not self.custom_radius: opts['radius']=0.0
        try:
            # Constraints and parent transformations are included in the evaluated matrix.
            evaluated=obj.evaluated_get(context.evaluated_depsgraph_get())
            matrix=np.array([list(row) for row in evaluated.matrix_world.to_3x3()],dtype=float)
            if self.tool=='GSTRETCH':
                name=opts.pop('guide_name'); guide=bpy.data.objects.get(name)
                if guide is None or guide.type not in {'CURVE','MESH'} or guide==obj:
                    raise geo.ToolError('Choose a Curve or Mesh guide object in the Guide field.')
                dg=context.evaluated_depsgraph_get(); ev=guide.evaluated_get(dg)
                mesh=ev.to_mesh()
                try:
                    if mesh is None or len(mesh.polygons): raise geo.ToolError('Guide must contain edges only; remove curve bevel/fill or mesh faces.')
                    path=guides.ordered_chain([tuple(v.co) for v in mesh.vertices],[tuple(e.vertices) for e in mesh.edges])
                    # Subtract world translations before adding local guide offsets;
                    # avoid float32 cancellation for large scene coordinates.
                    gm=np.array([list(r) for r in ev.matrix_world],dtype=float)
                    lm=np.array([list(r) for r in evaluated.matrix_world],dtype=float)
                    metric.basis(matrix,'WORLD')  # singular transforms cannot map a world guide
                    relative=path@gm[:3,:3].T+(gm[:3,3]-lm[:3,3])
                    opts['guide']=np.linalg.solve(matrix,relative.T).T
                finally: ev.to_mesh_clear()
            updates,warnings=metric.calculate(dims,coords,selected,data.use_outside,self.tool,matrix,
                space=self.space,influence=self.influence,locks=(self.lock_x,self.lock_y,self.lock_z),
                protection=self.protection,strict_groups=self.strict_groups,**opts)
        except (geo.ToolError, ValueError, np.linalg.LinAlgError, FloatingPointError, RuntimeError) as e:
            self.report({'WARNING'},str(e)); return {'CANCELLED'}
        if not updates:
            msg='No changes: already matches target, or Influence/axis locks prevent movement.'
            if self.tool=='CIRCLE': msg+=' For round edges, use at least 3 points per section side.'
            if warnings: msg+=' '+warnings[0]
            self.report({'INFO'},msg); return {'CANCELLED'}
        applied=[]
        try:
            for i,new in updates.items():
                applied.append(i); points[i].co_deform=new
        except (RuntimeError, ValueError, TypeError, OverflowError) as e:
            for i in applied: points[i].co_deform=coords[i]
            data.update_tag(); self.report({'ERROR'},str(e)); return {'CANCELLED'}
        data.update_tag()
        if hasattr(data,'update_gpu_tag'): data.update_gpu_tag()
        obj.update_tag(refresh={'DATA'})
        if context.screen:
            for area in context.screen.areas:
                if area.type=='VIEW_3D': area.tag_redraw()
        if warnings:
            self.report({'WARNING'},f'Moved {len(updates)} points; {len(warnings)} warning(s): {warnings[0]}')
        else:
            self.report({'INFO'},f'Moved {len(updates)} lattice points')
        return {'FINISHED'}


def axis(multi=False): return EnumProperty(name='Direction',description='Choose the lattice row direction',items=AXIS_ITEMS+([('ALL','All axes','Process U, V and W rows; combine changes at intersections')] if multi else []),default='AUTO')
def group(): return EnumProperty(name='Group by',description='Choose how selected points are grouped',items=GROUP_ITEMS,default='AUTO')
def interpolation(): return EnumProperty(name='Interpolation',description='Choose a smooth or linear path',items=INTERP_ITEMS,default='CUBIC')
def regular(): return BoolProperty(name='Regular',description='Distribute points evenly',default=True)

def operator(tool, label, description, props):
    annotations=dict(props)
    annotations.update(show_advanced=BoolProperty(name='Advanced',description='Show additional settings',default=False,options={'SKIP_SAVE'}),
                       protection=EnumProperty(name='Cage protection',description='Choose how to handle risky cage deformations',items=[('WARN','Warn','Warn about newly collapsed or inverted cells without blocking'),('BLOCK','Block','Cancel before writing if potential cell collapse or inversion is detected'),('OFF','Off','Skip cell diagnostics'),('WARN_DEEP','Warn + boundary','Also check non-adjacent boundary triangle contacts'),('BLOCK_DEEP','Block + boundary','Cancel on new contacts or incomplete boundary check')],default='WARN'),
                       strict_groups=BoolProperty(name='All groups must succeed',description='Cancel the whole operation if a processed section or row fails',default=False),
                       space=EnumProperty(name='Coordinate Space',description='Scaled Object compensates full object and parent transforms without applying scale',items=[('SCALED','Scaled Object','Object-oriented axes; actual scene distances (recommended)'),('LOCAL','Local (Raw)','Raw lattice coordinates; ignores object scale'),('WORLD','World','Global XYZ axes and actual scene distances; slices still follow lattice topology')],default='SCALED'),
                       influence=FloatProperty(name='Influence',description='Blend between original and target positions',default=100,min=0,max=100,subtype='PERCENTAGE'),
                       lock_x=BoolProperty(name='Lock X',description='Keep X unchanged in the chosen coordinate space',default=False),
                       lock_y=BoolProperty(name='Lock Y',description='Keep Y unchanged in the chosen coordinate space',default=False),
                       lock_z=BoolProperty(name='Lock Z',description='Keep Z unchanged in the chosen coordinate space',default=False))
    return type('LATTICE_OT_universal_looptools_'+tool.lower(),(LatticeToolBase,bpy.types.Operator),{
        '__module__':__name__,'__annotations__':annotations,'bl_idname':'lattice.universal_looptools_'+tool.lower(),
        'bl_label':label,'bl_description':description,'bl_options':{'REGISTER','UNDO'},
        'tool':tool,'option_names':tuple(props)})

OPERATORS=(
    operator('CIRCLE','Circle','Round selected points into a circle.',{
        'plane':EnumProperty(name='Circle axis',description='Normal in chosen coordinate space; X/Y/Z automatically process U/V/W topology slices',items=[('AUTO','Auto sections','Infer sections from lattice topology; prefer Z on full volumes'),('BEST','Best fit','Fit a plane to the selected points'),('X','X','Circle in YZ plane of chosen space'),('Y','Y','Circle in XZ plane of chosen space'),('Z','Z','Circle in XY plane of chosen space')],default='AUTO'),
        'group':EnumProperty(name='Group by',description='Choose how selected points are grouped',items=[('AUTO','Auto','Infer topology slices or use explicit circle axis')]+GROUP_ITEMS[1:],default='AUTO'),
        'perimeter_only':BoolProperty(name='Perimeter only',description='Fit the rectangular border instead of pulling interior points onto the circle',default=True),
        'strict_perimeter':BoolProperty(name='Strict perimeter',description='Reject ambiguous branched sections without a complete rectangular border',default=True),
        'interior':EnumProperty(name='Interior',description='Choose how interior points follow the border',items=[('FOLLOW','Follow border','Blend perimeter displacement into selected interior points'),('KEEP','Keep','Leave interior points unchanged')],default='FOLLOW'),
        'fit':EnumProperty(name='Fit',description='Choose how the circle radius is calculated',items=[('BEST','Best fit','Geometric least-squares fit'),('INSIDE','Fit inside','Smallest radial distance from centroid'),('OUTSIDE','Fit outside','Largest radial distance from centroid'),('MEAN','Mean radius','Average distance from centroid')],default='BEST'),
        'regular':regular(),'flatten':BoolProperty(name='Flatten',default=True,description='Project points onto fitted plane'),
        'custom_radius':BoolProperty(name='Custom radius',description='Set the radius manually',default=False),
        'radius':FloatProperty(name='Radius',description='Circle radius in the chosen coordinate space',default=1,min=1e-30,soft_max=1000,unit='LENGTH'),
        'angle':FloatProperty(name='Angle',description='Rotate points around the circle center',default=0,subtype='ANGLE')}),
    operator('CURVE','Curve','Shape rows into a smooth curve.',{
        'axis':axis(),'interpolation':interpolation(),
        'anchors':BoolProperty(name='Selected anchors',description='Keep selected anchors fixed and move unselected points between them',default=False),
        'stride':IntProperty(name='Anchor step',description='Keep every Nth selected point fixed',default=2,min=2,max=64)}),
    operator('FLATTEN','Flatten','Align selected points to a plane.',{
        'group':group(),'plane':EnumProperty(name='Plane normal',description='Choose the perpendicular axis of the plane',items=[('BEST','Best fit','Least-squares plane'),('X','X','YZ plane of chosen space'),('Y','Y','XZ plane of chosen space'),('Z','Z','XY plane of chosen space')],default='BEST')}),
    operator('RELAX','Relax','Smooth points while keeping row ends fixed.',{
        'axis':axis(True),'iterations':IntProperty(name='Iterations',description='Number of smoothing passes',default=3,min=1,max=100,soft_max=20),
        'strength':FloatProperty(name='Strength',description='Smoothing strength per pass',default=0.5,min=0,max=1,subtype='FACTOR')}),
    operator('SPACE','Space','Evenly space points along their path.',{'axis':axis(True)}),
    operator('STRAIGHTEN','Straighten','Align rows between their endpoints.',{'axis':axis(True),'regular':regular()}),
    operator('BRIDGE','Bridge','Fill gaps between selected anchors.',{'axis':axis()}),
    operator('LOFT','Loft','Create smooth transitions between anchors.',{'axis':axis(),'interpolation':interpolation()}),
    operator('GSTRETCH','Gstretch','Fit one open row to a Curve or Mesh guide.',{'guide_name':StringProperty(name='Guide',description='Choose a Curve or Mesh with one open edge chain'), 'axis':axis(), 'method':EnumProperty(name='Method',description='Choose how points follow the guide',items=[('EVEN','Spread evenly','Equal arclength spacing'),('SPREAD','Spread','Preserve relative spacing'),('PROJECT','Project','Closest points with monotone row order')],default='EVEN'), 'reverse':BoolProperty(name='Reverse guide',description='Follow the guide in reverse order',default=False)}),
)


class LATTICE_PT_universal_looptools_internal(bpy.types.Panel):
    bl_label='Universal LoopTools'
    bl_idname='LATTICE_PT_universal_looptools_internal'
    bl_space_type='VIEW_3D'; bl_region_type='UI'; bl_category='Lattice Tools'
    @classmethod
    def poll(cls,context): return active_lattice(context) is not None
    def draw(self, context):
        layout = self.layout
        obj = active_lattice(context); d = obj.data
        selected = sum(p.select for p in d.points)
        row = layout.row(align=True)
        row.label(text='Selected')
        row.label(text=f'{selected} / {len(d.points)}', translate=False)
        row = layout.row(align=True)
        row.label(text='Resolution')
        row.label(text=f'{d.points_u} × {d.points_v} × {d.points_w}', translate=False)
        if not selected: layout.label(text='Select control points.', icon='INFO')
        if d.users > 1: layout.label(text='Shared data', icon='INFO')
        if d.use_outside: layout.label(text='Outside enabled', icon='INFO')
        key = obj.active_shape_key
        locked = key is not None and getattr(key, 'lock_shape', False)
        if locked: layout.label(text='Shape key locked', icon='LOCKED')
        tools = layout.column()
        tools.operator_context = 'INVOKE_DEFAULT'
        tools.enabled = bool(selected) and not locked
        col = tools.column(align=True)
        col.label(text='Shape')
        col.operator(OPERATORS[0].bl_idname)
        row = col.row(align=True)
        for a in 'XYZ':
            props = row.operator(OPERATORS[0].bl_idname, text=a)
            props.plane = a; props.group = 'AUTO'
        for i in (1, 2, 5): col.operator(OPERATORS[i].bl_idname)
        col = tools.column(align=True)
        col.label(text='Spacing')
        for i in (3, 4): col.operator(OPERATORS[i].bl_idname)
        col = tools.column(align=True)
        col.label(text='Between anchors')
        for i in (6, 7): col.operator(OPERATORS[i].bl_idname)
        col = tools.column(align=True)
        col.label(text='Guide tools')
        col.operator(OPERATORS[8].bl_idname)
        layout.separator()
        layout.label(text='F9: adjust last operation', icon='INFO')


class LATTICE_MT_universal_looptools(bpy.types.Menu):
    bl_label='Universal LoopTools'
    bl_idname='LATTICE_MT_universal_looptools'
    def draw(self,context):
        self.layout.operator_context='INVOKE_DEFAULT'
        for i,op in enumerate(OPERATORS):
            if i==6: self.layout.separator()
            self.layout.operator(op.bl_idname)


def menu_draw(self,context):
    if active_lattice(context):
        self.layout.separator()
        self.layout.menu(LATTICE_MT_universal_looptools.bl_idname)

CLASSES=(*OPERATORS,LATTICE_MT_universal_looptools)
MENUS=('VIEW3D_MT_edit_lattice','VIEW3D_MT_edit_lattice_context_menu')

_registered_menus = []

def register(menus=True):
    compat.check_api(bpy)
    registered=[]; appended=[]; translated=False
    try:
        bpy.app.translations.register(__name__, translations.CATALOG); translated=True
        for cls in CLASSES:
            bpy.utils.register_class(cls); registered.append(cls)
        for name in MENUS if menus else ():
            menu=getattr(bpy.types,name,None)
            if menu:
                menu.append(menu_draw); appended.append(menu)
        _registered_menus[:] = appended
    except Exception:
        # Avoid leaving half-registered operators after a failed enable.
        for menu in reversed(appended): menu.remove(menu_draw)
        for cls in reversed(registered): bpy.utils.unregister_class(cls)
        if translated: bpy.app.translations.unregister(__name__)
        raise

def unregister():
    for menu in reversed(_registered_menus):
        menu.remove(menu_draw)
    _registered_menus.clear()
    for cls in reversed(CLASSES): bpy.utils.unregister_class(cls)
    bpy.app.translations.unregister(__name__)

if __name__=='__main__': register()
