# SPDX-License-Identifier: GPL-3.0-or-later
"""Native Curve operators; existing Mesh and Lattice algorithms are untouched."""
import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty, IntProperty
from .lattice_engine import geometry as geo
from .lattice_engine.transform import basis


def runs(mask, cyclic):
    n = len(mask)
    if n and all(mask):
        return [(list(range(n)), cyclic)]
    # Start after an unselected point so a cyclic run can cross index zero.
    order = list(range(n))
    if cyclic and n:
        start = next((i for i, value in enumerate(mask) if not value), 0)
        order = [(start + i) % n for i in range(n)]
    result, current = [], []
    for i in order:
        if mask[i]: current.append(i)
        elif current:
            result.append((current, False)); current = []
    if current: result.append((current, False))
    return result


def calculate(points, tool, closed, iterations=3, strength=.5):
    p = np.asarray(points, dtype=float)
    if p.ndim != 2 or p.shape[1] != 3 or len(p) < 3 or not np.isfinite(p).all():
        raise ValueError('Select at least three adjacent control points.')
    if tool == 'CIRCLE':
        return geo.circle(p, order=list(range(len(p))))
    if tool == 'FLATTEN':
        center, normal, _, _ = geo.plane(p)
        return p - np.outer((p-center) @ normal, normal)
    if tool == 'SPACE': return geo.space(p, closed)
    if tool == 'STRAIGHTEN':
        if closed: raise ValueError('Straighten needs an open selection.')
        return np.linspace(p[0], p[-1], len(p))
    if tool == 'RELAX':
        q = p.copy()
        for _ in range(iterations):
            target = (np.roll(q, 1, axis=0) + np.roll(q, -1, axis=0)) / 2
            if not closed: target[[0, -1]] = q[[0, -1]]
            q += strength * (target-q)
        return q
    raise ValueError('Unknown Curve tool.')



def draw_settings(layout, self, context):
    layout.use_property_split = True
    layout.use_property_decorate = False
    layout.prop(self, 'space')
    layout.prop(self, 'influence')
    if self.tool == 'RELAX':
        layout.prop(self, 'iterations')
        layout.prop(self, 'strength')

class CurveToolBase:
    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return obj is not None and obj.type == 'CURVE' and context.mode == 'EDIT_CURVE'

    def invoke(self, context, event):
        return self.execute(context)

    def draw(self, context):
        draw_settings(self.layout, self, context)

    def execute(self, context):
        obj = context.active_object
        data = obj.data
        if data.shape_keys:
            self.report({'WARNING'}, 'Curve Shape Keys are not supported yet. No changes made.')
            return {'CANCELLED'}
        # Snapshot every point before computing any updates. Do not touch weights or attributes.
        snapshots, updates = [], []
        try:
            matrix = np.array(obj.evaluated_get(context.evaluated_depsgraph_get()).matrix_world.to_3x3())
            transform = basis(matrix, self.space)
            for spline in data.splines:
                bezier = spline.type == 'BEZIER'
                points = spline.bezier_points if bezier else spline.points
                mask = [not p.hide and (p.select_control_point if bezier else p.select) for p in points]
                for ids, closed in runs(mask, spline.use_cyclic_u):
                    if len(ids) < 3:
                        raise ValueError('Select at least three adjacent control points.')
                    coords = np.array([tuple(points[i].co)[:3] for i in ids], dtype=float)
                    origin = coords[0].copy()
                    q = (coords-origin) @ transform.T
                    size = np.max(np.abs(q))
                    if not np.isfinite(size) or size == 0: raise ValueError('Selected control points coincide.')
                    target = calculate(q/size, self.tool, closed, self.iterations, self.strength)*size
                    new = coords + np.linalg.solve(transform, ((target-q)*self.influence/100).T).T
                    if data.dimensions == '2D': new[:, 2] = coords[:, 2]
                    if not np.isfinite(new).all() or np.any(np.abs(new)>np.finfo(np.float32).max):
                        raise ValueError('Invalid target coordinates. No changes made.')
                    for i, co in zip(ids, new):
                        p = points[i]
                        old = tuple(p.co)
                        handles = (tuple(p.handle_left), tuple(p.handle_right)) if bezier else None
                        snapshots.append((p, old, handles))
                        updates.append((p, co, old, handles))
            if not updates: raise ValueError('Select control points, not only handles.')
        except (ValueError, RuntimeError, np.linalg.LinAlgError, geo.ToolError) as exc:
            self.report({'WARNING'}, str(exc)); return {'CANCELLED'}
        try:
            for p, co, old, handles in updates:
                if handles:
                    delta = co-np.array(old)
                    p.co = co
                    p.handle_left = np.array(handles[0])+delta
                    p.handle_right = np.array(handles[1])+delta
                else:
                    p.co = (*co, old[3])
        except (ValueError, RuntimeError, TypeError, OverflowError) as exc:
            for p, old, handles in snapshots:
                p.co = old
                if handles: p.handle_left, p.handle_right = handles
            data.update_tag()
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}
        data.update_tag(); obj.update_tag(refresh={'DATA'})
        return {'FINISHED'}


def operator(tool, label, tip):
    return type('CURVE_OT_universal_looptools_'+tool.lower(), (CurveToolBase, bpy.types.Operator), {
        '__module__': __name__, 'bl_idname': 'curve.universal_looptools_'+tool.lower(),
        'bl_label': label, 'bl_description': tip, 'bl_options': {'REGISTER', 'UNDO'}, 'tool': tool,
        '__annotations__': {
            'space': EnumProperty(name='Coordinate Space', description='Choose local or world distances', items=[('WORLD','World','Account for the evaluated object transform'),('LOCAL','Local','Use raw control point coordinates')], default='WORLD'),
            'influence': FloatProperty(name='Influence', description='Blend original and target control points', default=100, min=0, max=100, subtype='PERCENTAGE'),
            'iterations': IntProperty(name='Iterations', description='Number of smoothing passes', default=3, min=1, max=100),
            'strength': FloatProperty(name='Strength', description='Smoothing strength per pass', default=.5, min=0, max=1),
        }})


OPERATORS = (
    operator('CIRCLE','Circle','Round selected points into a circle.'),
    operator('FLATTEN','Flatten','Align selected points to a plane.'),
    operator('RELAX','Relax','Smooth points while keeping row ends fixed.'),
    operator('SPACE','Space','Evenly space points along their path.'),
    operator('STRAIGHTEN','Straighten','Align rows between their endpoints.'),
)
