"""Вывод RGB-буфера движка на окно pygame."""

from numpy import ascontiguousarray, transpose
from pygame import display, surfarray


class Renderer:
    def __init__(self, surface):
        """Сохраняет ссылку на Surface, из которого берётся экранный буфер.

        Механика:
            Surface хранит self.screen и self.buffer. Renderer ничего не считает
            по 3D-математике, он только переносит готовую картинку из numpy-массива
            в окно pygame.
        """
        self.surface = surface

    def render(self):
        """Копирует RGB-buffer в pygame-окно и показывает новый кадр.

        Механика:
            внутри движка буфер хранится как [H, W, RGB], то есть [y, x, цвет].
            pygame.surfarray.blit_array ждёт [W, H, RGB], то есть [x, y, цвет].
            Поэтому перед выводом делается transpose осей 0 и 1.

        Математика:
            здесь нет 3D-преобразований; это только перестановка индексов массива:
            buffer[y, x] -> rgb[x, y].
        """
        rgb = ascontiguousarray(transpose(self.surface.buffer, (1, 0, 2)))
        surfarray.blit_array(self.surface.screen, rgb)
        display.flip()
