# Changelog

[История изменений на русском](CHANGELOG_RU.md) · [Project overview](README.md)

Reconstructed from the distributed archives and their development notes. The version tags preserve the exact contents of the corresponding archives.

## 2.5.0
- Compact grouped panel and settings dialog with Advanced options.
- Native RU/EN labels and hover tooltips, including distinct Circle X/Y/Z hints.
- Translation lifecycle and coverage tests; 101 local tests passed. Actual Blender UI/localization checks added but not yet run.
- All calculation modules and execute method preserved; no change to default tool settings.

## Post-release verification of 2.4.0
- Corrected the scripted Undo/Redo test to explicitly enable undo recording, with assertions for geometry, selection, scale and active Edit Mode.
- User-provided Windows test run in Blender 5.2.4 LTS (cd5dc428cce1): 98/98 numerical tests, integration smoke tests and Circle Undo/Redo passed; exit code 0. [Report](docs/test-reports/blender-5.2.4-windows.txt).
- Updated both language guides; no runtime changes and no existing tags moved. Other builds, interactive UI/F9 and extension installation remain unverified.

## 2.4.0
- Added Gstretch with one open Curve or Mesh guide, scale-aware spacing, projection and reverse direction. Direct Grease Pencil/Annotation not supported.
- Added optional Warn + boundary / Block + boundary checks for new non-adjacent boundary triangle contacts, with bounded search and explicit incomplete-check warning.
- Respect locked active Shape Keys; refresh GPU cache where API is present.
- Added actual-Blender tests for Gstretch, key isolation, modifier refresh and Undo/Redo, CI package installation, and Windows test runner. Real Blender tests had not been run at release time; see the later verification above.
- 98 local tests pass; 250 comparisons with 2.3.0 match exactly. Existing eight tools and default protection unchanged.

## 2.3.0
- Target Blender 4.5.4 LTS through 5.3.x; explicit inclusive minimum and exclusive maximum.
- Added runtime RNA contract check, transactional registration, and 5 local compatibility tests.
- Retained numerical modules byte-for-byte; all 81 local tests pass.
- Added actual-Blender test matrix for 4.5.4, 5.0.0, 5.1.0, 5.2.0 and 5.3.0 (not yet run).

## 2.2.0
- Improved numerical stability for widely separated or differently sized sections and rows.
- Added strict perimeter handling, Outside interior updates and cage protection (Warn/Block/Off).
- Improved short closed curves and interpolation precision; added regression tests.
- Retained eight operators and coordinate-space options.

## 2.1.0
- Added Scaled Object, Local (Raw) and World coordinate spaces.
- Compensated for nonuniform and negative scale, rotation and parent transforms; added safeguards for degenerate transforms.
- Added transformation tests.

## 2.0.0
- Reworked Circle grouping, radius options and interior handling.
- Improved curve, flatten, relax, spacing, straightening and anchor interpolation.
- Added geometry tests and a Blender integration test script.

## 1.0.1
- Added explicit Circle axis selection and cross-section grouping.
- Improved collinear selections and perimeter-only handling.

## 1.0.0
- Initial implementation: Circle, Curve, Flatten, Relax, Space, Straighten, Bridge and Loft for Lattice Edit Mode.

## Known limitations
- Gstretch uses an open Curve or Mesh guide; direct Grease Pencil/Annotation support is absent. Complete self-intersection detection is not guaranteed.
- Only Blender 5.2.4 LTS on Windows has a confirmed automated integration run so far.
