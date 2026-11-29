# Universal LoopTools

**Mesh + Lattice + Curve · English / Русский**

[![Download](https://img.shields.io/badge/Download-v1.2.0-blue)](https://github.com/GubkaGopBop/universal-looptools/releases/latest) [![License](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE.txt) [![Local tests](https://github.com/GubkaGopBop/universal-looptools/actions/workflows/tests.yml/badge.svg)](https://github.com/GubkaGopBop/universal-looptools/actions/workflows/tests.yml) [![Blender integration](https://github.com/GubkaGopBop/universal-looptools/actions/workflows/blender.yml/badge.svg)](https://github.com/GubkaGopBop/universal-looptools/actions/workflows/blender.yml)

[English guide](README_EN.md) · [Русская инструкция](README_RU.md) · [Changes / Изменения](CHANGELOG.md) · [Credits / Авторы](CREDITS.md)

Tools for shaping Mesh vertices and Lattice points in Blender. The context menu adapts to the active object; parameters remain available through F9. Interface and native tooltips follow Blender language preferences.

Инструменты для редактирования Mesh и Lattice в Blender. Контекстное меню подстраивается под объект; параметры доступны через F9. Язык интерфейса и штатных подсказок определяется настройками Blender.

| Tool / Инструмент | Mesh | Lattice |
|---|:---:|:---:|
| Circle · Curve · Flatten | ✓ | ✓ |
| Relax · Space | ✓ | ✓ |
| Bridge · Loft · Gstretch | ✓ | ✓ |
| Straighten | Gstretch | ✓ |

**Install / Установка:** [Download ZIP / Скачать ZIP](https://github.com/GubkaGopBop/universal-looptools/releases/latest) → Blender **Edit → Preferences → Add-ons → Install from Disk** → enable. Select Mesh or Lattice → Edit Mode → right-click → **Universal LoopTools**. / Выберите Mesh или Lattice → режим редактирования → ПКМ → **Universal LoopTools**.

**Blender:** target 4.5.4 LTS–5.3.x. See [Actions](https://github.com/GubkaGopBop/universal-looptools/actions) for actual results; individual versions and platforms require separate verification. / Целевой диапазон 4.5.4 LTS–5.3.x; фактические результаты — в [Actions](https://github.com/GubkaGopBop/universal-looptools/actions).

Independent derivative project based on [Mesh LoopTools 4.7.7](https://extensions.blender.org/add-ons/looptools/) by Bart Crouch and Vladimir Spivak (cwolf3d), and Lattice LoopTools. Original copyright and component licenses are preserved; the combined project is GPL-3.0-or-later. See [credits](CREDITS.md).

Самостоятельный производный проект на основе [Mesh LoopTools 4.7.7](https://extensions.blender.org/add-ons/looptools/) и Lattice LoopTools. Уведомления об авторских правах и лицензии компонентов сохранены; объединённый проект распространяется под GPL-3.0-or-later. См. [авторов](CREDITS.md).

## Curve

Bézier / Poly / NURBS: Circle, Flatten, Relax, Space, Straighten. Edit Mode → right-click → Universal LoopTools. Local/World, Influence and F9. Selected visible contiguous control points only, active object only. Space redistributes the control polygon, not equal arc lengths on the evaluated Bézier curve. Bézier handles follow control-point displacement; AUTO/VECTOR handles can be recalculated by Blender. NURBS weights, radius and tilt are preserved. Curve Shape Keys are rejected without changes in this release.

Bézier / Poly / NURBS: пять инструментов для соседних выделенных контрольных точек активного объекта. ПКМ → Universal LoopTools, параметры — F9. Space выравнивает интервалы контрольного многоугольника, а не длины сегментов вычисленной кривой. Ручки перемещаются вместе с точкой, AUTO/VECTOR может пересчитать Blender. Веса NURBS, радиус и наклон сохраняются. Кривые с ключами формы пока отклоняются без изменений.

**Sidebar / Боковая панель:** N → Edit → Universal LoopTools. Click the arrow beside a tool to expand its settings, then click the tool button to apply them. / Нажмите стрелку рядом с инструментом, настройте параметры и нажмите его кнопку. Панель автоматически подстраивается под Mesh, Lattice или Curve.
