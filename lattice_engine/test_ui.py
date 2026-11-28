# SPDX-License-Identifier: GPL-3.0-or-later
"""Static UI/catalog coverage; actual Blender checks are in test_blender_ui.py."""
import ast
import unittest
from pathlib import Path
import translations as tr

ROOT = Path(__file__).parent

class UITests(unittest.TestCase):
    def test_translation_coverage(self):
        tree = ast.parse((ROOT / '__init__.py').read_text(encoding='utf-8'))
        strings = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                if isinstance(n.func, ast.Name) and n.func.id.endswith('Property'):
                    fields = {k.arg: k.value for k in n.keywords}
                    for field in ('name', 'description'):
                        self.assertIn(field, fields, ast.unparse(n))
                        self.assertIsInstance(fields[field], ast.Constant)
                        self.assertTrue(fields[field].value)
                        strings.add(fields[field].value)
                if isinstance(n.func, ast.Name) and n.func.id == 'operator':
                    label, tip = (a.value for a in n.args[1:3])
                    self.assertIn(('Operator', label), tr.CATALOG['ru_RU'])
                    self.assertLessEqual(len(tip), 65)
                    strings.add(tip)
                if isinstance(n.func, ast.Attribute) and n.func.attr in ('label', 'prop'):
                    strings.update(k.value.value for k in n.keywords if k.arg == 'text' and isinstance(k.value, ast.Constant))
            if isinstance(n, ast.Tuple) and len(n.elts) == 3 and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in n.elts) and n.elts[0].value.isupper():
                strings.update(e.value for e in n.elts[1:])
        strings.update(('Round XY sections.', 'Round XZ sections.', 'Round YZ sections.', 'Lattice Tools'))
        missing = {s for s in strings if s not in 'UVWXYZ' and s not in tr.RU}
        self.assertEqual(missing, set())

    def test_catalog(self):
        self.assertEqual(set(tr.CATALOG), {'ru_RU'})
        self.assertEqual(len(tr.OPERATORS), 9)
        for (context, msg), translated in tr.CATALOG['ru_RU'].items():
            self.assertTrue(msg.strip() and translated.strip())
            self.assertIn(context, ('*', 'Operator'))
            self.assertNotEqual(msg, translated)
        self.assertEqual(len(tr.RU), len(tr._RU.splitlines()))

    def test_advanced_is_ui_only(self):
        tree = ast.parse((ROOT / '__init__.py').read_text(encoding='utf-8'))
        method = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'execute')
        self.assertNotIn('show_advanced', ast.unparse(method))

if __name__ == '__main__': unittest.main()
