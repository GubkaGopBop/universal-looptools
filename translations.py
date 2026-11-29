# SPDX-License-Identifier: GPL-3.0-or-later
"""Native Blender catalogs; shared Lattice strings are registered by its engine."""
from .lattice_engine.translations import RU as SHARED, CATALOG as LATTICE_CATALOG

_RU = '''Plane	Плоскость
Relax settings	Настройки сглаживания
Mesh	Сетка
Lattice	Решётка
Bridge / Loft	Мост / Переход
Connect two loops with faces.	Соединяет два контура гранями.
Connect several loops with faces.	Соединяет несколько контуров гранями.
Move selected vertices into a circle shape	Располагает выделенные вершины по окружности.
Turn a loop into a smooth curve	Преобразует контур в плавную кривую.
Flatten vertices on a best-fitting plane	Выравнивает вершины по оптимальной плоскости.
Stretch selected vertices to active stroke	Распределяет вершины вдоль штриха.
Relax the loop, so it is smoother	Сглаживает контур.
Space the vertices in a regular distribution on the loop	Равномерно распределяет вершины вдоль контура.
Absolute distance between vertices along the converted  stroke	Расстояние между вершинами вдоль преобразованного штриха
Absolute distance between vertices along the converted stroke	Расстояние между вершинами вдоль преобразованного штриха
Algorithm used for bridging	Алгоритм соединения контуров
Algorithm used for interpolation	Алгоритм интерполяции
Also use non-selected parallel loops as input	Учитывать также невыделенные параллельные контуры
Annotation	Аннотация
Basic	Базовый
Basic, fast, straight interpolation	Быстрая линейная интерполяция
Boundaries	Границы
Bounding box	Габаритная рамка
Bridge settings	Настройки моста
Calculate a best fitting plane	Вычисляет оптимальную плоскость
Circle settings	Настройки окружности
Connect the first and the last loop with each other	Соединяет первый и последний контуры
Conversion	Преобразование
Convert each point to a vertex	Преобразует каждую точку в вершину
Curve settings	Настройки кривой
Custom radius for circle	Пользовательский радиус окружности
Derive plane from averaging vertex normals	Вычисляет плоскость по среднему нормалей вершин
Display settings of the Bridge tool	Показать настройки моста
Display settings of the Circle tool	Показать настройки окружности
Display settings of the Curve tool	Показать настройки кривой
Display settings of the Flatten tool	Показать настройки выравнивания
Display settings of the Gstretch tool	Показать настройки направляющей
Display settings of the Loft tool	Показать настройки перехода
Display settings of the Relax tool	Показать настройки сглаживания
Display settings of the Space tool	Показать настройки интервалов
Distance	Расстояние
Distribute vertices along the full stroke, retaining relative distances between the vertices	Распределяет вершины по штриху, сохраняя относительные расстояния
Distribute vertices at constant distances along the circle	Равномерно распределяет вершины по окружности
Distribute vertices at constant distances along the curve	Равномерно распределяет вершины по кривой
Distribute vertices at constant distances along the loop	Равномерно распределяет вершины по контуру
Distribute vertices at regular distances along the full stroke	Равномерно распределяет вершины по всему штриху
Exact vertices	Точное число вершин
Extrude only	Только наружу
Fast algorithm	Быстрый алгоритм
Five	Пять
Flatten on a plane perpendicular to the viewing angle	Выравнивает перпендикулярно направлению вида
Flatten settings	Настройки выравнивания
Flatten the circle, instead of projecting it on the mesh	Выравнивает окружность вместо проекции на сетку
Force a custom radius	Задаёт радиус вручную
Force of the tool	Сила воздействия инструмента
GPencil	Grease Pencil
GPencil object	Объект Grease Pencil
Gives curved results	Создаёт плавный переход
Gstretch settings	Настройки направляющей
Higher strength results in more fluid curves	Увеличение значения делает кривые плавнее
If strokes are converted to geometry, use this simplification method	Способ упрощения штрихов при преобразовании в геометрию
Indent only	Только внутрь
Input	Входные данные
Interpolation mode	Режим интерполяции
Interpolation mode: algorithm used when creating segments	Алгоритм создания промежуточных сегментов
Limit the tool to work within the boundaries of the selected vertices	Ограничивает перемещение границами выделения
Limit vertices	Ограничить число вершин
Lock editing of the x-coordinate	Не изменяет координату X
Lock editing of the y-coordinate	Не изменяет координату Y
Lock editing of the z-coordinate	Не изменяет координату Z
Loft multiple loops, instead of considering them as a multi-input for bridging	Создаёт последовательный переход через несколько контуров
Loft settings	Настройки перехода
Loop	Замкнуть
Loops that are relaxed	Контуры для сглаживания
Loops that are spaced	Контуры для распределения
Manually override the direction in which the loops are bridged. Only use if the tool gives the wrong result	Меняет направление соединения контуров при неверном результате
Max	Макс.
Max Vertices	Макс. вершин
Maximum number of vertices strokes will have, when they are converted to geometry	Максимальное число вершин при преобразовании штриха
Method of distributing the vertices over the Grease Pencil stroke	Способ распределения вершин по штриху Grease Pencil
Method of distributing the vertices over the stroke	Способ распределения вершин по штриху
Method used for fitting a circle to the vertices	Способ подгонки окружности к вершинам
Min	Мин.
Min Vertices	Мин. вершин
Minimum number of vertices strokes will have, when they are converted to geometry	Минимальное число вершин при преобразовании штриха
Minimum width	Минимальная ширина
Mode	Режим
Natural cubic spline, smooth results	Натуральный кубический сплайн, плавный результат
No restrictions on vertex movement	Без ограничений перемещения вершин
No simplification	Без упрощения
Non-linear least squares	Нелинейный метод наименьших квадратов
None	Нет
Normal	Нормаль
Number of segments used to bridge the gap (0=automatic)	Число сегментов между контурами (0 — авто)
Number of times the loop is relaxed	Число проходов сглаживания контура
Number of vertices strokes will have, when they are converted to geometry. If strokes have less points than required, the 'Spread evenly' method is used	Число вершин при преобразовании; недостающие точки распределяются равномерно
One	Один
Only allow extrusions (no indentations)	Разрешает перемещение только наружу
Only allow indentation (no extrusions)	Разрешает перемещение только внутрь
Only move vertices towards the center	Перемещает вершины только к центру
Only use selected vertices as input	Учитывает только выделенные вершины
Parallel (all)	Параллельные (все)
Plane on which vertices are flattened	Плоскость выравнивания вершин
Project vertices onto the stroke, using vertex normals and connected edges	Проецирует вершины на штрих по нормалям и рёбрам
Remove faces	Удалить грани
Remove faces that are internal after bridging	Удаляет внутренние грани после соединения
Restriction	Ограничение
Restrictions on how the vertices can be moved	Ограничения перемещения вершин
Reverse	Обратить
Rotate a circle by an angle	Поворачивает окружность на заданный угол
Segments	Сегменты
Segments with an edge smaller than this are merged (compared to base edge)	Объединяет сегменты с рёбрами короче указанной доли исходного ребра
Selection	Выделение
Set GPencil object	Выберите объект Grease Pencil
Set the distance between vertices of the converted  stroke	Задаёт расстояние между вершинами преобразованного штриха
Set the distance between vertices of the converted stroke	Задаёт расстояние между вершинами преобразованного штриха
Set the exact number of vertices that converted strokes will have. Short strokes with few points may contain less vertices than this number.	Задаёт число вершин; короткие штрихи могут содержать меньше точек
Set the minimum and maximum number of vertices that converted GP strokes will have	Задаёт диапазон числа вершин при преобразовании штриха
Set the minimum and maximum number of vertices that converted strokes will have	Задаёт диапазон числа вершин при преобразовании штриха
Shortest edge	Кратчайшее ребро
Simple and fast linear algorithm	Простой быстрый линейный алгоритм
Slower algorithm with better vertex matching	Более медленный алгоритм с точным сопоставлением вершин
Space settings	Настройки интервалов
Strength	Сила
Ten	Десять
Three	Три
Twenty-five	Двадцать пять
Twist	Скручивание
Twist what vertices are connected to each other	Смещает соответствие соединяемых вершин
Use guides	Направляющая
Vertices	Вершины
Vertices are projected on existing edges	Проецирует вершины на существующие рёбра
Vertices are restricted to movement inside the bounding box of the selection	Ограничивает движение габаритной рамкой выделения
View	Вид
Choose a Grease Pencil guide object.	Выберите объект-направляющую Grease Pencil.
No valid open strokes in the active guide.	В активной направляющей нет подходящих открытых штрихов.
Unknown guide mode.	Неизвестный режим направляющей.
Guide contains invalid coordinates.	Направляющая содержит неверные координаты.
Choose local or world distances	Выберите локальные или мировые расстояния
Account for the evaluated object transform	Учитывать итоговое преобразование объекта
Use raw control point coordinates	Использовать локальные координаты контрольных точек
Blend original and target control points	Смешивать исходные и целевые положения точек
Number of smoothing passes	Число проходов сглаживания
Select at least three adjacent control points.	Выберите минимум три соседние контрольные точки.
Straighten needs an open selection.	Для выпрямления нужен открытый участок.
Curve Shape Keys are not supported yet. No changes made.	Ключи формы кривых пока не поддерживаются. Изменений нет.
Selected control points coincide.	Выбранные контрольные точки совпадают.
Invalid target coordinates. No changes made.	Недопустимые целевые координаты. Изменений нет.
Select control points, not only handles.	Выберите контрольные точки, а не только ручки.
'''
RU = {**SHARED, **dict(line.split('\t',1) for line in _RU.splitlines() if line)}
# Avoid registering duplicate shared entries. Blender independently controls interface and tooltip translation.
CATALOG = {'ru_RU': {**{('*',s):t for s,t in RU.items() if ('*',s) not in LATTICE_CATALOG['ru_RU']},
                    **{('Operator',s):RU[s] for s in ('Bridge / Loft','Connect two loops with faces.','Connect several loops with faces.','Move selected vertices into a circle shape','Turn a loop into a smooth curve','Flatten vertices on a best-fitting plane','Stretch selected vertices to active stroke','Relax the loop, so it is smoother','Space the vertices in a regular distribution on the loop') if ('Operator',s) not in LATTICE_CATALOG['ru_RU']}}}
