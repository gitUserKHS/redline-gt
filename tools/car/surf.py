# 자동차 곡면 도구: 케이지 -> Catmull-Clark -> 등치선 절단 -> 엔진 메시
# 좌표는 엔진 기준 (X 오른쪽, Y 위, Z 앞), 단위 m
import numpy as np, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tex'))
import rmsh

# ---------------------------------------------------------------- 곡선
def curve(d):  # {z: 값} 를 단조 3차 보간(PCHIP)
    k = np.array(sorted(d)); v = np.array([d[a] for a in k], float); h = np.diff(k); s = np.diff(v) / h; m = np.zeros(len(k))
    for i in range(1, len(k) - 1):
        if s[i - 1] * s[i] > 0: w1 = 2 * h[i] + h[i - 1]; w2 = h[i] + 2 * h[i - 1]; m[i] = (w1 + w2) / (w1 / s[i - 1] + w2 / s[i])
    m[0] = s[0]; m[-1] = s[-1]
    def f(x):
        x = np.asarray(x, float); xc = np.clip(x, k[0], k[-1]); i = np.clip(np.searchsorted(k, xc, side='right') - 1, 0, len(k) - 2); t = (xc - k[i]) / h[i]; t2, t3 = t * t, t * t * t
        return (2 * t3 - 3 * t2 + 1) * v[i] + (t3 - 2 * t2 + t) * h[i] * m[i] + (-2 * t3 + 3 * t2) * v[i + 1] + (t3 - t2) * h[i] * m[i + 1]
    return f
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- Catmull-Clark
class Cage:
    def __init__(s): s.v = []; s.f = []; s.cr = {}
    def add(s, p): s.v.append(p); return len(s.v) - 1
    def grid(s, ids): # ids[i][j]
        for i in range(len(ids) - 1):
            for j in range(len(ids[0]) - 1): s.f.append((ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]))
    def crease(s, ids, w):
        for a, b in zip(ids[:-1], ids[1:]): s.cr[(min(a, b), max(a, b))] = w
def edges_of(F):
    e = np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2); e.sort(1); u, inv = np.unique(e, axis=0, return_inverse=True); return u, inv.reshape(-1, 4)
def consistent(V, F): # 면 방향을 이웃끼리 맞추고 전체가 바깥을 보게 한다
    F = [tuple(f) for f in F]; em = {}
    for i, f in enumerate(F):
        for k in range(4): a, b = f[k], f[(k + 1) % 4]; em.setdefault((min(a, b), max(a, b)), []).append((i, a < b))
    flip = [None] * len(F)
    for s0 in range(len(F)):
        if flip[s0] is not None: continue
        flip[s0] = False; st = [s0]
        while st:
            i = st.pop(); f = F[i]
            for k in range(4):
                a, b = f[k], f[(k + 1) % 4]
                for j, d in em[(min(a, b), max(a, b))]:
                    if j != i and flip[j] is None: flip[j] = flip[i] ^ (d == (a < b)); st.append(j)
    F = np.array([f[::-1] if g else f for f, g in zip(F, flip)]); P = V[:, :3]; c = np.array([0, .55, 0]); n = np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, 3]] - P[F[:, 1]]); return F if (n * (P[F].mean(1) - c)).sum() > 0 else F[:, ::-1]
def boundary(F, n):
    E, fe = edges_of(F); c = np.bincount(fe.ravel(), minlength=len(E)); b = np.zeros(n, bool); b[E[c == 1].ravel()] = True; return b
def limit(V, F):
    n = len(V); D = V.shape[1]; val = np.zeros(n); se = np.zeros((n, D)); sf = np.zeros((n, D))
    E, _ = edges_of(F); np.add.at(val, E[:, 0], 1); np.add.at(val, E[:, 1], 1); np.add.at(se, E[:, 0], V[E[:, 1]]); np.add.at(se, E[:, 1], V[E[:, 0]])
    for k in range(4): np.add.at(sf, F[:, k], V[F[:, (k + 2) % 4]])
    v = val[:, None]; return (v * v * V + 4 * se + sf) / (v * (v + 5))
def subdivide(V, F, cr):
    n = len(V); D = V.shape[1]; E, fe = edges_of(F); ne = len(E); fc = V[F].mean(1); ef = np.zeros((ne, D)); ec = np.zeros(ne); np.add.at(ef, fe.ravel(), np.repeat(fc, 4, 0)); np.add.at(ec, fe.ravel(), 1)
    mid = (V[E[:, 0]] + V[E[:, 1]]) / 2; smooth = (V[E[:, 0]] + V[E[:, 1]] + ef) / (2 + ec)[:, None]; sh = np.zeros(ne)
    if cr:
        key = {(int(a), int(b)): i for i, (a, b) in enumerate(E)}
        for k, w in cr.items():
            if k in key: sh[key[k]] = w
    bnd = ec < 2; sh2 = np.where(bnd, 99, sh); t = np.clip(sh2, 0, 1)[:, None]; ep = smooth * (1 - t) + mid * t
    val = np.zeros(n); R = np.zeros((n, D)); Q = np.zeros((n, D)); fv = np.zeros(n); np.add.at(val, E[:, 0], 1); np.add.at(val, E[:, 1], 1); np.add.at(R, E[:, 0], mid); np.add.at(R, E[:, 1], mid)
    for k in range(4): np.add.at(Q, F[:, k], fc); np.add.at(fv, F[:, k], 1)
    v = val[:, None]; vp = (Q / fv[:, None] + 2 * R / v + (v - 3) * V) / v
    sm = sh2 > 0; cn = np.zeros(n); cs = np.zeros((n, D)); cw = np.zeros(n)
    for a in (0, 1): np.add.at(cn, E[sm, a], 1); np.add.at(cs, E[sm, a], V[E[sm, 1 - a]]); np.add.at(cw, E[sm, a], np.minimum(sh2[sm], 1))
    two = cn == 2; w = np.clip(cw / np.maximum(cn, 1), 0, 1)[:, None]; crv = (6 * V + cs) / 8; vp = np.where(two[:, None], vp * (1 - w) + crv * w, vp); vp = np.where((cn > 2)[:, None], vp * (1 - w) + V * w, vp)
    NV = np.concatenate([vp, ep, fc]); fi = n + ne + np.arange(len(F)); NF = np.concatenate([np.stack([F[:, k], n + fe[:, k], fi, n + fe[:, (k + 3) % 4]], 1) for k in range(4)])
    nc = {}
    for i in np.nonzero(sh > 1)[0]: a, b = E[i]; m = n + i; nc[(min(a, m), max(a, m))] = sh[i] - 1; nc[(min(b, m), max(b, m))] = sh[i] - 1
    return NV, NF, nc
def surface(cage, levels, fit=6, mirror=True):
    """반쪽 케이지(x>=0)를 대칭 복제해 세분. 케이지 점은 '곡면이 지나갈 점'으로 해석한다."""
    V = np.array(cage.v, float); F = np.array(cage.f, int); cr = dict(cage.cr); n = len(V)
    if mirror:
        on = np.abs(V[:, 0]) < 1e-6; mp = np.arange(n) + n; mp[on] = np.arange(n)[on]; V2 = V.copy(); V2[:, 0] *= -1; F2 = mp[F][:, ::-1]; V = np.concatenate([V, V2]); F = np.concatenate([F, F2]); cr.update({(min(mp[a], mp[b]), max(mp[a], mp[b])): w for (a, b), w in cr.items()})
        used = np.unique(F); re = -np.ones(len(V), int); re[used] = np.arange(len(used)); V = V[used]; F = re[F]; cr = {(min(re[a], re[b]), max(re[a], re[b])): w for (a, b), w in cr.items() if re[a] >= 0 and re[b] >= 0}
    F = consistent(V, F); T = V.copy()
    bd = boundary(F, len(V))
    for _ in range(fit): V = V + np.where(bd[:, None], 0, (T - limit(V, F)) * .8)
    for _ in range(levels): V, F, cr = subdivide(V, F, cr)
    bd = boundary(F, len(V)); V = np.where(bd[:, None], V, limit(V, F)); UV = V[:, 3:5] if V.shape[1] > 3 else None; V = V[:, :3]; N = vnormals(V, F); keep = (V[F][:, :, 0].mean(1) > 0) if mirror else np.ones(len(F), bool); F = F[keep]; tri = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); return Mesh(V, N, tri, UV).compact()
def vnormals(V, F):
    if F.shape[1] == 4: fn = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    else: fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for k in range(F.shape[1]): np.add.at(N, F[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)

# ---------------------------------------------------------------- 삼각형 메시와 절단
class Mesh:
    def __init__(s, P, N, I, uv=None): s.P = np.asarray(P, float); s.N = np.asarray(N, float); s.I = np.asarray(I, int).reshape(-1, 3); s.uv = np.zeros((len(s.P), 2)) if uv is None else np.asarray(uv, float)
    def compact(s): u = np.unique(s.I); r = -np.ones(len(s.P), int); r[u] = np.arange(len(u)); return Mesh(s.P[u], s.N[u], r[s.I], s.uv[u])
    def outward(s, c=None): # 법선이 중심 바깥을 보도록 통일
        c = np.array([0, .5, 0]) if c is None else np.asarray(c)
        if ((s.P - c) * s.N).sum() < 0: s.N = -s.N
        return s
    def renormal(s, weld=True): # 변위 후 법선 재계산
        ref = s.N; k, inv = np.unique(np.round(s.P, 6), axis=0, return_inverse=True); inv = inv.ravel(); T = inv[s.I]; fn = np.cross(s.P[s.I[:, 1]] - s.P[s.I[:, 0]], s.P[s.I[:, 2]] - s.P[s.I[:, 0]]); sg = np.sign((fn * ref[s.I].sum(1)).sum(1)); fn = fn * sg[:, None]; N = np.zeros((len(k), 3))
        for a in range(3): np.add.at(N, T[:, a], fn)
        N[np.abs(k[:, 0]) < 1e-6, 0] = 0; s.N = (N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20))[inv]; return s
    def displace(s, d): s.P = s.P + s.N * np.asarray(d)[:, None]; return s.renormal()
    def cut(s, f): # f<0 안쪽, f>0 바깥쪽 메시와 절단선(선분 목록)을 돌려준다
        f = np.where(np.abs(f) < 1e-7, 1e-7, f); I = s.I; g = f[I]; neg = (g < 0).sum(1); inn = I[neg == 3]; out = I[neg == 0]; mix = np.nonzero((neg > 0) & (neg < 3))[0]
        if len(mix) == 0: return Mesh(s.P, s.N, inn, s.uv).compact() if len(inn) else empty(), Mesh(s.P, s.N, out, s.uv).compact() if len(out) else empty(), empty_seg()
        T = I[mix]; q = f[T]; one = np.where((q < 0).sum(1)[:, None] == 1, q < 0, q > 0); a = one.argmax(1); r = np.arange(len(T)); A, B, C = T[r, a], T[r, (a + 1) % 3], T[r, (a + 2) % 3]; aneg = f[A] < 0; E = np.concatenate([np.stack([A, B], 1), np.stack([A, C], 1)]); E.sort(1); u, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.ravel(); t = (f[u[:, 0]] / (f[u[:, 0]] - f[u[:, 1]]))[:, None]; L = lambda X: X[u[:, 0]] * (1 - t) + X[u[:, 1]] * t
        n0 = len(s.P); P = np.concatenate([s.P, L(s.P)]); N = np.concatenate([s.N, L(s.N)]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20); UV = np.concatenate([s.uv, L(s.uv)]); ab = n0 + inv[:len(T)]; ac = n0 + inv[len(T):]; t1 = np.stack([A, ab, ac], 1); t2 = np.concatenate([np.stack([ab, B, C], 1), np.stack([ab, C, ac], 1)]); an2 = np.concatenate([aneg, aneg])
        inn = np.concatenate([inn, t1[aneg], t2[~an2]]); out = np.concatenate([out, t1[~aneg], t2[an2]]); neg = f[T] < 0; cn = (s.P[T] * neg[..., None]).sum(1) / neg.sum(1)[:, None]; cp = (s.P[T] * ~neg[..., None]).sum(1) / (~neg).sum(1)[:, None]; i0, i1 = np.where(aneg, ab, ac), np.where(aneg, ac, ab); seg = Seg(P[i0], P[i1], N[i0], N[i1], cn - cp); M = lambda q: Mesh(P, N, q, UV).compact() if len(q) else empty(); return M(inn), M(out), seg
    def sub(s, mask): return Mesh(s.P, s.N, s.I[mask], s.uv).compact() if mask.any() else empty()
    def refine(s, fn, size, it=5): # 등치선 근처 삼각형만 이음매 없이 잘게 나눈다
        M = s
        for _ in range(it):
            if len(M.I) == 0: return M
            f = np.abs(fn(M)); E = np.concatenate([M.I[:, [0, 1]], M.I[:, [1, 2]], M.I[:, [2, 0]]]); E.sort(1); u, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.ravel().reshape(3, -1).T; L = np.linalg.norm(M.P[u[:, 0]] - M.P[u[:, 1]], axis=1); mk = (L > size) & (np.minimum(f[u[:, 0]], f[u[:, 1]]) < L * 1.1)
            if not mk.any(): break
            n0 = len(M.P); id_ = np.where(mk, n0 + np.cumsum(mk) - 1, -1); a, b = u[mk, 0], u[mk, 1]; P = np.concatenate([M.P, (M.P[a] + M.P[b]) / 2]); N = np.concatenate([M.N, M.N[a] + M.N[b]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20); UV = np.concatenate([M.uv, (M.uv[a] + M.uv[b]) / 2]); e = id_[inv]; c = (e >= 0).sum(1); T = M.I; out = [T[c == 0]]
            k = c == 3; t, q = T[k], e[k]; out += [np.stack([t[:, 0], q[:, 0], q[:, 2]], 1), np.stack([q[:, 0], t[:, 1], q[:, 1]], 1), np.stack([q[:, 2], q[:, 1], t[:, 2]], 1), q]
            k = c == 1; t, q = T[k], e[k]; r = (q >= 0).argmax(1); i = np.arange(len(t)); m = q[i, r]; A, B, C_ = t[i, r], t[i, (r + 1) % 3], t[i, (r + 2) % 3]; out += [np.stack([A, m, C_], 1), np.stack([m, B, C_], 1)]
            k = c == 2; t, q = T[k], e[k]; r = (q < 0).argmax(1); i = np.arange(len(t)); A, B, C_ = t[i, r], t[i, (r + 1) % 3], t[i, (r + 2) % 3]; m1, m2 = q[i, (r + 1) % 3], q[i, (r + 2) % 3]; out += [np.stack([A, B, m1], 1), np.stack([A, m1, m2], 1), np.stack([m2, m1, C_], 1)]
            M = Mesh(P, N, np.concatenate(out), UV)
        return M
    def offset(s, d): return Mesh(s.P - s.N * d, s.N, s.I, s.uv)
    def moved(s, v): return Mesh(s.P + np.asarray(v), s.N, s.I, s.uv)
    def flip(s): return Mesh(s.P, -s.N, s.I, s.uv)
    def xf(s, R, t=(0, 0, 0)): R = np.asarray(R, float); n = s.N @ np.linalg.inv(R).T; return Mesh(s.P @ R + np.asarray(t), n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20), s.I, s.uv)
    def mirrored(s): return Mesh(s.P * [-1, 1, 1], s.N * [-1, 1, 1], s.I[:, ::-1], s.uv * [-1, 1])
class Seg:
    def __init__(s, a, b, na, nb, t): s.a, s.b, s.na, s.nb, s.t = a, b, na, nb, t
def groove_uv(M, gs, size=0, lim=.05): # 패널 틈까지의 거리를 uv.x 에 적는다 (선은 셰이더가 화면 해상도에 맞춰 그린다). 좌우 대칭
    def A(m): s = np.where(m.P[:, 0] < 0, -1., 1.)[:, None] * [1, 0, 0] + [0, 1, 1]; return Mesh(m.P * s, m.N * s, m.I, m.uv)
    def ev(g): return lambda m: (lambda f, ok: np.where(ok, f, np.abs(f) + .01))(*g(A(m)))
    for g in gs:
        if size: M = M.refine(ev(g), size, 4)
        a, b, _ = M.cut(ev(g)(M)); M = join([a, b])
    D = np.full(len(M.P), lim)
    for g in gs: f, ok = g(A(M)); D = np.where(ok, np.minimum(D, np.abs(f)), D)
    M.uv = np.stack([D, np.zeros(len(D))], 1); M.gv = True; return M
def empty(): return Mesh(np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3), int))
def empty_seg(): z = np.zeros((0, 3)); return Seg(z, z, z, z, z)
def join(ms):
    ms = [m for m in ms if len(m.I)]
    if not ms: return empty()
    o = np.cumsum([0] + [len(m.P) for m in ms[:-1]]); return Mesh(np.concatenate([m.P for m in ms]), np.concatenate([m.N for m in ms]), np.concatenate([m.I + k for m, k in zip(ms, o)]), np.concatenate([m.uv for m in ms]))
def wall(seg, d, depth, face=-1): # 절단선을 방향 d 로 밀어 벽을 만든다. d=None 이면 표면 안쪽 법선 방향. face=-1: f<0 쪽(구멍 안)을 본다
    if len(seg.a) == 0: return empty()
    da = -seg.na * depth if d is None else np.broadcast_to(np.asarray(d, float) * depth, seg.a.shape); db = -seg.nb * depth if d is None else da; a, b, c, e = seg.a, seg.b, seg.b + db, seg.a + da; n = np.cross(b - a, e - a); l = np.linalg.norm(n, axis=1, keepdims=True); ok = l[:, 0] > 1e-12; n = n / np.maximum(l, 1e-20)
    g = (n * seg.t).sum(1); s = np.where(g * -face >= 0, 1, -1); n = n * s[:, None]
    k = len(a); P = np.concatenate([a, b, c, e]); N = np.concatenate([n] * 4); i = np.arange(k)[ok]; m = Mesh(P, N, np.concatenate([np.stack([i, i + k, i + 2 * k], 1), np.stack([i, i + 2 * k, i + 3 * k], 1)])); return smooth_wall(m, k)
def smooth_wall(m, k): # 이웃한 벽 조각의 법선을 평균
    key = np.round(m.P, 5); u, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); N = np.zeros((len(u), 3)); np.add.at(N, inv, m.N); A = N[inv]; l = np.linalg.norm(A, axis=1, keepdims=True); A = A / np.maximum(l, 1e-20); good = (A * m.N).sum(1) > .75; m.N[good] = A[good]; return m

# ---------------------------------------------------------------- 2D 부호 거리
def sd_poly(px, py, pts, r=0.0): # pts: 다각형, r: 모서리 둥글림
    pts = np.asarray(pts, float)
    if r > 0: pts = inset(pts, r)
    d = np.full(px.shape, 1e18); ins = np.zeros(px.shape, bool); n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]; e = b - a; wx, wy = px - a[0], py - a[1]; t = np.clip((wx * e[0] + wy * e[1]) / max(e @ e, 1e-18), 0, 1); d = np.minimum(d, (wx - e[0] * t) ** 2 + (wy - e[1] * t) ** 2); c = (a[1] <= py) != (b[1] <= py); xi = a[0] + (py - a[1]) / np.where(np.abs(b[1] - a[1]) < 1e-12, 1e-12, b[1] - a[1]) * (b[0] - a[0]); ins ^= c & (px < xi)
    return np.sqrt(d) * np.where(ins, -1, 1) - r
def inset(p, r):
    n = len(p); a = 0.5 * sum(p[i][0] * p[(i + 1) % n][1] - p[(i + 1) % n][0] * p[i][1] for i in range(n)); s = 1 if a > 0 else -1; o = []
    for i in range(n):
        e0 = p[i] - p[i - 1]; e1 = p[(i + 1) % n] - p[i]; n0 = np.array([-e0[1], e0[0]]) / np.linalg.norm(e0) * s; n1 = np.array([-e1[1], e1[0]]) / np.linalg.norm(e1) * s; m = n0 + n1; m = m / max(m @ m, 1e-9) * 2; o.append(p[i] + m * r)
    return np.array(o)
def sd_line(px, py, pts): # 열린 꺾은선까지의 거리
    pts = np.asarray(pts, float); d = np.full(px.shape, 1e18)
    for a, b in zip(pts[:-1], pts[1:]): e = b - a; wx, wy = px - a[0], py - a[1]; t = np.clip((wx * e[0] + wy * e[1]) / max(e @ e, 1e-18), 0, 1); d = np.minimum(d, (wx - e[0] * t) ** 2 + (wy - e[1] * t) ** 2)
    return np.sqrt(d)
def sd_sline(px, py, pts): # 부호 있는 꺾은선 거리 (선의 어느 쪽인지)
    pts = np.asarray(pts, float); d = np.full(px.shape, 1e18); sg = np.ones(px.shape)
    for a, b in zip(pts[:-1], pts[1:]): e = b - a; wx, wy = px - a[0], py - a[1]; t = np.clip((wx * e[0] + wy * e[1]) / max(e @ e, 1e-18), 0, 1); q = (wx - e[0] * t) ** 2 + (wy - e[1] * t) ** 2; m = q < d; d = np.where(m, q, d); sg = np.where(m, np.sign(e[0] * wy - e[1] * wx), sg)
    return np.sqrt(d) * np.where(sg == 0, 1, sg)
def spline(pts, closed=False, n=8): # Catmull-Rom 으로 매끈한 꺾은선
    p = np.asarray(pts, float); m = len(p); o = []
    for i in range(m if closed else m - 1):
        g = (lambda k: p[k % m]) if closed else (lambda k: p[min(max(k, 0), m - 1)]); a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for t in np.linspace(0, 1, n, endpoint=False): o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3))
    if not closed: o.append(p[-1])
    return np.array(o)

# ---------------------------------------------------------------- 기본 부품
def lathe(prof, seg=48, axis='x', arc=(0, 2 * np.pi)): # prof: [(축방향, 반지름)], 부드러운 회전체. 꺾인 곳은 점을 두 번 넣는다
    p = np.asarray(prof, float); m = len(p); t = np.linspace(arc[0], arc[1], seg + 1); P = []; N = []; UV = []; dl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    for i in range(m):
        a = p[max(i - 1, 0)] if i and np.linalg.norm(p[i] - p[i - 1]) > 1e-9 else p[i]; b = p[min(i + 1, m - 1)] if i < m - 1 and np.linalg.norm(p[i + 1] - p[i]) > 1e-9 else p[i]; d = b - a; d = d / max(np.linalg.norm(d), 1e-12); n = np.array([-d[1], d[0]]); P.append(np.stack([np.full(seg + 1, p[i][0]), p[i][1] * np.cos(t), p[i][1] * np.sin(t)], 1)); N.append(np.stack([np.full(seg + 1, n[0]), n[1] * np.cos(t), n[1] * np.sin(t)], 1)); UV.append(np.stack([t / (2 * np.pi), np.full(seg + 1, dl[i])], 1))
    P, N, UV = np.concatenate(P), np.concatenate(N), np.concatenate(UV); I = []
    for i in range(m - 1):
        if dl[i + 1] - dl[i] < 1e-9: continue
        k = np.arange(seg) + i * (seg + 1); I.append(np.stack([k, k + 1, k + seg + 2], 1)); I.append(np.stack([k, k + seg + 2, k + seg + 1], 1))
    M = Mesh(P, N, np.concatenate(I), UV)
    if axis == 'z': M = Mesh(P[:, [1, 2, 0]], N[:, [1, 2, 0]], M.I, UV)
    if axis == 'y': M = Mesh(P[:, [2, 0, 1]], N[:, [2, 0, 1]], M.I, UV)
    return M
def rbox(c, h, r=.01, n=3): # 둥근 상자
    c, h = np.asarray(c, float), np.asarray(h, float); r = min(r, h.min() * .99); P = []; I = []; N = []; o = 0; q = np.linspace(-1, 1, 2 * n)
    for ax in range(3):
        for s in (-1, 1):
            u, v = (ax + 1) % 3, (ax + 2) % 3; tu = np.concatenate([np.linspace(-1, 0, n) - 0, np.linspace(0, 1, n)]); A, B = np.meshgrid(np.arange(2 * n), np.arange(2 * n), indexing='ij'); d = np.zeros(A.shape + (3,)); d[..., ax] = s; d[..., u] = np.tan(tu[A] * np.pi / 4); d[..., v] = np.tan(tu[B] * np.pi / 4); d /= np.linalg.norm(d, axis=-1, keepdims=True); b = np.zeros_like(d); b[..., ax] = s * (h[ax] - r); b[..., u] = np.where(A < n, -1, 1) * (h[u] - r); b[..., v] = np.where(B < n, -1, 1) * (h[v] - r); P.append((c + b + d * r).reshape(-1, 3)); N.append(d.reshape(-1, 3)); i = (A[:-1, :-1] * 2 * n + B[:-1, :-1]).ravel() + o; I.append(np.stack([i, i + 2 * n, i + 2 * n + 1], 1)); I.append(np.stack([i, i + 2 * n + 1, i + 1], 1)); o += 4 * n * n
    return Mesh(np.concatenate(P), np.concatenate(N), np.concatenate(I))
def tube(path, r, seg=10, caps=True, scale=None): # 경로를 따라가는 관
    p = np.asarray(path, float); n = len(p); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); up = np.array([0, 1, 0.]) if abs(T[0][1]) < .9 else np.array([1., 0, 0]); u = np.cross(up, T[0]); u /= np.linalg.norm(u); P = []; N = []; t = np.linspace(0, 2 * np.pi, seg + 1); rr = np.broadcast_to(r, (n,)) ; sc = scale or (1, 1)
    for i in range(n): u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u); w = np.cross(T[i], u); P.append(p[i] + (np.outer(np.cos(t) * sc[0], u) + np.outer(np.sin(t) * sc[1], w)) * rr[i]); q = np.outer(np.cos(t) / sc[0], u) + np.outer(np.sin(t) / sc[1], w); N.append(q / np.linalg.norm(q, axis=1, keepdims=True))
    I = []
    for i in range(n - 1): k = np.arange(seg) + i * (seg + 1); I += [np.stack([k, k + 1, k + seg + 2], 1), np.stack([k, k + seg + 2, k + seg + 1], 1)]
    P, N, I = np.concatenate(P), np.concatenate(N), np.concatenate(I); M = Mesh(P, N, I)
    if caps:
        ms = [M]
        for e, s in ((0, -1), (n - 1, 1)): q = np.concatenate([p[e][None], P[e * (seg + 1):(e + 1) * (seg + 1)]]); k = np.arange(1, seg + 1); ms.append(Mesh(q, np.tile(T[e] * s, (len(q), 1)), np.stack([np.zeros(seg, int), k, k + 1], 1)))
        M = join(ms)
    return M
def plate(poly, y0, y1, r=.006): # 평면 다각형(x,z)을 두께 있는 판으로 (가장자리 모따기)
    p = np.asarray(poly, float); from scipy.spatial import Delaunay
    q = inset(p, r); n = len(p); ms = []
    def cap(pp, y, s): t = ear(pp); return Mesh(np.stack([pp[:, 0], np.full(n, y), pp[:, 1]], 1), np.tile([0, s, 0], (n, 1)), t)
    ms += [cap(q, y1, 1), cap(q, y0, -1)]; rings = [(q, y0), (p, y0 + r), (p, y1 - r), (q, y1)]
    for (a, ya), (b, yb) in zip(rings[:-1], rings[1:]):
        for i in range(n):
            j = (i + 1) % n; A = np.array([[a[i][0], ya, a[i][1]], [a[j][0], ya, a[j][1]], [b[j][0], yb, b[j][1]], [b[i][0], yb, b[i][1]]]); nn = np.cross(A[1] - A[0], A[3] - A[0]); nn /= max(np.linalg.norm(nn), 1e-12); mid = p.mean(0)
            e = p[j] - p[i]; o = np.array([e[1], 0, -e[0]]); ar = sum(p[k][0] * p[(k + 1) % n][1] - p[(k + 1) % n][0] * p[k][1] for k in range(n)); o = o * (1 if ar > 0 else -1); nn = nn if nn @ (o + np.array([0, (yb + ya) - (y0 + y1), 0]) * 1e-3) > 0 else -nn; ms.append(Mesh(A, np.tile(nn, (4, 1)), [[0, 1, 2], [0, 2, 3]]))
    return join(ms)
def ear(p): # 단순 다각형 삼각화
    n = len(p); idx = list(range(n)); ar = sum(p[k][0] * p[(k + 1) % n][1] - p[(k + 1) % n][0] * p[k][1] for k in range(n)); idx = idx if ar > 0 else idx[::-1]; out = []; cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); g = 0
    while len(idx) > 3 and g < 10000:
        g += 1; ok = False
        for i in range(len(idx)):
            a, b, c = idx[i - 1], idx[i], idx[(i + 1) % len(idx)]
            if cr(p[a], p[b], p[c]) <= 1e-14: continue
            if any(cr(p[a], p[b], p[k]) >= -1e-14 and cr(p[b], p[c], p[k]) >= -1e-14 and cr(p[c], p[a], p[k]) >= -1e-14 for k in idx if k not in (a, b, c)): continue
            out.append((a, b, c)); idx.pop(i); ok = True; break
        if not ok: idx.pop(0)
    out.append(tuple(idx)); return np.array(out)
def planar_uv(m, sc=1.0): # 주축 투영 UV
    a = np.abs(m.N); k = a.argmax(1); uv = np.where((k == 1)[:, None], m.P[:, [0, 2]], np.where((k == 0)[:, None], m.P[:, [2, 1]], m.P[:, [0, 1]])); m.uv = uv * sc; return m

class Model:
    def __init__(s): s.parts = {}
    def add(s, mat, m, both=True, uv=None):
        if len(m.I) == 0: return
        if uv: m = planar_uv(Mesh(m.P, m.N, m.I), uv)
        if mat == 'paint' and not getattr(m, 'gv', False): m = Mesh(m.P, m.N, m.I, np.tile([.05, 0.], (len(m.P), 1)))
        s.parts.setdefault(mat, []).append(m)
        if both: s.parts[mat].append(m.mirrored())
    def write(s, path, prefix='body'):
        out = []; tot = 0
        for mat, ms in s.parts.items():
            m = join(ms); N = m.N / np.maximum(np.linalg.norm(m.N, axis=1, keepdims=True), 1e-20); I = rmsh.orient(m.P, N, m.I); out.append((prefix + '_' + mat, mat, m.P, N, m.uv, np.ones((len(m.P), 4)), I)); tot += len(I)
        rmsh.write(path, out); print(os.path.basename(path), 'tris', tot, {k: sum(len(m.I) for m in v) for k, v in s.parts.items()})
