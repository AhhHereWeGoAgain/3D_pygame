from numpy import matmul, array, dot, eye, cos, sin, linalg, transpose,  zeros, tan

class Alg:

    @staticmethod
    def matrix(arr):
        return array(arr)
    
    @staticmethod
    def matrix_multiplication(A, B):
        return A @ B
    
    @staticmethod
    def vector(x, y, z, w = 1):
        """ 
        Создание вектора с параметрами положения в 3d пространстве
            w = 1: местоположение в пространстве
            w = 0: направление наблюдателя
        """
        return array([float(x), float(y), float(z), float(w)], dtype=float)
    
    @staticmethod
    def multiplication(A,B):
        return dot(A,B)
    
    @staticmethod
    def translation_matrix(dx ,dy ,dz):
        """
        Создание матрицы трансляции, где
            dx, dy, dz означают смещения по осям x,y,z соответственно 
        """
        tm = eye(4)
        tm[0][3] = dx
        tm[1][3] = dy
        tm[2][3] = dz
        return tm
    
    @staticmethod
    def scale_matrix(sx, sy, sz):
        """
        Создание матрицы масштабирования, где
            sx, sy, sz означают масштабирование по осям x,y,z соответственно 
        """
        sm = eye(4)
        
        sm[0][0] = sx
        sm[1][1] = sy
        sm[2][2] = sz
        
        return sm
    
    @staticmethod
    def rotating_matrix(ax = 0, ay = 0, az = 0):
        """
        Создание матрицы поворота, где
            ax, ay, az означают поворот вокруг осей x,y,z соответственно 
        """
        mx = eye(4)
        mx[1][1] = cos(ax)
        mx[1][2] = -sin(ax)
        mx[2][1] = sin(ax)
        mx[2][2] = cos(ax)

        my = eye(4)
        my[0][0] = cos(ay)
        my[0][2] = sin(ay)
        my[2][0] = -sin(ay)
        my[2][2] = cos(ay)

        mz = eye(4)
        mz[0][0] = cos(az)
        mz[0][1] = -sin(az)
        mz[1][0] = sin(az)
        mz[1][1] = cos(az)

        return mx @ my @ mz
    
    @staticmethod
    def substruct(v1, v2):
        return Alg.vector(
            v1[0]-v2[0],
            v1[1]-v2[1],
            v1[2]-v2[2],
            0
        )

    @staticmethod
    def cross_vec(v1, v2):
        return Alg.vector(
            v1[1]*v2[2] - v1[2]*v2[1],
            v1[2]*v2[0] - v1[0]*v2[2],
            v1[0]*v2[1] - v1[1]*v2[0],
            0
        )

    @staticmethod
    def normalize(v):
        xyz = v[:3]
        norm = linalg.norm(xyz)
        if norm == 0:
            return v
        res = v.copy().astype(float)
        res[:3] = xyz / norm
        return res
    
    @staticmethod
    def cam_matrix(eye, target, up):
        vz = Alg.normalize(Alg.substruct(eye, target))


        vx_raw = Alg.cross_vec(up, vz)
        if linalg.norm(vx_raw[:3]) < 1e-8:
            alt_up = Alg.vector(0, 1, 0, 0)
            vx_raw = Alg.cross_vec(alt_up, vz)
        vx = Alg.normalize(vx_raw)


        vy = Alg.normalize(Alg.cross_vec(vz, vx))

        rotation = Alg.matrix([
                [vx[0], vx[1], vx[2], 0],
                [vy[0], vy[1], vy[2], 0],
                [vz[0], vz[1], vz[2], 0],
                [0, 0, 0, 1]
            ])
        translation = Alg.translation_matrix(-eye[0],-eye[1],-eye[2])

        return Alg.matrix_multiplication(rotation, translation)
        
    @staticmethod
    def perspective_matrix(fov, aspect, z_near, z_far):
        f = 1 / tan(fov / 2)

        pm = zeros((4, 4), dtype=float)
        pm[0][0] = f / aspect
        pm[1][1] = f
        pm[2][2] = (z_far + z_near) / (z_near - z_far)
        pm[2][3] = (2 * z_far * z_near) / (z_near - z_far)
        pm[3][2] = -1

        return pm