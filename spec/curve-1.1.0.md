# Curve support 1.1.0
Accepted scope: legacy Curve objects in EDIT_CURVE: Bezier, Poly, NURBS.
Five operations: Circle, Flatten, Relax, Space, Straighten. Native context menu only; REGISTER/UNDO and F9.
Selected visible control points are processed in contiguous runs per spline. Full cyclic selections wrap; partial cyclic runs can cross the index seam. No changes across unselected/hidden points. Open Relax/Space/Straighten keep endpoints. Closed Straighten cancels.
World/Local coordinates, Influence, iterations/strength for Relax. No manual engine switch.
Bezier selected handles follow control-point displacement; handle types remain unchanged. Blender may recalculate AUTO/VECTOR handles. NURBS homogeneous weight, radius, tilt, topology and cyclic flags remain unchanged.
Shape-key curves are rejected before writing in this release. Surface objects and new hair Curves objects are out of scope.
Implementation: reuse existing geometric helpers; compute every target before RNA writes; restore snapshot on write failure. Never alter Mesh/Lattice algorithms.
Verification: pure selection/coordinate tests; fresh Blender tests for all operations and spline types, handle offsets, weights, partial/hidden selection, registration, Undo/Redo; existing test suites; CI matrix package installation.
