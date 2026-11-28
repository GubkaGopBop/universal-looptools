# Lattice LoopTools — Quick guide

[Home](README.md) · [Русский](README_RU.md) · [Detailed reference](REFERENCE_EN.md)

## 1. Install and open

1. In Blender, open **Edit → Preferences → Add-ons → Install from Disk** and select the installation ZIP.
2. Select a **Lattice** object and enter Edit Mode (`Tab`).
3. Press `N` and open **Lattice Tools**. Select control points and choose a tool.

To update, disable/remove the previous version before installing the new one. Mesh LoopTools is separate and not required.

## 2. Pick a tool

| Tool | What it does |
|---|---|
| Circle (X/Y/Z) | Round selected cross-sections. |
| Curve | Shape rows into smooth curves. |
| Flatten | Align points to a plane. |
| Straighten | Align rows between their endpoints. |
| Relax | Smooth points; keep row ends fixed. |
| Space | Evenly space points along their path. |
| Bridge | Fill gaps between selected anchors. |
| Loft | Smooth transitions between anchors. |
| Gstretch | Fit one open row to a Curve/Mesh guide. |

**Circle example:** use a 5 × 5 × 6 lattice, select all (`A`), then Circle Z. Keep Scaled Object and Perimeter only. A 2 × 2 cross-section may not visibly round.

**Bridge/Loft:** select anchors, not the gaps; reveal hidden points with `Alt+H`. These tools move existing points, not create new ones.

**Gstretch:** choose a Curve or Mesh with one open edge chain (no faces, bevel or fill); select one open lattice row.

## 3. Adjust

- **Coordinate Space:** Scaled Object (default) accounts for object and parent transforms; Local (Raw) ignores scale; World uses global axes.
- **Influence:** strength of the operation (0–100%).
- **Lock X/Y/Z:** prevent movement along an axis in the chosen space.
- **Advanced:** additional circle options, cage protection and strict group handling.
- **F9:** adjust the last operation; `Ctrl+Z` to undo.

## 4. Language and tooltips

In **Edit → Preferences → Interface → Translation**, select your language. Enable **Interface** and/or **Tooltips** as desired; enable tooltip display if it is disabled. Hover over a button or setting to see its short native Blender tooltip. The add-on includes Russian translations and English source strings; other locales use English for untranslated add-on strings. Some technical diagnostic messages remain English. X/Y/Z and U/V/W identifiers are not translated.

## 5. Compatibility and safety

Target: Blender 4.5.4 LTS – 5.3.x. Numerical algorithms are unchanged from 2.4.0. v2.4.0 passed the supplied Windows Blender 5.2.4 LTS integration report; v2.5.0 passed 101 local tests but native UI/translation, F9 and installation are not yet tested inside Blender. Cage protection is a heuristic, not a proof of no self-intersections. Gstretch does not read Grease Pencil strokes directly.

[Actual v2.4.0 report](docs/test-reports/blender-5.2.4-windows.txt) · [Full settings and test commands](REFERENCE_EN.md)

**Test on Windows:** extract the ZIP, run `RUN_BLENDER_TESTS_WINDOWS.cmd`, and select `blender.exe`. Send the generated report if a test fails. The script runs fresh factory scenes, not your working projects.
