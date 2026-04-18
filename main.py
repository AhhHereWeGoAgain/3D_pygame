from numpy import radians
from engine.surface import Surface
from engine.resources import Cube

surface = Surface()

cube1 = Cube(
    position=(0, 0, 0),
    rotation=(radians(0), radians(0), 0),
    scale=(1, 1, 1)
)


surface.add_object(cube1)
# surface.add_object(cube2)

surface.run()