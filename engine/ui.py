from pygame import (
    QUIT, KEYDOWN, MOUSEMOTION,
    K_ESCAPE,
    K_LEFT, K_RIGHT, K_UP, K_DOWN, K_PAGEUP, K_PAGEDOWN,
    K_b, K_f
)

from numpy import cos, sin, radians
from .math import Alg

class UI:
    def __init__(self, surface):
        self.surface = surface
        self.step = 0.5

        self.fi = -90.0
        self.thetta = 0.0
        self.mouse_sens = 0.2

    def _move_target(self, dx=0, dy=0, dz=0):
        target = self.surface.target.astype(float).copy()
        target[0] += dx
        target[1] += dy
        target[2] += dz
        self.surface.target = target

        if dx > 0:
            print(f"Сдвинул target вправо на {dx}")
        elif dx < 0:
            print(f"Сдвинул target влево на {-dx}")

        if dy > 0:
            print(f"Сдвинул target вверх по y на {dy}")
        elif dy < 0:
            print(f"Сдвинул target вниз по y на {-dy}")

        if dz > 0:
            print(f"Сдвинул target вверх по z на {dz}")
        elif dz < 0:
            print(f"Сдвинул target вниз по z на {-dz}")

    def view_by_mouse(self, rel):
        """Абсолютный поворот перевел в относительный
            Сделал ограничение на поворот для thetta"""
        dx, dy = rel

        self.fi += dx * self.mouse_sens
        self.thetta -= dy * self.mouse_sens

        if self.thetta > 89.0:
            self.thetta = 89.0
        elif self.thetta < -89.0:
            self.thetta = -89.0

        r = float(self.surface.focus_distance)

        fi_rad = radians(self.fi)
        thetta_rad = radians(self.thetta)

        eye = self.surface.eye
        x0, y0, z0 = eye[0], eye[1], eye[2]

        x_spferic = x0 + r * cos(thetta_rad) * cos(fi_rad)
        y_spferic = y0 + r * cos(thetta_rad) * sin(fi_rad)
        z_spferic = z0 + r * sin(thetta_rad)

        self.surface.target = Alg.vector(x_spferic, y_spferic, z_spferic, 1.0)
    
    def _move_camera_absolute(self, dx=0, dy=0, dz=0):
        eye = self.surface.eye.astype(float).copy()
        target = self.surface.target.astype(float).copy()

        eye[0] += dx
        eye[1] += dy
        eye[2] += dz

        target[0] += dx
        target[1] += dy
        target[2] += dz

        self.surface.eye = eye
        self.surface.target = target
    
    def _move_camera_right(self, step):
        eye = self.surface.eye.astype(float).copy()
        target = self.surface.target.astype(float).copy()
        up = self.surface.up.astype(float).copy()

        forward = Alg.normalize(Alg.substruct(target, eye))
        right = Alg.normalize(Alg.cross_vec(forward, up))

        shift = right[:3] * step

        eye[0] += shift[0]
        eye[1] += shift[1]
        eye[2] += shift[2]

        target[0] += shift[0]
        target[1] += shift[1]
        target[2] += shift[2]

        self.surface.eye = eye
        self.surface.target = target
    
    def _move_camera_forward(self, step):
        eye = self.surface.eye.astype(float).copy()
        target = self.surface.target.astype(float).copy()

        forward = Alg.normalize(Alg.substruct(target, eye))
        shift = forward[:3] * step

        eye[0] += shift[0]
        eye[1] += shift[1]
        eye[2] += shift[2]

        target[0] += shift[0]
        target[1] += shift[1]
        target[2] += shift[2]

        self.surface.eye = eye
        self.surface.target = target
            

    def handle(self, e):
        if e.type == MOUSEMOTION:
            self.view_by_mouse(e.rel)

        if e.type == KEYDOWN:
            if e.key == K_LEFT:
                self._move_camera_right(-self.step)
                return

            if e.key == K_RIGHT:
                self._move_camera_right(self.step)
                return
            
            if e.key == K_UP:
                self._move_camera_absolute(dz=self.step)
                return

            if e.key == K_DOWN:
                self._move_camera_absolute(dz=-self.step)
                return
            
            if e.key == K_f:
                self._move_camera_forward(-self.step)
                return

            if e.key == K_b:
                self._move_camera_forward(self.step)
                return

            if e.key == K_ESCAPE:
                self.surface.running = False
                self.surface.stop()
                return
            
        if e.type == QUIT:
            self.surface.running = False
            self.surface.stop()
            return 