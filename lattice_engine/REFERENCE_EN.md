# Lattice LoopTools 2.4.0 — Blender 4.5.4 LTS – 5.3.x

> Detailed reference for v2.4.0. All numerical tools still apply to v2.5.0; the new panel groups settings under Advanced. See the [quick guide](README_EN.md) for the current interface.

[Project overview](README.md) · [Русская инструкция](README_RU.md) · [Changelog](CHANGELOG.md)

An independent implementation of algorithms inspired by Mesh LoopTools for Lattice control points. Mesh LoopTools is not required. The add-on uses the Blender Python API and NumPy, which ships with Blender. No network access or external packages are required inside Blender. Mesh objects are not supported.

## Installation

1. Save your scene. Disable and remove an earlier version in Edit → Preferences → Add-ons/Extensions if installed. Restart Blender if necessary.
2. In Edit → Preferences → Add-ons, open the top-right menu and choose Install from Disk. Select the original installation ZIP without extracting it. Enable Lattice LoopTools if needed.
3. Select a Lattice, press Tab to enter Edit Mode and open N → Lattice Tools. Tools are also available through the Lattice menu (if supported by the current UI) and F3 search.
4. Select control points, invoke a tool, adjust its dialog settings and click OK. Ctrl+Z undoes an operation; F9 reopens the last successful operation's settings through Blender's standard mechanism. Scripted Circle Undo/Redo passed in 5.2.4 LTS; interactive keyboard shortcuts and F9 still need verification.

If the installation ZIP is unavailable, build it from the v2.4.0 source snapshot using Blender 4.5.4. In a separate checkout, from the directory containing `blender_manifest.toml`, run:

```sh
blender --command extension build --source-dir .
```

Install the resulting extension ZIP, not the GitHub-generated source archive. Building and installing in Blender have not yet been verified in the target application.

## Circle: quick example

1. Create a Lattice. In Object Data Properties set U=5, V=5, W=6. Do not change the resolution of an existing deformation without a backup.
2. Tab → A → N → Lattice Tools → the small Z button under Circle.
3. Set Circle Axis=Z, Group by=Auto, Perimeter Only=On, Interior=Follow border, Regular=On, Flatten=On, Influence=100%, Lock X/Y/Z=Off. Click OK.
4. Each XY section becomes round independently along its perimeter. Selected interior points follow the border instead of being pulled onto the circle. In Scaled Object mode the radius is measured in actual scene Blender Units. With a 2×2 section the square's four corners already lie on a circle, so there may be no visible rounding. Use 5×5 or more for a visibly round contour. Cage display still connects control points with straight segments; the deformed mesh depends on Lattice interpolation.

### Circle settings

- **Circle Axis:** Auto sections detects sections from grid indices, preferring W/Z in ties. Best fit chooses a plane separately for each section. X/Y/Z specifies the plane normal in the chosen coordinate space (YZ/XZ/XY). The default Scaled Object compensates for nonuniform object scale while retaining object orientation. World uses world axes; Local (Raw) uses raw local coordinates, so the circle can appear elliptical.
- **Group by:** Auto splits into sections; U/V/W slices explicitly selects the grid index used for grouping; All selected creates one circle from the entire selection (use carefully on a volumetric cage). For a straight row choose a normal perpendicular to the row or All selected. Circle cannot build separate circles from layers containing only one or two points.
- **Perimeter Only:** detects a complete rectangular topological border, including perimeter-only selections. When disabled, all selected points are candidates for the circle. Strict perimeter is enabled by default: ambiguous branched planar selections without a complete rectangular border are skipped to avoid pulling interiors onto the circle. Disable Strict perimeter only when the old behavior is intentional.
- **Interior:** Follow border interpolates border displacement into the selected interior; Keep leaves interior points untouched. Neither guarantees a self-intersection-free cage under extreme deformation.
- **Fit:** Best fit uses geometric fitting; unstable nearly collinear fits fall back to a bounded centroid-based method. Inside/Outside/Mean use the minimum/maximum/mean distance to the center. Custom Radius overrides the automatic radius.
- **Regular:** distributes points at equal angular intervals, not merely equal radius. Straight rows use a special algorithm. Coincident points may be separated using Custom Radius + Regular; otherwise the tool reports a hint. Angle rotates the result around the normal. Flatten places the layer in a plane; disabling it preserves each border point's normal component.

## Object scale and coordinate space

- **Scaled Object (default):** uses the entire linear part of `matrix_world`, including scale, rotation, negative scale, parent transforms and shear. Axes follow the object; for Circle/Flatten with an explicit normal, or automatically detected Circle sections, the plane follows the two other transformed local axes. Under shear, the coordinate frame is orthonormal, so locks may not match raw local axis locks.
- **Local (Raw):** calculations use the original local control-point coordinates. Useful when you intentionally want to preserve the shape in raw lattice space.
- **World:** actual distances and world X/Y/Z. Group by U/V/W still uses lattice indices. For a rotated lattice, Circle Z + Group by W creates circles in world XY planes for the W layers; it does not regroup indices by world Z. A strong rotation can flatten selected layers. Scaled Object is preferable for rounding a cage along its own axis.
- Custom Radius is in scene Blender Units in Scaled Object and World, or in raw point units in Local. Coordinates are transformed into the chosen space and back into `co_deform`. Centering and normalization reduce numerical instability for very large and small objects. Location, rotation, scale, parent and grid resolution are not rewritten. Applying Scale with Ctrl+A is not required.
- A zero or nearly singular transformation (singular-value ratio ≤ 1e-8) cancels Scaled Object/World operations before points are written. Restore the scale or use Local with its limitations in mind.
- Example: Scale (2,1,3), N → Lattice Tools → Z, Coordinate Space=Scaled Object, Group by=Auto, Perimeter Only=On. With axis locks off, Influence=100% and Flatten=On, the perimeter is round in scene space despite nonuniform scale.
- The add-on changes the cage rather than the target Mesh directly. The resulting mesh depends on its Lattice modifier, weights, interpolation, topology and other modifiers. Shared Lattice data affects all its users; compensation is based on the active object. The panel warns about shared data.

## Other tools

| Tool | Selection and behavior |
|---|---|
| Curve | Select 3+ adjacent points in a row or a closed contour. Anchor step specifies anchor spacing; Linear/Cubic interpolation. Selected anchors fills gaps between selected anchors. |
| Flatten | Select a group. Best fit fits a plane; X/Y/Z projects onto a plane with that normal through the mean center. Use Group by U/V/W for separate layers. Connected or All selected can deliberately flatten an entire volume. |
| Relax | Smooths rows or the grid; Iterations/Strength control the effect. Open endpoints are fixed along the smoothing direction. Closed contours may shrink; lower Strength/Influence if needed. |
| Space | Equal intervals along the original polyline's arc length. Straight chord lengths between new points may differ at sharp corners. |
| Straighten | Straightens an open row between its endpoints. Regular produces equal spacing; otherwise points are projected onto the segment while preserving nondecreasing order. |
| Bridge | Select two or more separated anchors or complete layers, leaving intermediate points unselected. Linearly fills each gap without moving anchors. |
| Loft | Like Bridge, with Linear/Cubic interpolation. Cubic can overshoot anchors. For sharp bends select Linear or reduce Influence. |

Direction U/V/W denotes topological grid directions, not world coordinates. Auto detects a chain or a clearly dominant direction; when several directions are equally plausible it asks you to choose one. Relax Auto smooths the grid on branched selections. All axes in Relax, Space and Straighten processes multiple directions; Space/Straighten average proposed displacements at intersections, so precise equal spacing along every row is not guaranteed. Choose a single axis for strict results. Curve/Bridge/Loft require an unambiguous direction when filling gaps.

## Gstretch (new in 2.4.0)

1. In Object Mode create a Curve with one open spline, no bevel, extrusion or fill; alternatively use a Mesh containing exactly one open chain of edges and no faces. Position the guide in the scene. The guide itself is never edited.
2. Select your Lattice, enter Edit Mode and select one contiguous open row or chain of two or more control points.
3. N → Lattice Tools → Gstretch. Search for the guide object by name in **Guide**, then choose the direction (Auto or U/V/W).
4. **Spread evenly** distributes points at equal arc-length intervals along the full guide; **Spread** preserves relative arc-length spacing of the selected points; **Project** finds closest guide positions while enforcing nondecreasing order. Reverse guide reverses the automatic endpoint orientation. Projection can produce coincident points on sharply folded guides.
5. Choose Influence, axis locks and coordinate space as with other tools. The guide is evaluated, transformed into the lattice's local space, and measured in the selected coordinate space. A singular object transform cannot map an external guide and is rejected, even in Local mode.

This is an independent Gstretch-inspired implementation. It does not read Annotation or Grease Pencil strokes directly; use a Curve or Mesh edge chain. Closed guides, branched guides and multi-row selections are rejected to avoid collapsing multiple rows onto one path.

## Safety and limitations

- Influence 0–100% and Lock X/Y/Z apply after calculating targets in the chosen coordinate space. Partial influence or axis locks can prevent an exact geometric result. At 0% or when the shape already matches, nothing changes.
- Tools calculate targets before writing to Blender. Invalid coordinates cancel the operation; unsuccessful groups are skipped with a warning. Selection and grid resolution remain unchanged. Enable All groups must succeed to cancel the whole operation if a processed group fails.
- **Only Outside:** interior points are excluded from direct selection. After surface edits, hidden interior points are recomputed by averaging three interpolations between opposite boundaries, following Blender 4.5.4's standard transform behavior. This is an intentional exception to the selected-points-only rule; the Outside flag and selection are not toggled. Before Bridge/Loft or Curve with Selected anchors, reveal manually hidden points using Alt+H and select the anchors again. The Blender 4.5 LatticePoint API does not expose a separate hide flag; manually hidden points cannot reliably be distinguished from ordinary unselected intermediate points. These gap-filling operations intentionally change unselected intermediate points. Other operations write only to selected points, except dependent Outside interior points.
- Only the active Lattice is processed. No topology is added or deleted. Direct Grease Pencil/Annotation support is not implemented; Gstretch uses an open Curve or Mesh guide. Exact numerical equivalence with original Mesh LoopTools is not promised.
- **Cage Protection:** detects local collapse and orientation changes at volumetric cell corners (collapse only for planar/linear grids). Warn is the default and does not block; Block cancels the entire operation before writing; Off disables diagnostics. This is a heuristic, not global self-intersection detection, a check of spline-interpolated deformation or a guarantee of volume preservation. Inspect the result and use Undo if necessary. **Warn + boundary** and **Block + boundary** additionally compare the triangulated control cage surface before and after the operation, detect new non-adjacent triangle contacts, and report if the 150,000-candidate budget is exhausted. Block + boundary cancels on contact or incomplete checking. Triangles sharing a vertex are skipped, degenerate triangles and line-only grids are not covered by this surface test, and the result does not certify the interior or spline-deformed mesh. The default Warn mode remains unchanged.
- A locked active Shape Key is now rejected before writes. The add-on asks Blender to refresh GPU data when supported; key isolation, the lock guard and modifier refresh passed the integration smoke test in Blender 5.2.4 LTS on Windows.

## Compatibility (2.3.0 and 2.4.0)

The extension manifest accepts Blender 4.5.4 through 5.3.x (`blender_version_max = "5.4.0"`, exclusive). The same geometry, transform and safety modules from 2.2.0 are used unchanged. Runtime checks validate the supported version range and required Lattice RNA properties; a failed registration rolls back already registered classes. No additional dependencies or API branching for individual Blender versions are needed based on the reviewed release notes.

The 5.0–5.3 Python API notes were reviewed; LatticePoint documentation for 4.5, 5.0 and 5.2 confirms the properties used by the add-on. The exact 5.3 LatticePoint reference was not retrieved in the prior audit. This is a target compatibility range, not a certification of working in every build. The included GitHub Actions workflow runs actual Blender 4.5.4, 5.0.0, 5.1.0, 5.2.0 and 5.3.0 on Linux, using bundled NumPy; it checks all nine operators, undo/redo, Shape Keys, modifier refresh, builds and installs the extension. The CI matrix itself has not yet been executed. The Windows test runner passed in Blender 5.2.4 LTS (build cd5dc428cce1); other target builds remain unverified. See the [actual test report](docs/test-reports/blender-5.2.4-windows.txt).

## Changes in 2.2.0

- Independent normalization for Circle/Flatten sections and independent rows, including Bridge/Loft/Curve anchors. Large distances between groups no longer determine small-group precision. Relax Auto on branched grids and All axes still use joint computations.
- Improved precision when moving very distant intermediate points onto targets. Blender's float32 storage still limits actual precision at extreme coordinates and nearly singular scales.
- The evaluated object's matrix is used, while only the active object's editable data is written. Object scale, rotation, parent and constraints are not rewritten.
- Strict perimeter prevents ambiguous interior collapse by default. All groups must succeed (off by default) allows cancellation if a processed group fails. Cage Protection defaults to Warn and does not change calculation results.
- Added Outside interior recomputation; fixed Curve on short closed contours with a large Anchor step; improved warnings.
- All eight existing tools, operator identifiers and main settings are retained. Gstretch was not added.

## Testing

With Python and NumPy installed, run from the extracted archive or repository root:

```sh
python -m unittest -v test_geometry test_transform test_regressions test_compatibility test_advanced
```

The current build passed all 98 local tests (81 retained from 2.3.0 and 17 new). 250 comparisons with 2.3.0 across all eight previous tools produced exactly matching outputs or error messages. The original build reported 76 passing tests (58 previous + 18 new). It also reported agreement with 2.1.0 in 350 comparisons (35 random lattices × 10 tool configurations), with absolute and relative tolerances of 2e-8. These comparisons do not cover every possible configuration.

`test_blender.py` is a real Blender API smoke test. Run only in a fresh process, not in a working scene:

```sh
blender --background --factory-startup --python-exit-code 1 --python test_blender.py
blender --background --factory-startup --python-exit-code 1 --python test_blender_undo.py
```

On Windows extract the ZIP, double-click `RUN_BLENDER_TESTS_WINDOWS.cmd`, paste the path to your installed blender.exe, and share `blender-test-report.txt` if a test fails. The script runs factory scenes in an isolated user resource directory. It does not open or modify your work. The script passed on Windows in Blender 5.2.4 LTS. The corrected `test_blender_undo.py` initializes the background undo stack and invokes the operator with `undo=True` (second positional argument); it does not manually push the post-operation result. Circle geometry, selection, scale and Edit Mode are checked across Undo/Redo. UI and F9 still require a manual check.

The user-provided [Windows test report](docs/test-reports/blender-5.2.4-windows.txt) records exit code 0, 98/98 numerical tests and integration checks for all nine operators, selection, scale, modifier refresh, shape key lock/isolation, registration and Circle Undo/Redo. Only the test harness and documentation were updated after 2.4.0; the runtime modules are unchanged. Standard extension installation, interactive UI/F9, other versions and the Linux CI matrix remain unverified. The RNA and Outside implementation were checked against the Blender v4.5.4 source tag.

## References and license

- Python API release notes: [5.0](https://developer.blender.org/docs/release_notes/5.0/python_api/), [5.1](https://developer.blender.org/docs/release_notes/5.1/python_api/), [5.2](https://developer.blender.org/docs/release_notes/5.2/python_api/), [5.3](https://developer.blender.org/docs/release_notes/5.3/python_api/).

- [LatticePoint API](https://docs.blender.org/api/4.5/bpy.types.LatticePoint.html)
- [Blender extension documentation](https://docs.blender.org/manual/en/4.5/advanced/extensions/getting_started.html)
- [Blender v4.5.4 RNA source](https://github.com/blender/blender/blob/v4.5.4/source/blender/makesrna/intern/rna_lattice.cc)
- [Blender v4.5.4 lattice source](https://github.com/blender/blender/blob/v4.5.4/source/blender/blenkernel/intern/lattice.cc)

GPL-3.0-or-later. See [LICENSE.txt](LICENSE.txt). Source code is included.
