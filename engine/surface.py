"""Главный класс поверхности: окно, буфер, камера, проекция и растеризация."""

from math import ceil, floor, sqrt, trunc

from numpy import array, radians, transpose, uint8, zeros
from pygame import display, event, init, mouse, quit, time

from .math import Alg
from .renderer import Renderer
from .ui import UI


class Surface:
    def __init__(self):
        """Создаёт окно, RGB-буфер, камеру, UI и renderer.

        Механика:
            Surface — центральный объект движка. Он хранит размеры окна,
            список объектов, камеру, буфер пикселей и запускает главный цикл.
            Буфер хранится как numpy-массив [H, W, 3], где 3 — RGB-каналы.

        Математика:
            камера задаётся через eye/target/up. Дальше для каждой вершины
            объекта будет применяться цепочка матриц:
                projection @ view @ world @ vertex
        """
        self.W = 1080
        self.H = 1080
        self.debug = False

        init()
        self.screen = display.set_mode((self.W, self.H))
        display.set_caption("Testing 3d")

        mouse.set_visible(False)
        event.set_grab(True)

        self.running = False
        self.clock = time.Clock()

        self.focus_distance = 1.0
        self._eye = Alg.vector(0, 5, 0, 1)
        self._target = Alg.vector(0, 0, 0, 1)
        self._up = Alg.vector(0, 0, 1, 0)

        self.background_color = self.normalize_color((0, 0, 0))
        self.line_color = self.normalize_color((220, 220, 220))
        self.buffer = zeros((self.H, self.W, 3), dtype=uint8)
        self.clear_surface()

        self.objects = []

        self.ui = UI(self)
        self.ui.sync_angles_from_camera()
        self.renderer = Renderer(self)

    def normalize_color(self, color):
        """Приводит цвет к RGB numpy-массиву uint8.

        Механика:
            функция принимает либо одно число яркости, либо RGB-кортеж.
            Одно число превращается в серый цвет (value, value, value).
            Каждый канал ограничивается диапазоном 0..255.

        Математика:
            цвет — это вектор из трёх компонент:
                C = (R, G, B)
            Каждый компонент хранится как 8-битное число, поэтому допустимый
            диапазон равен [0, 255].
        """
        if isinstance(color, (int, float)):
            value = max(0, min(255, int(color)))
            return array([value, value, value], dtype=uint8)

        if len(color) != 3:
            raise ValueError("Цвет должен быть числом или RGB-кортежем из 3 значений")

        return array([
            max(0, min(255, int(color[0]))),
            max(0, min(255, int(color[1]))),
            max(0, min(255, int(color[2]))),
        ], dtype=uint8)

    def add_object(self, obj):
        """Добавляет 3D-объект в сцену.

        Механика:
            объект кладётся в список self.objects. На каждом кадре Surface
            пройдётся по этому списку, пересчитает вершины через матрицы и нарисует
            грани/рёбра в буфер.

        Математика:
            сам объект пока не преобразуется. Его матрица world будет рассчитана
            позже в solve_object_positions().
        """
        self.objects.append(obj)
        print(f"Добавлен объект: {obj.__class__.__name__}")

    def solve_object_positions(self, obj, view, proj):
        """Переводит вершины одного объекта из 3D в экранные координаты.

        Механика:
            берётся world matrix объекта, затем строится MVP-матрица:
                mvp = projection @ view @ world
            Все вершины объекта умножаются на MVP. После этого выполняется
            perspective divide и перевод NDC-координат в пиксели экрана.

        Математика:
            local vertex -> world -> camera/view -> clip -> NDC -> screen.
            NDC получается делением на w:
                ndc = clip.xyz / clip.w
            Экран:
                x = (ndc.x + 1) * 0.5 * W
                y = (1 - ndc.y) * 0.5 * H
        """
        nodes_t = transpose(obj.nodes)
        world = obj.get_world_matrix()

        mvp = proj @ view @ world
        clip_nodes = transpose(mvp @ nodes_t)

        screen_nodes = []
        for v in clip_nodes:
            if v[3] <= 1e-8:
                screen_nodes.append(None)
                continue

            ndc = v[:3] / v[3]

            if ndc[2] < -1 or ndc[2] > 1:
                screen_nodes.append(None)
                continue

            x = int((ndc[0] + 1) * 0.5 * self.W)
            y = int((1 - ndc[1]) * 0.5 * self.H)

            screen_nodes.append((x, y, ndc[2]))

        return {
            "edges": obj.edges,
            "faces": obj.faces,
            "screen_nodes": screen_nodes,
            "edge_color": getattr(obj, "edge_color", self.line_color),
            "face_color": getattr(obj, "face_color", None),
        }

    def solve_positions(self):
        """Пересчитывает экранные координаты всех объектов сцены.

        Механика:
            сначала строится view matrix камеры и projection matrix перспективы.
            Потом каждый объект сцены прогоняется через solve_object_positions().

        Математика:
            view зависит от eye/target/up, projection зависит от fov/aspect/near/far.
            Для каждого объекта используется одна и та же камера и перспектива,
            но своя world matrix.
        """
        view = Alg.cam_matrix(
            eye=self._eye,
            target=self._target,
            up=self._up,
        )

        proj = Alg.perspective_matrix(
            fov=radians(60),
            aspect=self.W / self.H,
            z_near=0.1,
            z_far=100.0,
        )

        solved_objects = []
        for obj in self.objects:
            solved_objects.append(self.solve_object_positions(obj, view, proj))

        return solved_objects

    @property
    def eye(self):
        """Возвращает позицию камеры в мире.

        Механика:
            eye — это точка, где находится камера.

        Математика:
            eye хранится как однородный вектор с w = 1, потому что это позиция,
            на которую должен влиять перенос.
        """
        return self._eye

    @eye.setter
    def eye(self, eye):
        """Устанавливает позицию камеры как однородную точку.

        Механика:
            входной массив/список приводится к Alg.vector(..., w=1.0).

        Математика:
            w = 1 означает точку пространства, а не направление.
        """
        self._eye = Alg.vector(float(eye[0]), float(eye[1]), float(eye[2]), 1.0)
        if self.debug:
            print(f"eye -> {self._eye}, dtype={self._eye.dtype}")

    @property
    def target(self):
        """Возвращает точку, в которую смотрит камера.

        Механика:
            target не является направлением сам по себе. Направление взгляда
            получается как target - eye.

        Математика:
            target хранится с w = 1, потому что это точка в мировом пространстве.
        """
        return self._target

    @target.setter
    def target(self, target):
        """Устанавливает точку взгляда камеры.

        Механика:
            вход приводится к Alg.vector(..., w=1.0).

        Математика:
            направление взгляда потом считается как normalize(target - eye).
        """
        self._target = Alg.vector(float(target[0]), float(target[1]), float(target[2]), 1.0)
        if self.debug:
            print(f"target -> {self._target}, dtype={self._target.dtype}")

    @property
    def up(self):
        """Возвращает вектор верха камеры.

        Механика:
            up задаёт, какая сторона камеры считается верхней. В текущей системе
            используется Z-up: (0, 0, 1).

        Математика:
            up хранится с w = 0, потому что это направление, а не точка.
        """
        return self._up

    @up.setter
    def up(self, up):
        """Устанавливает вектор верха камеры.

        Механика:
            вход приводится к Alg.vector(..., w=0.0).

        Математика:
            w = 0 означает, что перенос не должен менять этот вектор.
        """
        self._up = Alg.vector(float(up[0]), float(up[1]), float(up[2]), 0.0)
        if self.debug:
            print(f"up -> {self._up}, dtype={self._up.dtype}")

    def run(self):
        """Запускает главный цикл приложения.

        Механика:
            каждый кадр очищается буфер, обрабатываются события, обновляется UI,
            пересчитываются координаты объектов, рисуются грани, затем рёбра,
            после чего Renderer выводит буфер на экран.

        Математика:
            dt = clock.tick(60) / 1000 нужен для движения со скоростью,
            не зависящей от FPS. Порядок отрисовки пока простой: сначала face,
            потом edge. Полного z-buffer здесь ещё нет.
        """
        self.running = True

        while self.running:
            dt = self.clock.tick(60) / 1000.0

            self.clear_surface()

            for e in event.get():
                self.ui.handle(e)

            if not self.running:
                break

            self.ui.update(dt)

            solved_objects = self.solve_positions()

            for solved in solved_objects:
                self.draw_faces(
                    solved["faces"],
                    solved["screen_nodes"],
                    solved["face_color"],
                )

            for solved in solved_objects:
                self.draw_edges(
                    solved["edges"],
                    solved["screen_nodes"],
                    solved["edge_color"],
                )

            self.renderer.render()

    def draw_faces(self, faces, screen_nodes, color):
        """Рисует залитые треугольные грани объекта.

        Механика:
            каждая face — это тройка индексов вершин. Индексы берутся из
            screen_nodes, и если все три экранные точки существуют, вызывается
            draw_filled_triangle().

        Математика:
            текущий растеризатор умеет заливать только треугольники. Поэтому
            грани с количеством вершин не равным 3 пропускаются.
        """
        if color is None or faces is None or len(faces) == 0:
            return

        for face in faces:
            if len(face) != 3:
                continue

            i, j, k = int(face[0]), int(face[1]), int(face[2])
            p1 = screen_nodes[i]
            p2 = screen_nodes[j]
            p3 = screen_nodes[k]

            if p1 is None or p2 is None or p3 is None:
                continue

            self.draw_filled_triangle(p1, p2, p3, color)

    def draw_edges(self, edges, screen_nodes, color):
        """Рисует каркасные рёбра объекта.

        Механика:
            каждое ребро — это пара индексов вершин. Если обе вершины прошли
            проекцию и не равны None, между ними рисуется линия.

        Математика:
            линия уже рисуется в 2D-координатах экрана. 3D-математика к этому
            моменту закончена: x/y — это пиксели окна.
        """
        if edges is None or len(edges) == 0:
            return

        for edge in edges:
            i, j = int(edge[0]), int(edge[1])

            p1 = screen_nodes[i]
            p2 = screen_nodes[j]

            if p1 is None or p2 is None:
                continue

            x1, y1 = int(p1[0]), int(p1[1])
            x2, y2 = int(p2[0]), int(p2[1])

            self.draw_line((x1, y1), (x2, y2), color)

    def draw_filled_triangle(self, p1, p2, p3, color):
        """Заливает треугольник быстрым scanline-алгоритмом.

        Механика:
            три точки сортируются по y: верхняя, средняя, нижняя. Затем алгоритм
            идёт по строкам экрана от верхнего y к нижнему y. Для каждой строки
            находятся две точки пересечения с краями треугольника, после чего
            горизонтальный отрезок между ними закрашивается numpy-срезом.

        Математика:
            пересечение стороны AB со строкой y считается линейной интерполяцией:
                x = ax + (y - ay) * (bx - ax) / (by - ay)
            Это быстрее, чем проверять каждый пиксель внутри bounding box.
            Важно: z-buffer здесь пока не используется.
        """
        color = self.normalize_color(color)

        points = [
            (float(p1[0]), float(p1[1])),
            (float(p2[0]), float(p2[1])),
            (float(p3[0]), float(p3[1])),
        ]
        points.sort(key=lambda p: p[1])

        x1, y1 = points[0]
        x2, y2 = points[1]
        x3, y3 = points[2]

        if abs(y3 - y1) < 1e-8:
            return

        def interpolate_x(ax, ay, bx, by, y):
            """Находит X пересечения стороны треугольника с горизонтальной строкой.

            Механика:
                сторона задаётся двумя точками A(ax, ay) и B(bx, by).
                Для конкретного y нужно понять, где эта сторона проходит по X.

            Математика:
                это обычная линейная интерполяция между ax и bx по доле пути
                от ay до by:
                    t = (y - ay) / (by - ay)
                    x = ax + t * (bx - ax)
            """
            if abs(by - ay) < 1e-8:
                return ax
            return ax + (y - ay) * (bx - ax) / (by - ay)

        y_start = max(0, int(ceil(y1)))
        y_end = min(self.H - 1, int(floor(y3)))

        for y in range(y_start, y_end + 1):
            xa = interpolate_x(x1, y1, x3, y3, y)

            if y < y2:
                if abs(y2 - y1) < 1e-8:
                    xb = interpolate_x(x2, y2, x3, y3, y)
                else:
                    xb = interpolate_x(x1, y1, x2, y2, y)
            else:
                if abs(y3 - y2) < 1e-8:
                    xb = interpolate_x(x1, y1, x2, y2, y)
                else:
                    xb = interpolate_x(x2, y2, x3, y3, y)

            x_start = max(0, int(ceil(min(xa, xb))))
            x_end = min(self.W - 1, int(floor(max(xa, xb))))

            if x_start <= x_end:
                self.buffer[y, x_start:x_end + 1] = color

    def set_pixel(self, x, y, color):
        """Безопасно ставит один пиксель в RGB-буфер.

        Механика:
            сначала проверяется, что координаты находятся внутри экрана.
            Затем цвет нормализуется и записывается в buffer[y, x].

        Математика:
            экранный буфер индексируется как матрица: строка y, столбец x.
        """
        if 0 <= x < self.W and 0 <= y < self.H:
            self.buffer[y, x] = self.normalize_color(color)

    def get_pixel(self, x, y):
        """Возвращает цвет пикселя из RGB-буфера.

        Механика:
            если координаты внутри экрана, возвращается копия RGB-значения.
            Если координаты вне экрана, возвращается чёрный цвет.

        Математика:
            цвет — это вектор (R, G, B), а не одно число яркости.
        """
        if 0 <= x < self.W and 0 <= y < self.H:
            return self.buffer[y, x].copy()
        return array([0, 0, 0], dtype=uint8)

    def clear_surface(self, color=None):
        """Очищает экранный RGB-буфер выбранным цветом.

        Механика:
            новый массив каждый кадр не создаётся. Вместо этого весь существующий
            buffer заполняется цветом через numpy-срез, что быстрее и стабильнее.

        Математика:
            операция buffer[:, :] = color присваивает один RGB-вектор всем
            пикселям изображения.
        """
        if color is None:
            color = self.background_color
        else:
            color = self.normalize_color(color)

        self.buffer[:, :] = color

    def draw_line(self, point1: tuple, point2: tuple, color):
        """Рисует 2D-линию между двумя экранными точками.

        Механика:
            считается разница координат, длина линии, затем делается шаг по X и Y.
            На каждом шаге ставится пиксель. Это простой алгоритм DDA.

        Математика:
            direction = (x2 - x1, y2 - y1)
            length = sqrt(dx^2 + dy^2)
            step = direction / length
            Точки линии приближённо идут как:
                p(i) = p1 + step * i
        """
        color = self.normalize_color(color)

        x1, y1 = point1
        x2, y2 = point2

        c1 = x2 - x1
        c2 = y2 - y1
        length = sqrt(c1 * c1 + c2 * c2)

        if length == 0:
            self._set_pixel_raw(x1, y1, color)
            return 0

        x_step = c1 / length
        y_step = c2 / length

        for i in range(int(length) + 1):
            self._set_pixel_raw(trunc(x1 + x_step * i), trunc(y1 + y_step * i), color)

        return 1

    def _set_pixel_raw(self, x, y, color):
        """Быстро ставит пиксель уже нормализованным цветом.

        Механика:
            метод не вызывает normalize_color, поэтому подходит для внутренних
            циклов отрисовки линий, где цвет уже заранее подготовлен.

        Математика:
            координаты всё равно проверяются по границам экрана, чтобы не выйти
            за пределы массива buffer[y, x].
        """
        if 0 <= x < self.W and 0 <= y < self.H:
            self.buffer[y, x] = color

    def stop(self):
        """Останавливает главный цикл и корректно закрывает pygame.

        Механика:
            running ставится в False, захват мыши выключается, курсор возвращается,
            затем вызывается pygame.quit().

        Математика:
            здесь нет 3D-математики; это очистка состояния приложения.
        """
        self.running = False
        event.set_grab(False)
        mouse.set_visible(True)
        quit()

    def __del__(self):
        """Страховочная очистка pygame при уничтожении объекта Surface.

        Механика:
            если объект удаляется не через stop(), метод пытается вернуть мышь
            и закрыть pygame. Исключения подавляются, потому что при завершении
            программы часть pygame уже может быть выгружена.

        Математика:
            здесь нет вычислительной геометрии; это только безопасное завершение.
        """
        try:
            event.set_grab(False)
            mouse.set_visible(True)
            quit()
        except Exception:
            pass
