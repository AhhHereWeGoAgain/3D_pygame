"""Точка запуска тестовой сцены.

Создаёт Surface, добавляет сеточный пол и куб, затем запускает главный цикл.
"""

from numpy import radians
from engine.surface import Surface
from engine.resources import Cube, GridPlane


surface = Surface()

cube1 = Cube(
    position=(0, 0, 0),
    rotation=(radians(0), radians(0), 0),
    scale=(1, 1, 1),
    edge_color=(220, 220, 220),
)

floor = GridPlane(
    width=16,
    depth=16,
    segments_x=16,
    segments_y=16,
    position=(0, 0, -1.2),
    edge_color=(80, 120, 80),
    face_color=(25, 70, 35),
    show_grid=False,
)

surface.add_object(floor)
surface.add_object(cube1)

surface.run()
