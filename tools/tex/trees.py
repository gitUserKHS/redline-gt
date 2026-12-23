# 나무/관목 메시 (가지 카드 + 실제 줄기).
# 단계별 모델을 따로 두지 않는다. 카드와 가지를 '중요한 순서'로 늘어놓고, 엔진이 거리에 따라 앞에서부터 필요한 만큼만 그리면서
# 경계의 카드는 서서히 오므리고 남은 카드는 조금씩 키운다. 그래서 다가가도 모양이 튀지 않는다.
# 카드 uv.x = 8 + 2*번호 + u (정점 셰이더가 번호로 카드 중심을 찾는다), 줄기 색 b = 반지름*4, a = 순서.
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rmsh import write, orient
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = ROOT + '/assets/mesh'; os.makedirs(OUT, exist_ok=True)
nz = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6); UP = np.array([0, 1., 0])
class M:
    def __init__(s): s.P, s.N, s.U, s.C, s.I, s.n = [], [], [], [], [], 0
    def add(s, P, N, U, C, I): s.P.append(P); s.N.append(N); s.U.append(U); s.C.append(C); s.I.append(np.asarray(I) + s.n); s.n += len(P)
    def out(s, name, mat, fix=True): P, N, U, C, I = (np.concatenate(k) for k in (s.P, s.N, s.U, s.C, s.I)); return (name, mat, P, N, U, C, orient(P, N, I) if fix else I)
def tube(m, c, r, k, vscale=1., ao=1., wind=0.):
    c = np.asarray(c, float); r = np.asarray(r, float); n = len(c); t = nz(np.gradient(c, axis=0)); a = nz(np.cross(t, [.31, .12, .94])); b = np.cross(t, a); th = np.linspace(0, 2 * np.pi, k + 1); d = np.cos(th)[None, :, None] * a[:, None] + np.sin(th)[None, :, None] * b[:, None]; P = c[:, None] + d * r[:, None, None]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); U = np.stack(np.broadcast_arrays(np.linspace(0, 1, k + 1)[None] * max(1, round(r[0] * 6)), L[:, None] * vscale), -1); w = np.broadcast_to(np.linspace(0, wind, n)[:, None], (n, k + 1)); C = np.stack([np.full((n, k + 1), ao), w, np.full((n, k + 1), .5), np.ones((n, k + 1))], -1); i, j = np.meshgrid(np.arange(n - 1), np.arange(k), indexing='ij'); q = (i * (k + 1) + j).ravel(); I = np.concatenate([np.stack([q, q + 1, q + k + 2], 1), np.stack([q, q + k + 2, q + k + 1], 1)]); m.add(P.reshape(-1, 3), d.reshape(-1, 3), U.reshape(-1, 2), C.reshape(-1, 4), I)
class Cards:
    def __init__(s): s.v = []
    def add(s, p, d, side, L, W, seg, droop, fold, center, rad, hue, aoin, wind, ncard=.45, flip=False):  # 접힌 가지 카드
        d, side = nz(d), nz(side); nn = nz(np.cross(side, d)); nn = nn if nn[1] >= 0 else -nn; t = np.linspace(0, 1, seg + 1); c = p + d * (t * L)[:, None] - UP * (droop * L * t**2)[:, None]; f = fold * W * .5; P = np.concatenate([c - side * W * .5 - nn * f, c, c + side * W * .5 - nn * f]); us = [1, .5, 0] if flip else [0, .5, 1]; U = np.stack([np.repeat(us, seg + 1), np.tile(1 - t, 3)], 1); k = seg + 1; i = np.arange(seg); I = np.concatenate([np.stack([i + a * k, i + (a + 1) * k, i + (a + 1) * k + 1], 1) for a in (0, 1)] + [np.stack([i + a * k, i + (a + 1) * k + 1, i + a * k + 1], 1) for a in (0, 1)]); o = nz((P - center) * [1, .8, 1]); N = nz(o * (1 - ncard) + nn * ncard + UP * .18); r = np.clip(np.linalg.norm((P - center) / rad, axis=1), 0, 1.15); ao = (aoin + (1 - aoin) * r**1.7) * np.clip(.80 + .22 * (P[:, 1] - center[1]) / np.max(rad), .55, 1); C = np.stack([np.clip(ao, 0, 1), np.tile(wind * (.3 + .7 * t), 3), np.full(len(P), hue), np.ones(len(P))], 1); s.v.append((P, N, U, C, orient(P, N, I)))
    def out(s, mat, seed, pin=0):  # 무작위 순서로 섞는다. 앞의 pin 장(꼭대기 등)은 늘 남긴다
        n = len(s.v); o = np.concatenate([np.arange(pin), pin + np.random.default_rng(seed).permutation(n - pin)]); m = M()
        for i, k in enumerate(o): P, N, U, C, I = s.v[k]; m.add(P, N, U + [8 + 2 * i, 0], C, I)
        return m.out('leaf', mat, False)
class Trunk:  # 굵은 가지부터 늘어놓는다
    def __init__(s): s.v = []
    def tube(s, c, r, k, ao): m = M(); tube(m, c, r, k, .5, ao, .4); C = m.C[0]; C[:, 2] = np.clip(np.repeat(np.asarray(r, float), k + 1) * 4, 0, 1); s.v.append((float(np.max(r)), m))
    def out(s):
        s.v.sort(key=lambda q: -q[0]); o = M(); n = len(s.v)
        for i, (_, m) in enumerate(s.v): C = m.C[0].copy(); C[:, 3] = min(1, i / max(1, n)); o.add(m.P[0], m.N[0], m.U[0], C, m.I[0])
        return o.out('trunk', 'bark')
def save(name, tr, lf): write(f'{OUT}/{name}.rmsh', ([tr] if tr else []) + [lf]); print(name, '줄기', len(tr[6]) if tr else 0, '잎', len(lf[6]), flush=True)
def spruce(name, H, R, seed, bare):
    r = np.random.default_rng(seed); tr, lf = Trunk(), Cards(); k = 13; y = np.linspace(0, H, k); sw = np.stack([.12 * np.sin(y * .25 + seed), y, .10 * np.cos(y * .21)], 1); sw[:, [0, 2]] -= sw[0, [0, 2]]; rad = .021 * H * (1 - y / H)**.8 * .62 + .012; rad[0] *= 1.35; tr.tube(sw, rad, 9, .75)
    for sx in ([1., 0, 0], [0., 0, 1]): lf.add(np.array([sw[-1, 0], H - .7, sw[-1, 2]]), UP + .01, np.array(sx), 1.0, .5, 2, 0, 0, np.array([0, H - 1, 0]), np.ones(3), .5, .8, 1)
    yy = H * bare
    while yy < H - .25:
        t = (yy - H * bare) / (H * (1 - bare)); Lb = R * (1 - t)**.82 * (.75 + .25 * min(1, t * 6 + .3)) + .28; n = 8 if t < .75 else 6; a0 = r.random() * 6.28
        for q in range(n):
            a = a0 + (q + r.uniform(-.28, .28)) * 6.283 / n; pit = np.radians(-16 + 62 * t**1.4 + r.normal(0, 6)); d = np.array([np.cos(a) * np.cos(pit), np.sin(pit), np.sin(a) * np.cos(pit)]); L = Lb * r.uniform(.70, 1.14); p = np.array([np.interp(yy, y, sw[:, 0]), yy + r.uniform(-.1, .1), np.interp(yy, y, sw[:, 2])]); side = nz(np.cross(d, UP)) + UP * r.normal(0, .16); W = L * .70 + .10; ctr = np.array([0, yy - .15 * L, 0]); rd3 = np.ones(3) * Lb; lf.add(p, d, side, L, W, 2, .10 + .12 * (1 - t), .34, ctr, rd3, r.random(), .28, .5 + .5 * t, flip=r.random() < .5)
            if L > .9 and r.random() < .75: s2 = r.choice([-1, 1]); d2 = nz(d + side * s2 * .55 - UP * .22); lf.add(p + d * L * .30, d2, nz(np.cross(d2, UP)) + UP * r.normal(0, .4), L * .62, L * .50, 2, .2, .3, ctr, rd3, r.random(), .26, .5, flip=r.random() < .5)
        yy += .0185 * H * (1 - .5 * t) + .05
    save(name, tr.out(), lf.out('spruce', seed, 2))
def broad(name, H, crown, trunkH, seed, mat, card_s, natt, per, lobes=11, squash=.56, vase=0.):
    r = np.random.default_rng(seed); cy = trunkH + (H - trunkH) * .52; ry = (H - trunkH) * squash; C0 = np.array([0, cy, 0]); lob = nz(r.normal(size=(lobes, 3)) * [1, .8, 1]); la = r.uniform(.16, .34, lobes); A = []; rej = 0
    while len(A) < natt and rej < 60000:
        q0 = nz(r.normal(size=3)); q = q0 * r.uniform(.35, 1)**.55; lum = .80 + np.max(la * np.clip((lob @ q0 - .55) / .45, 0, 1)); hw = 1 + vase * q[1]; p = C0 + q * [crown * lum * hw, ry * lum, crown * lum * hw]
        if p[1] > trunkH * .80 and (not A or np.min(np.linalg.norm(np.array(A) - p, axis=1)) > crown * .125): A.append(p)
        else: rej += 1
    A = np.array(A); y = np.linspace(0, trunkH * 1.15, 7); nodes = [np.array([.10 * np.sin(q * 1.1 + seed), q, .10 * np.cos(q * .9)]) - [.10 * np.sin(seed), 0, .10] for q in y]; par = [-1] + list(range(6)); ordr = np.argsort(np.linalg.norm((A - nodes[-1]) * [1, .8, 1], axis=1)); plen = [0.] * 7
    for ai in ordr:
        p = A[ai]; NN = np.array(nodes); dist = np.linalg.norm(NN - p, axis=1) + .30 * np.array(plen) + 4. * np.maximum(0, NN[:, 1] - p[1]) + 99 * (np.arange(len(NN)) < 4); b = int(np.argmin(dist)); st = NN[b]; m = max(2, int(np.linalg.norm(p - st) / .7)); prev = b
        for s in range(1, m + 1): t = s / m; q = st + (p - st) * t + UP * (.16 * np.linalg.norm(p - st) * np.sin(np.pi * t) * .5) + r.normal(0, .035, 3) * (s < m); nodes.append(q); par.append(prev); plen.append(plen[prev] + np.linalg.norm(q - nodes[prev])); prev = len(nodes) - 1
    n = len(nodes); w = np.zeros(n); ch = [[] for _ in range(n)]
    for i in range(1, n): ch[par[i]].append(i)
    for i in range(n - 1, -1, -1): w[i] = (sum(w[c]**2.3 for c in ch[i]))**(1 / 2.3) if ch[i] else .014
    w *= .026 * H / w[0] * .75; w = np.maximum(w, .007); w[0] *= 1.45; w[1] *= 1.1; NN = np.array(nodes); tips = [i for i in range(n) if i > 7 and (not ch[i] or r.random() < .34)]; tr, lf = Trunk(), Cards(); r = np.random.default_rng(seed + 9)
    def walk(i0):
        c = [i0]; stack = []
        while ch[c[-1]]: k = sorted(ch[c[-1]], key=lambda q: -w[q]); stack += [(c[-1], q) for q in k[1:]]; c.append(k[0])
        return c, stack
    todo = [(None, 0)]
    while todo:
        a, b = todo.pop(); c, st = walk(b); todo += st; ids = ([a] if a is not None else []) + c; rr = w[ids].copy()
        if a is not None: rr[0] = min(rr[0], rr[1] * 1.15)
        if len(ids) > 1: tr.tube(NN[ids], rr, 10 if rr[0] > .1 else 6 if rr[0] > .03 else 3, .7)
    R3 = np.array([crown, ry, crown])
    for i in tips:
        for q in range(per):
            o = nz((NN[i] - C0) / R3); d = nz(o * .70 + r.normal(0, .66, 3) + UP * .10); s = card_s * r.uniform(.72, 1.22); side = nz(np.cross(d, r.normal(size=3))); lf.add(NN[i] - d * s * .30 + r.normal(0, .12, 3) * card_s, d, side, s, s, 1, .14, .25, C0, R3 * 1.02, r.random(), .16, .7, .16, r.random() < .5)
    save(name, tr.out(), lf.out(mat, seed))
def bush(name, H, W, seed, mat, n0):
    r = np.random.default_rng(seed); lf = Cards()
    for i in range(n0): a = r.random() * 6.283; e = r.uniform(.10, 1.40); d = np.array([np.cos(a) * np.cos(e) * W, np.sin(e) * H * .8, np.sin(a) * np.cos(e) * W]); L = np.linalg.norm(d) * r.uniform(.40, .72); q = d * r.uniform(.05, .55); lf.add(q, d + r.normal(0, .25, 3) * W, nz(np.cross(d, r.normal(size=3))), L, L * .95, 1, .15, .25, np.array([0, H * .25, 0]), np.array([W, H, W]), r.random(), .22, .6, .3, r.random() < .5)
    save(name, None, lf.out(mat, seed))
if __name__ == '__main__':
    from multiprocessing import Process
    J = [(spruce, 'tree0', 21., 3.5, 3, .07), (spruce, 'tree1', 16., 2.7, 8, .10), (broad, 'tree2', 12.5, 4.5, 3.3, 5, 'leafA', 1.00, 340, 6, 11, .55, .16), (broad, 'tree3', 11.5, 3.3, 3.1, 12, 'leafB', .90, 280, 6, 10, .56, -.10), (bush, 'tree4', 1.7, 1.3, 2, 'shrub', 130), (bush, 'tree5', 1.1, 1.2, 7, 'leafA', 120)]
    P = [Process(target=j[0], args=j[1:]) for j in J]; [p.start() for p in P]; [p.join() for p in P]
