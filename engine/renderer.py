from pygame import gfxdraw, surfarray,  display
from numpy import stack, transpose

class Renderer:
    def __init__(self, surface):
        self.surface = surface

    def render(self):
        rgb = stack([transpose(self.surface.buffer)] * 3, axis=-1)
        surfarray.blit_array(self.surface.screen, rgb)
        display.flip()