# SPDX-License-Identifier: GPL-3.0-or-later
"""Test RNA and native localization; run in a fresh factory Blender process."""
import importlib.util
import pathlib
import sys
from types import SimpleNamespace
import bpy

root = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('llt_ui_smoke', root/'__init__.py', submodule_search_locations=[str(root)])
addon = importlib.util.module_from_spec(spec); sys.modules[spec.name] = addon; spec.loader.exec_module(addon)
view = bpy.context.preferences.view
original = (view.language, view.use_translate_interface, view.use_translate_tooltips)
addon.register()
try:
    for op in addon.OPERATORS:
        rna = getattr(bpy.ops.lattice, op.bl_idname.split('.')[1]).get_rna_type()
        for name in (*op.option_names, 'space', 'influence', 'protection', 'strict_groups', 'lock_x', 'lock_y', 'lock_z', 'show_advanced'):
            assert rna.properties[name].description, (op.bl_idname, name)
    t = bpy.app.translations
    label = 'F9: adjust last operation'; tip = 'Round XY sections.'
    view.language = 'ru_RU'
    for iface, tooltips in ((True, True), (False, True), (True, False), (False, False)):
        view.use_translate_interface = iface; view.use_translate_tooltips = tooltips
        assert t.pgettext_iface(label) == (addon.translations.RU[label] if iface else label)
        assert t.pgettext_tip(tip) == (addon.translations.RU[tip] if tooltips else tip)
        assert addon.OPERATORS[0].description(bpy.context, SimpleNamespace(plane='Z')) == t.pgettext_tip(tip)
    view.language = 'en_US'; view.use_translate_interface = True; view.use_translate_tooltips = True
    assert t.pgettext_iface(label) == label and t.pgettext_tip(tip) == tip
    print('PASS: native RU/EN translations, independent Interface/Tooltips flags, RNA tooltips')
finally:
    view.language, view.use_translate_interface, view.use_translate_tooltips = original
    addon.unregister()
addon.register(); addon.unregister()
print('PASS: localization re-registration')
