# Universal LoopTools — English

[Home](README.md) · [Русский](README_RU.md) · [Credits](CREDITS.md)

## Quick start
1. Download the Universal LoopTools ZIP. In Blender: Edit → Preferences → Add-ons → Install from Disk.
2. Enable the extension. Select a Mesh or Lattice, enter Edit Mode and right-click in the viewport → **Universal LoopTools**.
3. Select vertices/control points. Choose a tool. Hover to see Blender's native tooltip. Press F9 to adjust the last operation.

The submenu is at the top of the standard context menu and switches automatically between Mesh and Lattice. Mesh uses the original eight entries in the original order; Lattice also has Straighten. The Edit sidebar contains the original-style foldout panel. English/Russian follow Blender's language, Interface and Tooltips preferences independently. Other languages fall back to English for untranslated strings. Disabling separate LoopTools add-ons is recommended to avoid duplicated menus; IDs and settings are isolated, but actual coexistence has not been tested.

| Tool | Mesh | Lattice |
|---|---|---|
| Circle | Round selected vertices | Round sections; X/Y/Z shortcuts |
| Curve | Smooth vertex loop | Smooth rows / anchors |
| Flatten | Fit a plane | Fit a plane |
| Relax / Space | Smooth / redistribute | Smooth / redistribute |
| Bridge / Loft | Create connecting faces | Interpolate existing points |
| Straighten | Use Gstretch without a guide | Dedicated tool |
| Gstretch | Open 3D Annotation / Grease Pencil guide; no guide straightens | Open Curve / Mesh guide |

Mesh retains original coordinate behavior, including its limitations with object Scale. Lattice uses Scaled Object by default. Lattice protection Warn is non-blocking; boundary diagnostics are not a proof of absence of self-intersections. Gstretch never deletes guide strokes; closed strokes and screen-space annotations are skipped. Grease Pencil adapter needs real Blender testing.

More Lattice detail: [reference](lattice_engine/REFERENCE_EN.md).

## Verification
Target Blender 4.5.4–5.3.x. The imported Lattice 2.4.0 previously passed real Blender 5.2.4 Windows tests; that result does not certify Universal. Run `RUN_BLENDER_TESTS_WINDOWS.cmd` in an extracted folder to test with your Blender. Local tests and mock integration do not replace actual GUI/installation/Undo testing.

Independent GPL project; not an official Blender or Mesh LoopTools release. See [credits](CREDITS.md).

[Curve support / Поддержка Curve](README.md#curve)

**Sidebar / Боковая панель:** N → Edit → Universal LoopTools. Click the arrow beside a tool to expand its settings, then click the tool button to apply them. / Нажмите стрелку рядом с инструментом, настройте параметры и нажмите его кнопку. Панель автоматически подстраивается под Mesh, Lattice или Curve.
