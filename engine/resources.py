"""3D-ресурсы: базовый объект, куб, плоскость и сеточная плоскость."""

from .math import Alg


class Object3D:
    def __init__(
        self,
        nodes,
        edges=None,
        faces=None,
        position=(0, 0, 0),
        rotation=(0, 0, 0),
        scale=(1, 1, 1),
        edge_color=(220, 220, 220),
        face_color=None,
    ):
        """Создаёт базовый 3D-объект из вершин, рёбер и граней.

        Механика:
            nodes — список вершин в локальных координатах объекта;
            edges — пары индексов вершин для каркасной отрисовки;
            faces — тройки индексов вершин для заливки треугольников.
            position, rotation и scale не меняют сами вершины напрямую, а потом
            используются для построения world matrix.

        Математика:
            каждая вершина сначала находится в локальном пространстве объекта.
            Матрица world переводит её в мировое пространство:
                world = translation * rotation * scale
        """
        self.nodes = Alg.matrix(nodes)
        self.edges = Alg.matrix(edges or [])
        self.faces = Alg.matrix(faces or [])

        self.position = [float(position[0]), float(position[1]), float(position[2])]
        self.rotation = [float(rotation[0]), float(rotation[1]), float(rotation[2])]
        self.scale = [float(scale[0]), float(scale[1]), float(scale[2])]

        self.edge_color = edge_color
        self.face_color = face_color

    def get_world_matrix(self):
        """Собирает матрицу объекта: масштаб, поворот и перенос.

        Механика:
            отдельно создаются матрицы scale, rotation, translation, затем они
            перемножаются в одну world matrix.

        Математика:
            return tm @ rm @ sm
            При умножении world @ vertex операции применяются справа налево:
                1) sm масштабирует вершину;
                2) rm поворачивает уже масштабированную вершину;
                3) tm переносит её в нужное место мира.
        """
        sm = Alg.scale_matrix(self.scale[0], self.scale[1], self.scale[2])
        rm = Alg.rotating_matrix(self.rotation[0], self.rotation[1], self.rotation[2])
        tm = Alg.translation_matrix(self.position[0], self.position[1], self.position[2])

        return tm @ rm @ sm


class Cube(Object3D):
    def __init__(
        self,
        position=(0, 0, 0),
        rotation=(0, 0, 0),
        scale=(1, 1, 1),
        edge_color=(220, 220, 220),
        face_color=None,
    ):
        """Создаёт куб из 8 вершин, 12 рёбер и 12 треугольников.

        Механика:
            куб задаётся вручную в локальных координатах от -1 до 1.
            edges используются для каркаса, faces — для потенциальной заливки.
            Каждая квадратная сторона куба разбита на два треугольника.

        Математика:
            грань из четырёх точек нельзя напрямую залить текущим растеризатором,
            потому что он рисует треугольники. Поэтому квадрат:
                [a, b, c, d]
            разбивается на:
                [a, b, c] и [a, c, d]
        """
        nodes = [
            Alg.vector(-1,  1,  1),
            Alg.vector(-1,  1, -1),
            Alg.vector( 1,  1, -1),
            Alg.vector( 1,  1,  1),
            Alg.vector(-1, -1,  1),
            Alg.vector(-1, -1, -1),
            Alg.vector( 1, -1, -1),
            Alg.vector( 1, -1,  1),
        ]

        edges = [
            [0, 1], [1, 2], [2, 3], [3, 0],
            [0, 4], [1, 5], [2, 6], [3, 7],
            [4, 5], [5, 6], [6, 7], [7, 4],
        ]

        faces = [
            [0, 1, 2], [0, 2, 3],
            [4, 7, 6], [4, 6, 5],
            [0, 4, 5], [0, 5, 1],
            [3, 2, 6], [3, 6, 7],
            [0, 3, 7], [0, 7, 4],
            [1, 5, 6], [1, 6, 2],
        ]

        super().__init__(
            nodes=nodes,
            edges=edges,
            faces=faces,
            position=position,
            rotation=rotation,
            scale=scale,
            edge_color=edge_color,
            face_color=face_color,
        )


class Plane(Object3D):
    def __init__(
        self,
        width=10,
        depth=10,
        position=(0, 0, 0),
        rotation=(0, 0, 0),
        scale=(1, 1, 1),
        edge_color=(80, 120, 80),
        face_color=(35, 70, 35),
    ):
        """Создаёт простую прямоугольную плоскость из 2 треугольников.

        Механика:
            плоскость лежит в локальной плоскости X/Y, а Z = 0.
            У неё 4 вершины, внешний контур из 4 рёбер и 2 треугольника для заливки.

        Математика:
            прямоугольник делится диагональю на два треугольника:
                [0, 1, 2] и [0, 2, 3]
            Такой формат подходит текущей функции draw_filled_triangle.
        """
        half_w = float(width) / 2.0
        half_d = float(depth) / 2.0

        nodes = [
            Alg.vector(-half_w, -half_d, 0),
            Alg.vector( half_w, -half_d, 0),
            Alg.vector( half_w,  half_d, 0),
            Alg.vector(-half_w,  half_d, 0),
        ]

        edges = [
            [0, 1],
            [1, 2],
            [2, 3],
            [3, 0],
        ]

        faces = [
            [0, 1, 2],
            [0, 2, 3],
        ]

        super().__init__(
            nodes=nodes,
            edges=edges,
            faces=faces,
            position=position,
            rotation=rotation,
            scale=scale,
            edge_color=edge_color,
            face_color=face_color,
        )


class GridPlane(Object3D):
    def __init__(
        self,
        width=10,
        depth=10,
        segments_x=16,
        segments_y=16,
        position=(0, 0, 0),
        rotation=(0, 0, 0),
        scale=(1, 1, 1),
        edge_color=(80, 120, 80),
        face_color=(35, 70, 35),
        show_grid=False,
    ):
        """Создаёт пол из сетки маленьких треугольников.

        Механика:
            вместо одного большого прямоугольника создаётся регулярная сетка.
            Каждый квадрат сетки превращается в два треугольника. Это уменьшает
            визуальную проблему, когда из-за простого clipping пропадает сразу
            половина пола.

        Математика:
            координаты вершин равномерно распределяются по X и Y:
                x = -width/2 + width * ix / segments_x
                y = -depth/2 + depth * iy / segments_y
            Индекс вершины в одномерном списке считается как:
                index = iy * (segments_x + 1) + ix
        """
        segments_x = max(1, int(segments_x))
        segments_y = max(1, int(segments_y))

        half_w = float(width) / 2.0
        half_d = float(depth) / 2.0

        nodes = []
        for iy in range(segments_y + 1):
            y = -half_d + depth * (iy / segments_y)
            for ix in range(segments_x + 1):
                x = -half_w + width * (ix / segments_x)
                nodes.append(Alg.vector(x, y, 0))

        def node_index(ix, iy):
            """Возвращает индекс вершины сетки по её координатам ix/iy.

            Механика:
                вершины хранятся не как двумерная таблица, а как один список.
                Сначала идут все вершины первой строки, потом второй и так далее.

            Математика:
                в строке segments_x + 1 вершин, поэтому переход на следующую
                строку добавляет segments_x + 1 к индексу.
            """
            return iy * (segments_x + 1) + ix

        faces = []
        for iy in range(segments_y):
            for ix in range(segments_x):
                a = node_index(ix, iy)
                b = node_index(ix + 1, iy)
                c = node_index(ix + 1, iy + 1)
                d = node_index(ix, iy + 1)

                faces.append([a, b, c])
                faces.append([a, c, d])

        edges = []

        if show_grid:
            for iy in range(segments_y + 1):
                for ix in range(segments_x):
                    edges.append([node_index(ix, iy), node_index(ix + 1, iy)])

            for ix in range(segments_x + 1):
                for iy in range(segments_y):
                    edges.append([node_index(ix, iy), node_index(ix, iy + 1)])
        else:
            edges.extend([
                [node_index(0, 0), node_index(segments_x, 0)],
                [node_index(segments_x, 0), node_index(segments_x, segments_y)],
                [node_index(segments_x, segments_y), node_index(0, segments_y)],
                [node_index(0, segments_y), node_index(0, 0)],
            ])

        super().__init__(
            nodes=nodes,
            edges=edges,
            faces=faces,
            position=position,
            rotation=rotation,
            scale=scale,
            edge_color=edge_color,
            face_color=face_color,
        )
