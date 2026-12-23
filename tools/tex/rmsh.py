# 엔진 메시 포맷(.rmsh) 기록기. 좌표는 엔진 기준(왼손, Y 위, Z 앞).
import struct, numpy as np
def write(path, parts, nodes=()):  # parts: [(이름, 재질, pos(n,3), nrm(n,3), uv(n,2), col(n,4) 0..1, idx(m,3))]
    with open(path, 'wb') as f:
        f.write(b'RMSH' + struct.pack('<III', 1, len(parts), len(nodes)))
        for nm, mat, P, N, U, C, I in parts:
            P, N, U = (np.asarray(k, '<f4') for k in (P, N, U)); C = (np.clip(np.asarray(C), 0, 1) * 255 + .5).astype('u1'); I = np.asarray(I, '<u4'); f.write(nm.encode()[:63].ljust(64, b'\0') + mat.encode()[:63].ljust(64, b'\0') + struct.pack('<II', len(P), I.size) + P.tobytes() + N.tobytes() + U.tobytes() + C.tobytes() + I.tobytes())
        for nm, M in nodes: f.write(nm.encode()[:63].ljust(64, b'\0') + np.asarray(M, '<f4').tobytes())
def orient(P, N, I):  # 수치 외적이 법선과 같은 쪽을 보도록 감기 방향 정리
    I = np.asarray(I).copy(); a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]; g = np.cross(b - a, c - a); bad = (g * (N[I[:, 0]] + N[I[:, 1]] + N[I[:, 2]])).sum(1) < 0; I[bad] = I[bad][:, [0, 2, 1]]; return I
