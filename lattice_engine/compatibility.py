# SPDX-License-Identifier: GPL-3.0-or-later
"""Small, dependency-free Blender API contract; no version-specific geometry."""
MIN_BLENDER = (4, 5, 4)
MAX_BLENDER_EXCLUSIVE = (5, 4, 0)


def supports(version):
    return MIN_BLENDER <= tuple(version[:3]) < MAX_BLENDER_EXCLUSIVE


def check_api(bpy):
    if not supports(bpy.app.version):
        raise RuntimeError('Lattice LoopTools requires Blender 4.5.4 through 5.3.x.')
    required = {
        'Lattice': ('points', 'points_u', 'points_v', 'points_w', 'use_outside', 'shape_keys'),
        'LatticePoint': ('co_deform', 'select'),
    }
    missing = []
    for name, properties in required.items():
        cls = getattr(bpy.types, name, None)
        rna = getattr(getattr(cls, 'bl_rna', None), 'properties', {})
        for prop in properties:
            if prop not in rna:
                missing.append(f'{name}.{prop}')
    if missing:
        raise RuntimeError('Unsupported Lattice RNA API: missing ' + ', '.join(missing))
    for prop in ('co_deform', 'select'):
        if bpy.types.LatticePoint.bl_rna.properties[prop].is_readonly:
            raise RuntimeError(f'Unsupported Lattice RNA API: LatticePoint.{prop} is read-only.')
