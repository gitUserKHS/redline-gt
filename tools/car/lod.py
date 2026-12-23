# 이차 오차(QEM) 간략화: 재질 경계와 열린 가장자리를 지키면서 면 수를 줄이고, 법선은 원본에서 옮겨 온다
import numpy as np, heapq
from scipy.spatial import cKDTree
def decimate(P, F, M, target, bw=6.0, maxerr=1e9):
    u, inv = np.unique(np.round(P / 2e-4).astype(np.int64), axis=0, return_inverse=True); inv = inv.ravel(); n = len(u); V = np.zeros((n, 3)); cnt = np.bincount(inv, minlength=n); [np.add.at(V[:, k], inv, P[:, k]) for k in range(3)]; V /= cnt[:, None]; F = inv[F]; ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F, M = F[ok], M[ok]
    k = np.sort(F, 1); _, first = np.unique(k, axis=0, return_index=True); F, M = F[first], M[first]
    nr = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = np.linalg.norm(nr, axis=1); nn = nr / np.maximum(ar, 1e-15)[:, None]; Q = np.zeros((n, 10))
    def addq(vi, N, p, w): d = -(N * p).sum(1); a, b, c = N.T; q = np.stack([a * a, a * b, a * c, a * d, b * b, b * c, b * d, c * c, c * d, d * d], 1) * w[:, None]; np.add.at(Q, vi, q)
    for c in range(3): addq(F[:, c], nn, V[F[:, 0]], ar + 1e-9)
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); fi = np.tile(np.arange(len(F)), 3); Es = np.sort(E, 1); ue, ie = np.unique(Es, axis=0, return_inverse=True); ie = ie.ravel(); c = np.bincount(ie); mn = np.full(len(ue), 1 << 30); mx = np.full(len(ue), -1); np.minimum.at(mn, ie, M[fi]); np.maximum.at(mx, ie, M[fi]); hard = (c != 2) | (mn != mx); h = hard[ie]; e = V[E[h, 1]] - V[E[h, 0]]; bn = np.cross(e, nn[fi[h]]); l = np.linalg.norm(bn, axis=1); bn /= np.maximum(l, 1e-15)[:, None]; w = (e ** 2).sum(1) * bw
    for q in (0, 1): addq(E[h, q], bn, V[E[h, 0]], w)
    Q = Q.tolist(); V = V.tolist(); F = F.tolist(); adj = [set() for _ in range(n)]
    for i, f in enumerate(F):
        for v in f: adj[v].add(i)
    st = [0] * n; heap = []; alive = len(F); dead = bytearray(len(F))
    def ev(q, p): x, y, z = p; return q[0] * x * x + 2 * q[1] * x * y + 2 * q[2] * x * z + 2 * q[3] * x + q[4] * y * y + 2 * q[5] * y * z + 2 * q[6] * y + q[7] * z * z + 2 * q[8] * z + q[9]
    def push(a, b):
        q = [x + y for x, y in zip(Q[a], Q[b])]; pa, pb = V[a], V[b]; pm = [(x + y) * .5 for x, y in zip(pa, pb)]; best = min(((ev(q, p), i) for i, p in enumerate((pa, pb, pm)))); L = sum((x - y) ** 2 for x, y in zip(pa, pb)); heapq.heappush(heap, (max(best[0], 0) + L * 2e-7 + L * L * 1e-6, st[a], st[b], a, b, best[1]))
    for a, b in ue.tolist(): push(a, b)
    def normal(a, b, c): ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]; return uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    while alive > target and heap:
        co, sa, sb, a, b, k = heapq.heappop(heap)
        if sa != st[a] or sb != st[b] or not adj[a] or not adj[b]: continue
        if co > maxerr: break
        p = V[a] if k == 0 else V[b] if k == 1 else [(x + y) * .5 for x, y in zip(V[a], V[b])]; bad = False; sh = adj[a] & adj[b]
        for v in (a, b):
            for i in adj[v]:
                if i in sh: continue
                f = F[i]; o = normal(V[f[0]], V[f[1]], V[f[2]]); q = [p if x == v else V[x] for x in f]; m = normal(*q); d = o[0] * m[0] + o[1] * m[1] + o[2] * m[2]; lo = o[0] ** 2 + o[1] ** 2 + o[2] ** 2; lm = m[0] ** 2 + m[1] ** 2 + m[2] ** 2
                if d <= .25 * (lo * lm) ** .5 and lo > 1e-16: bad = True; break
            if bad: break
        if bad: continue
        V[a] = p; Q[a] = [x + y for x, y in zip(Q[a], Q[b])]
        for i in sh:
            if not dead[i]: dead[i] = 1; alive -= 1
            for v in F[i]: adj[v].discard(i)
        for i in adj[b]: F[i] = [a if x == b else x for x in F[i]]; adj[a].add(i)
        adj[b] = set(); st[a] += 1; st[b] += 1; nb = set()
        for i in adj[a]: nb.update(F[i])
        nb.discard(a)
        for v in nb: push(a, v)
    keep = [i for i in range(len(F)) if not dead[i]]; return np.array(V), np.array([F[i] for i in keep]).reshape(-1, 3), M[keep]
def simplify(parts, target, shade=.25, **k): # parts: {재질: (P, N, I)} -> 같은 꼴
    names = list(parts); P = np.concatenate([parts[m][0] for m in names]); N = np.concatenate([parts[m][1] for m in names]); o = np.cumsum([0] + [len(parts[m][0]) for m in names]); F = np.concatenate([parts[m][2] + o[i] for i, m in enumerate(names)]); M = np.concatenate([np.full(len(parts[m][2]), i) for i, m in enumerate(names)]); V, F, M = decimate(P, F, M, target, **k); out = {}
    for i, m in enumerate(names):
        f = F[M == i]
        if len(f) == 0: continue
        fn = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-15); sp, sn = parts[m][0], parts[m][1]; T = cKDTree(sp); cp = V[f].reshape(-1, 3); cf = np.repeat(fn, 3, 0); K = min(12, len(sp)); d, q = T.query(cp, K); q = q.reshape(len(cp), K); d = d.reshape(len(cp), K); dt = (sn[q] * cf[:, None]).sum(2); sc = np.where(dt > shade, d, d + 10 * (1 - dt)); b = sc.argmin(1); nn = sn[q[np.arange(len(cp)), b]]; bad = (nn * cf).sum(1) <= 0; nn[bad] = cf[bad]; key = np.concatenate([np.round(cp, 5), np.round(nn, 2)], 1); _, fi, iv = np.unique(key, axis=0, return_index=True, return_inverse=True); out[m] = (cp[fi], nn[fi], iv.reshape(-1, 3))
    return out
