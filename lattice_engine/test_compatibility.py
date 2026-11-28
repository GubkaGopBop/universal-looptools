# SPDX-License-Identifier: GPL-3.0-or-later
import unittest
from types import SimpleNamespace as NS
from pathlib import Path
import tomllib
import compatibility as c


def fake(version=(5,3,0)):
    def rna(names):
        return NS(bl_rna=NS(properties={n:NS(is_readonly=False) for n in names}))
    return NS(app=NS(version=version), types=NS(
        Lattice=rna('points points_u points_v points_w use_outside shape_keys'.split()),
        LatticePoint=rna(('co_deform','select'))))


class CompatibilityTests(unittest.TestCase):
    def test_supported_versions(self):
        for version in [(4,5,4),(4,5,99),(5,0,0),(5,1,0),(5,2,0),(5,3,0),(5,3,99)]:
            with self.subTest(version=version):
                self.assertTrue(c.supports(version)); c.check_api(fake(version))

    def test_unsupported_versions(self):
        for version in [(4,5,3),(4,4,0),(5,4,0),(6,0,0)]:
            with self.subTest(version=version):
                self.assertFalse(c.supports(version))
                with self.assertRaisesRegex(RuntimeError,'requires Blender'): c.check_api(fake(version))

    def test_missing_rna(self):
        b=fake(); del b.types.LatticePoint.bl_rna.properties['co_deform']
        with self.assertRaisesRegex(RuntimeError,'LatticePoint.co_deform'): c.check_api(b)

    def test_readonly_rna(self):
        b=fake(); b.types.LatticePoint.bl_rna.properties['co_deform'].is_readonly=True
        with self.assertRaisesRegex(RuntimeError,'read-only'): c.check_api(b)

    def test_manifest_matches_runtime(self):
        m=tomllib.loads(Path(__file__).with_name('blender_manifest.toml').read_text())
        for field,v in [('blender_version_min',c.MIN_BLENDER),('blender_version_max',c.MAX_BLENDER_EXCLUSIVE)]:
            self.assertEqual(tuple(map(int,m[field].split('.'))),v)
        self.assertEqual(m['version'],'2.5.0')
