from pygame import display, init, quit, event, surfarray
from .ui import UI
from .renderer import Renderer
from .math import Alg
from numpy import zeros, uint8, transpose, radians
from math import sqrt, trunc


class Surface:
    def __init__(self):
        self.W = 1080
        self.H = 1080

        init()
        self.screen = display.set_mode((self.W, self.H))
        display.set_caption("Testing 3d")

        self.running = False
        self.ui = UI(self)
        self.renderer = Renderer(self)
        self.pixels = surfarray.array2d(self.screen)
        self.buffer = zeros((self.H, self.W), dtype=uint8)
        self.focus_distance = 1

        self._eye = Alg.vector(0, 5, 0, 1)
        self._target = Alg.vector(0, 0, 0, 1)
        self._up = Alg.vector(0, 0, 1, 0)

        self.objects = []

    def add_object(self, obj):
        self.objects.append(obj)
        print(f"Добавлен объект: {obj.__class__.__name__}")

    def solve_object_positions(self, obj, view, proj):

        """Сделал ограничение для проблемной позиции"""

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

        return obj.edges, screen_nodes

    def solve_positions(self):
        view = Alg.cam_matrix(
            eye=self._eye,
            target=self._target,
            up=self._up
        )

        proj = Alg.perspective_matrix(
            fov=radians(60),
            aspect=self.W / self.H,
            z_near=0.1,
            z_far=100.0
        )

        solved_objects = []
        for obj in self.objects:
            edges, screen_nodes = self.solve_object_positions(obj, view, proj)
            solved_objects.append((edges, screen_nodes))

        return solved_objects

    @property
    def eye(self):
        return self._eye

    @eye.setter
    def eye(self, eye):
        self._eye = Alg.vector(float(eye[0]), float(eye[1]), float(eye[2]), 1.0)
        print(f"eye -> {self._eye}, dtype={self._eye.dtype}")

    @property
    def target(self):
        return self._target

    @target.setter
    def target(self, target):
        self._target = Alg.vector(float(target[0]), float(target[1]), float(target[2]), 1.0)
        print(f"target -> {self._target}, dtype={self._target.dtype}")

    @property
    def up(self):
        return self._up

    @up.setter
    def up(self, up):
        self._up = Alg.vector(float(up[0]), float(up[1]), float(up[2]), 0.0)
        print(f"up -> {self._up}, dtype={self._up.dtype}")

    def run(self):
        self.running = True

        while self.running:
            self.clear_surface()

            for e in event.get():
                self.ui.handle(e)

            solved_objects = self.solve_positions()

            for edges, screen_nodes in solved_objects:
                for edge in edges:
                    """Тут сделал ограничения - то, почему у нас была отрисовка линий,
                      которых не должно было сущесвтовать"""
                    i, j = int(edge[0]), int(edge[1])

                    p1 = screen_nodes[i]
                    p2 = screen_nodes[j]

                    if p1 is None or p2 is None:
                        continue
                    
                    x1, y1 = int(p1[0]), int(p1[1])
                    x2, y2 = int(p2[0]), int(p2[1])

                    self.draw_line((x1, y1), (x2, y2), 100)

            self.renderer.render()

    def set_pixel(self, x, y, brightness):
        if brightness <= 255 and brightness >= 0 and 0 <= x < self.W and 0 <= y < self.H:
            self.buffer[y, x] = brightness

    def get_pixel(self, x, y):
        if 0 <= x < self.W and 0 <= y < self.H:
            return self.buffer[y, x]
        return 0

    def clear_surface(self):
        self.buffer = zeros((self.H, self.W), dtype=uint8)

    def draw_line(self, point1: tuple, point2: tuple, brightness):
        x1, y1 = point1
        x2, y2 = point2

        c1 = x2 - x1
        c2 = y2 - y1
        length = sqrt(c1 * c1 + c2 * c2)

        if length == 0:
            self.set_pixel(x1, y1, brightness)
            return 0

        x_step = c1 / length
        y_step = c2 / length

        for i in range(int(length)):
            self.set_pixel(trunc(x1 + x_step * i), trunc(y1 + y_step * i), brightness)

        return 1

    def stop(self):
        quit()

    def __del__(self):
        quit()