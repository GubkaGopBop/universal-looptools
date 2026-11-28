# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only guide adapter for old annotations and current Grease Pencil drawings."""
import math
from mathutils import Vector


def read_strokes(context, mode, guide):
    if mode == 'None':
        return []
    if mode == 'Annotation':
        data = getattr(context, 'annotation_data', None)
        transform = None  # legacy 3D annotation coordinates are world space
    elif mode == 'GPencil':
        if guide is None or guide.type not in {'GREASEPENCIL', 'GPENCIL'}:
            raise ValueError('Choose a Grease Pencil guide object.')
        guide = guide.evaluated_get(context.evaluated_depsgraph_get())
        data = guide.data
        transform = guide.matrix_world
    else:
        raise ValueError('Unknown guide mode.')
    layer = getattr(getattr(data, 'layers', None), 'active', None)
    if layer is None:
        return []
    if transform is not None:
        matrix = getattr(layer, 'matrix_local', None)
        if matrix is not None:
            transform = transform @ matrix
    current = getattr(layer, 'current_frame', None)
    frame = current() if callable(current) else getattr(layer, 'active_frame', None)
    if frame is None:
        return []
    drawing = getattr(frame, 'drawing', None)
    strokes = getattr(drawing if drawing is not None else frame, 'strokes', ())
    result = []
    for stroke in strokes:
        if getattr(stroke, 'cyclic', getattr(stroke, 'use_cyclic', False)):
            continue
        # Legacy screen-space annotations are not world-space guides.
        if mode == 'Annotation' and getattr(stroke, 'display_mode', '3DSPACE') != '3DSPACE':
            continue
        points = []
        for p in stroke.points:
            value = getattr(p, 'position', None)
            if value is None:
                value = p.co
            v = Vector(value)
            if transform is not None:
                v = transform @ v
            if not all(math.isfinite(x) for x in v):
                raise ValueError('Guide contains invalid coordinates.')
            if not points or (v-points[-1]).length > 1e-12:
                points.append(v)
        if len(points) >= 2:
            result.append(points)
    return result
