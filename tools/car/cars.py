# 차량 3종: 특징선 곡선으로 차체를 정의하고 부품을 붙여 .rmsh 로 내보낸다
import sys, os, time, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from surf import *
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'mesh'); C = curve

def body_cage(d):
    zs = d['zs']; X = [C({0: 0, 1: 0}) if r == 0 else C(d['x'][r]) for r in range(8)]; Y = [C(d['y'][r]) for r in range(8)]; bF, bR = C(d['bowF']), C(d['bowR']); zf0, zf1 = d['fadeF']; zr0, zr1 = d['fadeR']; cg = Cage()
    def pt(r, j):
        z = zs[j]; x = float(X[r](z)) if r else 0.0; y = float(Y[r](z)); zz = z - bF(x) * sstep(zf0, zf1, z) + bR(x) * sstep(-zr0, -zr1, -z); return [x, y, float(zz), r, j]
    n = len(zs); S = [[cg.add(pt(r, j)) for j in range(n)] for r in range(8)]; cg.grid(S)
    yb = d['ybot']; bx = [0, .28, .55, .8]
    def end(j, prof, bow, sgn): # 앞/뒤 면
        col = [[S[c][j]] for c in range(5)]
        for k in range(1, 4):
            for c in range(4): t = c / 4; x0 = float(X[c](zs[j])) if c else 0.; xk = x0 * d.get('facex', [1, 1.0, 1.0, .98])[k]; ye = cg.v[S[4 + k][j]][1]; y0 = prof['y'][k]; y = y0 + (ye - y0) * t ** 2.2; z = prof['z'][k] - sgn * float(bow(xk)); col[c].append(cg.add([xk, y, z, 8 + k if sgn > 0 else 14 + k, c]))
        for k in range(1, 4): col[4].append(S[4 + k][j])
        cg.grid(col); return [col[c][3] for c in range(5)]
    f = end(0, d['front'], bF, 1); r = end(n - 1, d['rear'], bR, -1); B = []
    for c in range(4): B.append([f[c]] + [cg.add([bx[c] * float(X[7](zs[j])), yb, cg.v[S[7][j]][2], 20, j]) for j in range(1, n - 1)] + [r[c]])
    B.append(S[7]); cg.grid(B)
    for r_, w in d.get('crease', {}).items(): cg.crease(S[r_], w)
    for w, e in ((d.get('creaseF', 0), 0), (d.get('creaseR', 0), n - 1)):
        if w: cg.crease([S[c][e] for c in range(5)], w)
    return cg
def cabin_cage(d):
    st = d['st']; cg = Cage(); xr, xb, yb = C(d['xr']), C(d['xb']), C(d['yb']); dr = C(d['drop']); bow = C(d['bow']); n = len(st); rows = []
    def pt(r, j):
        z, y = st[j]; xR, xB = float(xr(z)), float(xb(z)); yR, yB = y - float(dr(z)), min(float(yb(z)), y - float(dr(z)) - .008); b = float(bow(z)); q = [(0, y), (xR * .56, y - float(dr(z)) * .24), (xR, yR), (xR + (xB - xR) * .55 + d['bulge'], yR + (yB - yR) * .5), (xB, yB), (xB - .012, yB - .16)][r]; w = (q[0] / max(xB, .1)) ** 2; return [q[0], q[1], z - b * w, r, j]
    for r in range(6): rows.append([cg.add(pt(r, j)) for j in range(n)])
    cg.grid(rows); cg.crease(rows[2], d.get('cr', .6)); return cg

def make(name, d, lvl, lo=False):
    t0 = time.time(); m = Model(); B = surface(body_cage(d), lvl); P = B.P; sc = 1
    if d.get('sculpt'): B.displace(d['sculpt'](B)); P = B.P
    ax = np.abs
    CAB = surface(cabin_cage(d['cab']), lvl)
    # 캐빈 발자국 안쪽의 차체 윗면은 잘라낸다
    cb = d['cab']; xb, yb = C(cb['xb']), C(cb['yb']); zc = B.P[:, 2]; ins = np.maximum.reduce([B.P[:, 0] - (xb(zc) - .035), zc - (cb['z0'] - .5 * (B.P[:, 0] / .75) ** 2 * cb['bow'][max(cb['bow'])]), cb['z1'] - zc, .6 - B.P[:, 1]]); _, B, _ = B.cut(ins)
    # 바퀴 아치
    for zc_, yc_, R, lip in ((d['zf'], d['wr'], d['archF'], 1), (d['zr'], d['wr'], d['archR'], 1)):
        r = np.hypot(B.P[:, 2] - zc_, B.P[:, 1] - yc_); fl = np.where(B.P[:, 0] > .5, d.get('flare', .010) * np.exp(-((r - R) / .035).clip(0) ** 2) * (B.N[:, 0] > .2), 0)
        B.P[:, 0] += fl; B.renormal(); r = np.hypot(B.P[:, 2] - zc_, B.P[:, 1] - yc_); f = np.maximum(r - R, .56 - B.P[:, 0]); _, B, seg = B.cut(f); m.add('paint', wall(seg, [-1, 0, 0], .030)); s2 = Seg(seg.a - [.03, 0, 0], seg.b - [.03, 0, 0], seg.na, seg.nb, seg.t); m.add('underbody', wall(s2, [-1, 0, 0], .10))
        th = (-.35, np.pi + .35); L = lathe([(.52, .10), (.52, R + .015), (.52, R + .015), (.90, R + .015)], 40, 'x', th); L.P = L.P[:, [0, 1, 2]]; q = L.P.copy(); L.P = np.stack([q[:, 0], yc_ + q[:, 2], zc_ + q[:, 1]], 1); n = L.N; L.N = -np.stack([n[:, 0], n[:, 2], n[:, 1]], 1); m.add('underbody', L)
    # 구멍(램프, 흡기구)과 패널 틈
    for h in d['holes']:
        a, b, c = h['proj'](B); f = sd_poly(a, b, h['poly'], h.get('r', .012)); f = np.where(c, f, np.abs(f) + .01); I, B, seg = B.cut(f)
        if h.get('rim'): # 가장자리 고무/테두리 띠
            fr = -sd_poly(*h['proj'](I)[:2], h['poly'], h.get('r', .012)) - h['rim']; edge, I, seg2 = I.cut(fr); m.add(h.get('rimmat', 'trim'), edge.offset(.002))
        h['build'](m, I, seg, h, lo)
    m.grooves = d['grooves']
    for mat, fn in d.get('regions', []): I, B, _ = B.cut(fn(B)); m.add(mat, I, uv=1 if mat == 'carbon' else None)
    m.add('paint', B if d.get('late') else groove_uv(B, d['grooves']))
    # 캐빈: 유리와 필러
    K = CAB; r, j = K.uv[:, 0], K.uv[:, 1]; FR = .016
    def win(K, f, glass='glass', frit=FR):
        I, K, seg = K.cut(f); fi = f_in(I); return I, K, seg
    for w in d['wins']:
        f = w['f'](K); I, K, seg = K.cut(f); e, G, s2 = I.cut(-(w['f'](I) + w.get('frit', FR))); m.add('trim' if w.get('solid') is None else 'trim', e.offset(.0015)); m.add('paint_dark', wall(seg, None, .006)); m.add(w.get('mat', 'glass'), G.offset(.003))
    _, K, _ = K.cut(K.P[:, 1] - 9) if False else (0, K, 0); roof = d.get('roofmat', 'paint')
    if roof != 'paint': I, K, _ = K.cut(d['rooff'](K)); m.add(roof, I, uv=1)
    m.add(d.get('pillarmat', 'paint'), K)
    d['extra'](m, d, lo, CAB); 
    if not lo: interior(m, d)
    m.write(f'{OUT}/car_{name}{"_lo" if lo else ""}.rmsh'); print('  %.1fs' % (time.time() - t0))

# ---------------------------------------------------------------- 투영
def front(nz=.12, zmin=1.2): return lambda M: (M.P[:, 0], M.P[:, 1], (M.N[:, 2] > nz) & (M.P[:, 2] > zmin))
def rear(nz=.12, zmax=-1.2): return lambda M: (M.P[:, 0], M.P[:, 1], (M.N[:, 2] < -nz) & (M.P[:, 2] < zmax))
def side(nx=.35): return lambda M: (M.P[:, 2], M.P[:, 1], (M.N[:, 0] > nx) & (M.P[:, 0] > .5))
def top(ny=.4): return lambda M: (M.P[:, 0], M.P[:, 2], (M.N[:, 1] > ny) & (M.P[:, 1] > .5))
# ---------------------------------------------------------------- 구멍 채우기
def b_grille(depth=.05, back=.16, pat='hex', cell=.020, d=(0, 0, -1), frame='trim'):
    def f(m, I, seg, h, lo):
        D = np.array(d, float); m.add(frame, wall(seg, D, back)); m.add('underbody', I.moved(D * back))
        q = I.moved(D * depth)
        if not lo and pat != 'none': q = q.refine(lambda M: np.full(len(M.P), 0.), cell * .28, 3)
        a, b, _ = h['proj'](q)
        if pat == 'hex': u, v = a / cell, b / cell; k = np.sqrt(3); s = np.minimum(hexd(u, v), 9); g = .5 - s; g = s - (.5 - .11)
        elif pat == 'slat': g = np.abs((b / cell) % 1 - .5) - .16; g = -(.5 - np.abs((b / cell) % 1 - .5) - .16); g = np.abs((b / cell) % 1 - .5); g = .34 - g; g = -g * 1
        elif pat == 'vslat': g = np.abs((a / cell) % 1 - .5) - .34
        else: g = np.ones(len(a))
        if lo: g = np.ones(len(a)) * (-1) if pat == 'none' else np.abs((b / .04) % 1 - .5) - .25
        _, bars, sg = q.cut(-g * cell) if pat != 'none' else (0, empty(), None)
        if pat != 'none' and len(bars.I):
            inn, bars2, sg = q.cut(g * cell * -1); m.add('grille', inn if False else bars_sel(q, g, cell, m, D, lo))
    return f
def bars_sel(q, g, cell, m, D, lo): # g>0 인 부분이 살
    I, O, sg = q.cut(-g * cell)
    if not lo: m.add('grille', wall(sg, D, .008, 1))
    return I
def hexd(u, v):
    k = np.array([-.8660254, .5]); s = np.array([1, 1.7320508]); a = np.stack([u % s[0] - s[0] / 2, v % s[1] - s[1] / 2]); b = np.stack([(u - .5) % s[0] - s[0] / 2, (v - s[1] / 2) % s[1] - s[1] / 2]); w = (a ** 2).sum(0) < (b ** 2).sum(0); g = np.where(w, a, b); g = np.abs(g); return np.maximum(g[0], g[0] * .5 + g[1] * .8660254)
def b_lamp(led, proj3=None, depth=.055, d=(-.12, -.15, -1), glass='lens', inner='lamp_in'):
    def f(m, I, seg, h, lo):
        D = np.array(d, float); D /= np.linalg.norm(D); m.add('trim', wall(seg, D, depth)); m.add(glass, I); q = I.moved(D * depth); 
        for mat, fn, up in led: q = q.refine(lambda M: fn(*h['proj'](M)[:2]), .005 if not lo else .02); a, b, _ = h['proj'](q); L, q, sg = q.cut(fn(a, b)); m.add(mat, L.moved(-D * up)); m.add(inner, wall(sg, -D, up, 1)) 
        m.add(inner, q)
        for c, r in (proj3 or []): # 프로젝터 렌즈
            s = 20 if not lo else 8; k = np.argmin((q.P[:, 0] - c[0]) ** 2 + (q.P[:, 1] - c[1]) ** 2); c = np.array([c[0], c[1], q.P[k, 2] + .012]); L = lathe([(-.03, r * 1.15), (.0, r * 1.18), (.012, r * 1.12), (.012, r * 1.12), (.004, r * .98)], s, 'z'); m.add('chrome', L.moved(c)); L = lathe([(.002, r), (.012, r * .85), (.020, r * .5), (.023, 1e-4)], s, 'z'); m.add('led_head', L.moved(c))
    return f
def b_vent(depth=.05, d=(-.7, 0, -.7), slats=0, mat='underbody'):
    def f(m, I, seg, h, lo):
        D = np.array(d, float); D /= np.linalg.norm(D); m.add('trim', wall(seg, D, depth)); m.add(mat, I.moved(D * depth))
        if slats and not lo:
            a, b, _ = h['proj'](I); g = np.abs((b / slats) % 1 - .5) - .30; L, _, sg = I.moved(D * .014).cut(-g); m.add('trim', L); m.add('trim', wall(sg, D, .012, 1))
    return f

# ---------------------------------------------------------------- 공용 부품
def mirror_part(m, base, c, h=(.115, .062, .075), carbon=False):
    c = np.array(c, float); t = np.linspace(0, 1, 9); a = np.array(base, float); path = np.stack([a + (c - [h[0] * .7, h[1] * .2, 0] - a) * s + [0, .02 * np.sin(s * np.pi), 0] for s in t]); m.add('trim', tube(path, .014, 10, True, (1.6, .7)))
    u = np.linspace(0, np.pi, 17); v = np.linspace(0, 2 * np.pi, 29); U, V = np.meshgrid(u, v, indexing='ij'); e = lambda q, k: np.sign(q) * np.abs(q) ** k; x = e(np.sin(U) * np.cos(V), .72) * h[0]; y = e(np.sin(U) * np.sin(V), .72) * h[1]; z = e(np.cos(U), .8) * h[2]; z = np.where(z < 0, z * .28, z); P = np.stack([x, y, z], -1).reshape(-1, 3) + c; i = np.arange(16)[:, None] * 29 + np.arange(28)[None]; i = i.ravel(); I = np.concatenate([np.stack([i, i + 29, i + 30], 1), np.stack([i, i + 30, i + 1], 1)]); N = P - c; M = Mesh(P, N / np.linalg.norm(N, axis=1, keepdims=True), I).renormal(); m.add('carbon' if carbon else 'paint', M, uv=1); L = rbox(c + [0, 0, -h[2] * .27], (h[0] * .86, h[1] * .80, .004), .003); m.add('chrome', L)
def exhaust(m, c, r=.046, L=.14, ell=1.0, both=True): p = lathe([(0, r * .86), (0, r * .86), (.004, r * .98), (.010, r), (L, r), (L, r * .9), (L, r * .9), (.02, r * .84), (0, r * .86)], 28, 'z'); p.P[:, 0] *= ell; m.add('exhaust', p.moved(c), both); q = lathe([(.05, r * .86), (.05, 1e-4)], 20, 'z'); q.P[:, 0] *= ell; q.N = -q.N; m.add('underbody', q.moved(c), both)
def dash_top(m, d): # 대시보드 윗면: 앞유리 아래까지 이어져 엔진룸이 보이지 않게 막는다
    ys, zs = d['seaty'], d['seatz']; cb = d['cab']; st = np.array(cb['st']); j = .42; zc = st[0, 0] + (st[1, 0] - st[0, 0]) * j; yc = st[0, 1] + (st[1, 1] - st[0, 1]) * j; bw = float(C(cb['bow'])(zc)); dr = float(C(cb['drop'])(zc)); xs = np.linspace(-.735, .735, 25); rows = []
    for k in range(16): # 앞쪽 턱 → 윗면 → 유리 밑단
        u = max(0, (k - 5) / 10); e = u * u * (3 - 2 * u); w = (xs / .765) ** 2; zb = zc - bw * w - .012; yb = yc - dr * w - .012; zf = np.full_like(xs, zs + .555); yf = np.full_like(xs, ys + .545)
        if k <= 5: a = k / 5 * np.pi / 2; z = zf + .035 * (1 - np.sin(a)) * 0 + .035 * (1 - np.cos(a)); y = yf - .035 * (1 - np.sin(a)) - (.03 if k == 0 else 0)
        else: z = zf + .035 + (zb - zf - .035) * u; y = yf + (yb - yf) * (.25 * u + .75 * e)
        rows.append(np.stack([xs, y, z], 1))
    P = np.concatenate(rows); n = len(xs); I = []
    for a in range(15):
        for b in range(n - 1): q = a * n + b; I += [[q, q + n, q + 1], [q + 1, q + n, q + n + 1]]
    M = Mesh(P, np.tile([0., 1., 0.], (len(P), 1)), I).renormal(False)
    if M.N[n * 10 + n // 2, 1] < 0: M = Mesh(P, -M.N, np.array(I)[:, ::-1])
    m.add('interior', M, False)
def interior(m, d):
    ys = d['seaty']; zs = d['seatz']; dash_top(m, d); m.add('interior', rbox((0, ys + .47, zs + .74), (.66, .085, .20), .07, 5), False); m.add('interior', rbox((0, ys + .18, zs + .30), (.12, .14, .62), .05, 4), False); m.add('interior', rbox((0, ys - .05, zs), (.68, .03, 1.1), .02), False); m.add('screen', rbox((0, ys + .475, zs + .535), (.12, .05, .004), .003), False); m.add('trim', rbox((0, ys + .475, zs + .545), (.128, .058, .008), .006), False); m.add('screen', rbox((-.36, ys + .535, zs + .50), (.11, .035, .004), .003), False); m.add('trim', rbox((-.36, ys + .535, zs + .515), (.122, .046, .012), .010), False); m.add('interior', rbox((-.36, ys + .588, zs + .52), (.145, .008, .075), .008), False)
    for x in (-.60, -.14, .24, .60): m.add('trim', rbox((x, ys + .50, zs + .54), (.055, .032, .006), .005), False); [m.add('alu', rbox((x, ys + .50 + q * .018, zs + .533), (.048, .002, .003), .001), False) for q in (-1, 0, 1)]
    m.add('trim', rbox((0, ys + .27, zs + .52), (.13, .10, .02), .015), False); [m.add('alu', lathe([(0, .012), (0, .013), (-.018, .013), (-.018, 1e-4)], 16, 'z').moved((x, ys + .30, zs + .50)), False) for x in (-.07, 0, .07)]
    for sx in (-1, 1):
        x = sx * .36; m.add('seat', rbox((x, ys + .12, zs + .10), (.21, .07, .25), .05, 4), False); 
        for q in (-1, 1): m.add('seat', rbox((x + q * .20, ys + .17, zs + .08), (.04, .07, .24), .035, 4), False); m.add('seat', rbox((x + q * .21, ys + .44, zs - .22), (.045, .24, .07), .04, 4), False)
        R = np.array([[1, 0, 0], [0, .95, -.30], [0, .30, .95]]); b = rbox((0, 0, 0), (.20, .34, .05), .045, 4).xf(R); m.add('seat', b.moved((x, ys + .46, zs - .27)), False); m.add('seat_red', rbox((x, ys + .80, zs - .36), (.11, .075, .045), .035, 4), False)
    t = np.linspace(0, 2 * np.pi, 33); R = .175; p = np.stack([R * np.cos(t), R * np.sin(t) * .94, R * np.sin(t) * -.42], 1) + [-.36, ys + .46, zs + .40]; m.add('interior', tube(p, .016, 8, False), False); m.add('interior', rbox((-.36, ys + .46, zs + .41), (.05, .035, .025), .02), False)
    # 운전자
    m.add('suit', rbox((-.36, ys + .42, zs - .13), (.19, .24, .12), .10, 5), False); h = lathe([(-.15, 1e-4), (-.14, .06), (-.10, .105), (-.03, .130), (.04, .128), (.10, .100), (.135, .05), (.145, 1e-4)], 24, 'y'); m.add('helmet', h.moved((-.36, ys + .84, zs - .15)), False); m.add('visor', rbox((-.36, ys + .85, zs - .035), (.095, .040, .035), .03, 4), False)
    for s in (-1, 1): p = np.array([[-.36 + s * .19, ys + .58, zs - .10], [-.36 + s * .24, ys + .40, zs + .10], [-.36 + s * .165, ys + .47, zs + .38]]); m.add('suit', tube(spline(p, n=5), .045, 10), False)
def edge_curve(d, off=0, n=33, x1=None, which='bowF', z=None, xs=None): # 앞범퍼 평면 윤곽
    x1 = x1 or .93; x = np.linspace(-x1, x1, n); b = C(d[which]); return np.stack([x, z + off - b(np.abs(x))] if which == 'bowF' else [x, z - off + b(np.abs(x))], 1)
def wing(m, y, z, span, chord=.30, mount_x=.38, base_y=.93, base_z=None, mat='carbon', swan=False, aoa=.10, gurney=True):
    n = 40; t = np.linspace(0, 2 * np.pi, n); cs = (1 - np.cos(t)) / 2 # 에어포일
    th = .11; x = cs; yt = 5 * th * (.2969 * np.sqrt(x) - .126 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4); cam = -.07 * 4 * x * (1 - x); sg = np.where(t < np.pi, 1, -1); py = (cam + yt * sg) * chord; pz = -x * chord; c, s = np.cos(aoa), np.sin(aoa); prof = np.stack([py * c - pz * s * 1, pz * c + py * s], 1); xs = np.linspace(-span, span, 9); P = np.concatenate([np.stack([np.full(n, a), y + prof[:, 0], z + prof[:, 1]], 1) for a in xs]); i = (np.arange(8)[:, None] * n + np.arange(n - 1)[None]).ravel(); I = np.concatenate([np.stack([i, i + n, i + n + 1], 1), np.stack([i, i + n + 1, i + 1], 1)]); ctr = np.concatenate([np.stack([np.full(n, a), y + np.interp(x, x[:n // 2], prof[:n // 2, 0]) * 0 + prof[:, 0].mean() * np.ones(n), z + prof[:, 1]], 1) for a in xs]); N = np.tile(np.stack([np.zeros(n), np.gradient(-prof[:, 1]), np.gradient(prof[:, 0])], 1), (9, 1)); g = np.sign((N * (P - ctr)).sum(1).sum()); N = N * g; M = Mesh(P, N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9), I); m.add(mat, M, False, 1)
    e = np.array([[z + .05, y + .06], [z - chord - .04, y + .075], [z - chord - .05, y - .10], [z + .02, y - .10]]); f = plate(np.stack([e[:, 1], e[:, 0]], 1), -.004, .004, .002); q = f.P.copy(); f.P = np.stack([q[:, 1] + span, q[:, 0], q[:, 2]], 1); f.N = f.N[:, [1, 0, 2]]; m.add(mat, f, True, 1)
    if swan: p = np.array([[mount_x, base_y, base_z], [mount_x, (y + base_y) / 2 + .06, base_z + .03], [mount_x, y + .085, z + .02 - chord * .15], [mount_x, y + .055, z - chord * .42], [mount_x, y + .01, z - chord * .5]])
    else: p = np.array([[mount_x, base_y, base_z], [mount_x, (y + base_y) / 2, base_z - .01], [mount_x, y - .01, z - chord * .45]])
    m.add('paint_dark', tube(spline(p, n=8), .028, 10, True, (.32, 1.5)))
    if gurney: m.add(mat, rbox((0, y + chord * np.sin(aoa) * .98 + .006, z - chord * np.cos(aoa)), (span, .010, .002), .0015), False, 1)

exec(open(os.path.join(os.path.dirname(__file__), 'designs.py'), encoding='utf8').read())
if __name__ == '__main__':
    sel = sys.argv[1:] or ['vento', 'typhoon', 'nova', 'wheels']
    for n in sel:
        if n == 'wheels': wheels(); continue
        k = n.split(':'); D = DESIGN[k[0]]()
        if len(k) < 2 or k[1] == 'hi': make(k[0], D, 4)
        if len(k) < 2 or k[1] == 'lo': make(k[0], D, 3, True)
