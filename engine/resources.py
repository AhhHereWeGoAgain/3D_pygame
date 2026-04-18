from .math import Alg


class Object3D:
    def __init__(
        self,
        nodes,
        edges,
        position=(0, 0, 0),
        rotation=(0, 0, 0),
        scale=(1, 1, 1)
    ):
        self.nodes = Alg.matrix(nodes)
        self.edges = Alg.matrix(edges)

        self.position = [float(position[0]), float(position[1]), float(position[2])]
        self.rotation = [float(rotation[0]), float(rotation[1]), float(rotation[2])]
        self.scale = [float(scale[0]), float(scale[1]), float(scale[2])]

    def get_world_matrix(self):
        sm = Alg.scale_matrix(self.scale[0], self.scale[1], self.scale[2])
        rm = Alg.rotating_matrix(self.rotation[0], self.rotation[1], self.rotation[2])
        tm = Alg.translation_matrix(self.position[0], self.position[1], self.position[2])

        return tm @ rm @ sm

class Cube(Object3D):
    def __init__(
        self,
        position=(0, 0, 0),
        rotation=(0, 0, 0),
        scale=(1, 1, 1)
    ):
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
            [0, 1],
            [1, 2],
            [2, 3],
            [3, 0],

            [0, 4],
            [1, 5],
            [2, 6],
            [3, 7],

            [4, 5],
            [5, 6],
            [6, 7],
            [7, 4],
        ]

        super().__init__(
            nodes=nodes,
            edges=edges,
            position=position,
            rotation=rotation,
            scale=scale
        )