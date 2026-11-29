# Changelog / История изменений

## 1.1.0 — Curve

- Added Circle, Flatten, Relax, Space and Straighten for Bézier, Poly and NURBS Curve objects. / Добавлены пять инструментов для кривых.
- Native context menu, automatic object routing, Local/World, Influence, F9 and Undo. / Штатное меню ПКМ, автоматический выбор движка, Local/World, Influence, F9 и отмена.
- Preserves weights, radius, tilt and handle types; handles follow moved control points. / Сохраняются веса, радиус, наклон и типы ручек.
- Shape-key curves are guarded; no Surface or hair Curves support. / Кривые с ключами формы пока отклоняются; Surface и hair Curves не поддерживаются.
- Mesh and Lattice calculation modules unchanged. / Алгоритмы Mesh и Lattice не изменены.

## 1.0.2 — interface audit / аудит интерфейса

- No custom N-panel; native adaptive right-click submenu. / Без собственной N-панели; адаптивное штатное меню ПКМ.
- Immediate Lattice execution and standard F9 settings. / Немедленный запуск Lattice и штатные настройки F9.
- Hover tooltips instead of instructional text blocks. / Штатные Tooltips без текстовых блоков.
- Added UI regression tests; CI installs the package built from the tested commit. / Регрессионные проверки UI; CI устанавливает пакет из проверяемого коммита.
- Numerical modules unchanged. / Вычислительные модули не изменены.

## 1.0.1 — native context menu / штатное контекстное меню

- One adaptive Universal LoopTools submenu at the top of Mesh and Lattice Edit Mode context menus. / Одно адаптивное подменю вверху меню ПКМ для Mesh и Lattice.
- Original Mesh ordering; Lattice adds Straighten. / Исходный порядок Mesh, для Lattice добавлен Straighten.
- No duplicate internal menu hooks; sidebar retained. / Без дублирования внутренних обработчиков меню, боковая панель сохранена.
- 115 local tests passed; visual verification in Blender pending. / 115 локальных тестов пройдены; визуальная проверка в Blender ещё не выполнена.

## 1.0.0 — initial integration / первое объединение

- Mesh LoopTools 4.7.7 + Lattice LoopTools 2.5.0; one context-sensitive panel. / Два движка, одна панель.
- Namespaced operators, settings, menus and registration rollback. / Отдельные идентификаторы, настройки и откат регистрации.
- Native EN/RU tooltips; Mesh settings preserved. / Штатные подсказки EN/RU, настройки Mesh сохранены.
- Mesh Gstretch: read-only guide adapter; no automatic deletion; explicit errors for missing guides. / Безопасное чтение направляющих, без удаления штрихов и скрытой подмены режима.
- Lattice numerical engines unchanged. / Вычислительные модули Lattice не изменены.
- Local tests plus Blender integration scripts; real unified runtime verification pending. / Локальные тесты и скрипты Blender; реальная проверка объединённого аддона ещё не выполнена.
