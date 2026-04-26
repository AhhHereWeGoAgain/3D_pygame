"""Управление камерой: мышь, клавиши и пересчёт направления взгляда."""

from math import asin, atan2, cos, degrees, radians, sqrt, sin

from pygame import (
    KEYDOWN,
    MOUSEMOTION,
    QUIT,
    K_ESCAPE,
    K_a,
    K_s,
    K_d,
    K_w,
    K_LSHIFT,
    K_SPACE,
    key,
)

from .math import Alg


class UI:
    def __init__(self, surface):
        """Инициализирует контроллер камеры и параметры управления.

        Механика:
            UI хранит ссылку на Surface, чтобы менять eye/target камеры.
            step оставлен для разовых движений, а move_speed используется для
            плавного движения через dt в update().

        Математика:
            направление взгляда хранится не напрямую как вектор, а как два угла:
                fi     — горизонтальный угол вокруг Z, yaw;
                thetta — вертикальный угол, pitch.
            Потом эти углы превращаются в forward-вектор через sin/cos.
        """
        self.surface = surface

        self.step = 0.5
        self.move_speed = 3.0

        self.fi = -90.0
        self.thetta = 0.0
        self.mouse_sens = 0.2

    def sync_angles_from_camera(self):
        """Синхронизирует углы fi/thetta с текущими eye и target.

        Механика:
            берётся направление target - eye, то есть куда камера уже смотрит.
            Из этого направления вычисляются горизонтальный и вертикальный углы.
            Это нужно, чтобы при первом движении мыши target не прыгал.

        Математика:
            fi = atan2(y, x) — угол направления на плоскости X/Y;
            thetta = asin(z / length) — вертикальный угол направления;
            length = sqrt(x^2 + y^2 + z^2) становится focus_distance.
        """
        eye = self.surface.eye
        target = self.surface.target

        direction = Alg.substruct(target, eye)

        x = direction[0]
        y = direction[1]
        z = direction[2]

        length = sqrt(x * x + y * y + z * z)
        if length < 1e-8:
            length = 1.0

        self.surface.focus_distance = length

        self.fi = degrees(atan2(y, x))

        z_normalized = z / length
        z_normalized = max(-1.0, min(1.0, z_normalized))
        self.thetta = degrees(asin(z_normalized))

    def apply_view_angles(self):
        """Пересчитывает target камеры из углов fi/thetta.

        Механика:
            eye остаётся на месте. Меняется только target, то есть точка,
            в которую смотрит камера. target ставится на расстоянии
            focus_distance от eye по вычисленному forward-направлению.

        Математика:
            forward_x = cos(pitch) * cos(yaw)
            forward_y = cos(pitch) * sin(yaw)
            forward_z = sin(pitch)
            target = eye + forward * focus_distance
        """
        r = float(self.surface.focus_distance)

        fi_rad = radians(self.fi)
        thetta_rad = radians(self.thetta)

        eye = self.surface.eye
        x0, y0, z0 = eye[0], eye[1], eye[2]

        forward_x = cos(thetta_rad) * cos(fi_rad)
        forward_y = cos(thetta_rad) * sin(fi_rad)
        forward_z = sin(thetta_rad)

        self.surface.target = Alg.vector(
            x0 + r * forward_x,
            y0 + r * forward_y,
            z0 + r * forward_z,
            1.0,
        )

    def view_by_mouse(self, rel):
        """Поворачивает камеру по относительному движению мыши.

        Механика:
            pygame отдаёт rel = (dx, dy), то есть насколько мышь сдвинулась
            с прошлого кадра. dx меняет горизонтальный угол fi, dy меняет
            вертикальный угол thetta. После изменения углов пересчитывается target.

        Математика:
            fi можно вращать бесконечно по кругу, поэтому он заворачивается
            в диапазон [-180, 180]. thetta ограничивается до [-89, 89], чтобы
            forward не стал параллелен up и матрица камеры не выродилась.
        """
        dx, dy = rel

        self.fi += dx * self.mouse_sens
        self.thetta -= dy * self.mouse_sens

        self.fi = (self.fi + 180.0) % 360.0 - 180.0

        if self.thetta > 89.0:
            self.thetta = 89.0
        elif self.thetta < -89.0:
            self.thetta = -89.0

        self.apply_view_angles()

    def update(self, dt):
        """Обрабатывает непрерывное движение камеры при удержании клавиш.

        Механика:
            key.get_pressed() показывает текущее состояние клавиш, а не разовое
            событие KEYDOWN. Поэтому камера движется плавно, пока клавиша зажата.

        Математика:
            step = speed * dt. dt — время кадра в секундах. Благодаря этому
            движение не зависит от FPS: при 30 и 120 FPS скорость будет одинаковой.
        """
        keys = key.get_pressed()
        step = self.move_speed * dt

        if keys[K_d]:
            self._move_camera_right(-step)

        if keys[K_a]:
            self._move_camera_right(step)

        if keys[K_SPACE]:
            self._move_camera_absolute(dz=step)

        if keys[K_LSHIFT]:
            self._move_camera_absolute(dz=-step)

        if keys[K_w]:
            self._move_camera_forward(step)

        if keys[K_s]:
            self._move_camera_forward(-step)

    def _move_camera_absolute(self, dx=0, dy=0, dz=0):
        """Сдвигает камеру и target на одинаковый абсолютный вектор.

        Механика:
            меняется и eye, и target. Поэтому камера не поворачивается, а именно
            переносится целиком вместе с направлением взгляда.

        Математика:
            eye' = eye + (dx, dy, dz)
            target' = target + (dx, dy, dz)
            Вектор target - eye остаётся тем же, значит направление взгляда не меняется.
        """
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
        """Сдвигает камеру вправо/влево относительно текущего взгляда.

        Механика:
            сначала считается forward = target - eye, затем через cross(up, forward)
            находится right-вектор. После этого eye и target сдвигаются на right * step.

        Математика:
            right = normalize(cross(up, forward))
            eye' = eye + right * step
            target' = target + right * step
            Если step отрицательный, камера идёт влево.
        """
        eye = self.surface.eye.astype(float).copy()
        target = self.surface.target.astype(float).copy()
        up = self.surface.up.astype(float).copy()

        forward = Alg.normalize(Alg.substruct(target, eye))
        right = Alg.normalize(Alg.cross_vec(up, forward))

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
        """Сдвигает камеру вперёд/назад по направлению взгляда.

        Механика:
            forward считается как target - eye. Затем eye и target одинаково
            сдвигаются вдоль этого направления. Положительный step — вперёд,
            отрицательный step — назад.

        Математика:
            forward = normalize(target - eye)
            shift = forward * step
            eye' = eye + shift
            target' = target + shift
        """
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
        """Обрабатывает разовые события pygame.

        Механика:
            MOUSEMOTION отвечает за поворот камеры, KEYDOWN ESCAPE — за выход,
            QUIT — за закрытие окна. Непрерывное движение клавишами находится
            отдельно в update(dt), чтобы движение не зависело от частоты KEYDOWN.

        Математика:
            при движении мыши меняются углы fi/thetta, после чего target
            пересчитывается по сферическим координатам вокруг eye.
        """
        if e.type == MOUSEMOTION:
            self.view_by_mouse(e.rel)
            return

        if e.type == KEYDOWN:
            if e.key == K_ESCAPE:
                self.surface.stop()
                return

        if e.type == QUIT:
            self.surface.stop()
            return
