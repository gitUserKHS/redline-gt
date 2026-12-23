# 잎/가지 카드 아틀라스: 실제 바늘잎과 잎사귀 형상을 만들어 투명 배경으로 촬영한다.
#   blender -b -P foliage.py -- <spruce|leafA|leafB|shrub>
import bpy, sys, os, math, numpy as np
sys.argv.append('--') if '--' not in sys.argv else None
_a = sys.argv[sys.argv.index('--') + 1:]; KIND = _a[0]; sys.argv = [sys.argv[0], '--', '_none', '1024', '48']
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scan.py'), encoding='utf8').read())
NAME = KIND; rng = np.random.default_rng(sum(map(ord, KIND)))
VV, FF, CC, off = [], [], [], 0
def emit(v, f, c):
    global off
    VV.append(v); FF.append(f + off); CC.append(np.broadcast_to(c, v.shape)); off += len(v)
def tube(p, r, c, k=6):  # 중심선 p(n,3), 반지름 r(n)
    n = len(p); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; up = np.array([0, 0, 1.]); a = np.cross(t, up); a /= np.maximum(np.linalg.norm(a, axis=1)[:, None], 1e-5); b = np.cross(a, t); th = np.linspace(0, 2 * np.pi, k, endpoint=False)
    v = (p[:, None] + (np.cos(th)[None, :, None] * a[:, None] + np.sin(th)[None, :, None] * b[:, None]) * r[:, None, None]).reshape(-1, 3); i = np.arange(k); f = np.concatenate([np.stack([j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i], 1) for j in range(n - 1)]); emit(v, f, c)
def quads(P, D, N, L, W, C):  # 바늘: 중심에서 D 방향, 폭 방향 N
    m = len(P); tip = P + D * L[:, None]; a = P + N * W[:, None]; b = P - N * W[:, None]; mid = P + D * L[:, None] * .6; v = np.stack([a, b, mid - N * W[:, None] * .9, tip - N * W[:, None] * .15, tip + N * W[:, None] * .15, mid + N * W[:, None] * .9], 1).reshape(-1, 3); i = np.arange(m)[:, None] * 6; f = np.concatenate([i + [[0, 1, 2, 5]], i + [[5, 2, 3, 4]]]); emit(v, f, np.repeat(C, 6, 0))
norm = lambda x: x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-6)
def twig_needles(p0, d, L, sag, col, nl=.018, dens=900):  # 솔가지 하나: 축을 따라 바늘
    n = 10; t = np.linspace(0, 1, n); side = norm(np.cross(d, [0, 0, 1.])); c = p0 + d * (t * L)[:, None] + np.array([0, 0, -1.]) * (sag * t**2 * L)[:, None] + side * (rng.normal(0, .02) * L * np.sin(t * 3))[:, None]; tube(c, np.linspace(.0026, .0010, n) * (1 + L), lin(.12, .075, .045), 5)
    m = int(dens * L); u = rng.random(m)**.92; q = np.stack([np.interp(u, t, c[:, k]) for k in range(3)], 1); tg = norm(np.stack([np.interp(u, t, np.gradient(c[:, k])) for k in range(3)], 1)); ph = rng.random(m) * 2 * np.pi; a = norm(np.cross(tg, [0, 0, 1.])); b = np.cross(a, tg); rad = a * np.cos(ph)[:, None] + b * (np.sin(ph) * .75 + .18)[:, None]; D = norm(rad * 1.0 + tg * .80); N = norm(np.cross(D, tg)); young = np.clip((u - .72) * 3, 0, 1)[:, None]; C = (col * (1 - young) + lin(.085, .135, .040) * young) * rng.uniform(.65, 1.3, (m, 1)); quads(q, D, N, nl * rng.uniform(.75, 1.15, m) * (1 - .35 * u), np.full(m, .00135), C)
def leaf(kind):  # 잎 한 장 (길이 1)
    n = 9; t = np.linspace(0, 1, n)
    if kind == 'oval': w = np.sin(np.pi * t**.85) * .30
    elif kind == 'heart': w = np.sin(np.pi * t**.62) * .43
    else: w = np.sin(np.pi * t**.9) * .17
    z = -.18 * t**2; L = np.stack([-w, t, z + .22 * w], 1); R = L * [-1, 1, 1]; M = np.stack([0 * t, t, z], 1); v = np.concatenate([L, M, R]); i = np.arange(n - 1); f = np.concatenate([np.stack([i, i + n, i + n + 1, i + 1], 1), np.stack([i + n, i + 2 * n, i + 2 * n + 1, i + n + 1], 1)]); g = np.concatenate([np.full(n, 1.), np.full(n, 1.45), np.full(n, 1.)]); return v, f, g[:, None]
def leaves(P, D, sz, cols, kind):
    v, f, g = leaf(kind)
    for p, d, s, c in zip(P, D, sz, cols):
        z = norm(np.array([rng.normal(0, .55), rng.normal(0, .55), 1.])); x = norm(np.cross(d, z)); z = np.cross(x, d); M = np.stack([x, d, z]); emit((v * s) @ M + p, f, c * g)
def twig_leaves(p0, d, L, n, size, pal, kind, col=(.13, .09, .06)):
    k = 8; t = np.linspace(0, 1, k); bend = norm(np.cross(d, [0, 0, 1.])) * rng.normal(0, .18); c = p0 + d * (t * L)[:, None] + bend * (t**2 * L)[:, None] + np.array([0, 0, .04]) * np.sin(t * 5)[:, None] * L; tube(c, np.linspace(.004, .0012, k) * (.6 + L), lin(*col), 5); u = np.linspace(.12, 1, n) + rng.normal(0, .02, n); u = np.clip(u, 0, 1); q = np.stack([np.interp(u, t, c[:, j]) for j in range(3)], 1); s = np.where(np.arange(n) % 2, 1, -1); a = norm(np.cross(d, [0, 0, 1.])); D = norm(d[None] * (.55 + .6 * u[:, None]**3) + a[None] * (s * (1 - .8 * u**4))[:, None] + rng.normal(0, .18, (n, 3))); leaves(q, D, size * rng.uniform(.7, 1.15, n), pal[rng.integers(0, len(pal), n)] * rng.uniform(.72, 1.22, (n, 1)), kind)
T = 1.0
if KIND == 'spruce':  # 카드 u: 줄기(아래)->끝(위). 길이 1m 단위로 그려 엔진에서 늘린다
    ax = np.array([0, 1., 0]); base = np.array([.5, .015, 0]); green = lin(.030, .062, .024); n = 46
    twig_needles(base, ax, .96, .02, green, .024, 1700)
    for i in range(n):
        u = .05 + .86 * (i / n)**.95; s = 1 if i % 2 else -1; L = (.46 * (1 - u)**.75 + .07) * rng.uniform(.82, 1.12) * min(1, .55 + u * 3); d = norm(np.array([s * 1.0, .62 + .3 * u, rng.normal(-.05, .10)])); p = base + ax * u * .96 + np.array([0, 0, rng.normal(0, .012)]); twig_needles(p, d, L, .10, green * rng.uniform(.8, 1.25), .022, 1500)
        for j in range(int(L * 26)): uu = rng.uniform(.2, .85); s2 = rng.choice([-1, 1]); q = p + d * L * uu; dd = norm(np.array([d[0] * .55 - d[1] * s2 * .75, d[1] * .55 + d[0] * s2 * .75, rng.normal(-.1, .12)])); twig_needles(q, dd, L * .36 * (1 - uu * .6), .1, green * rng.uniform(.8, 1.3), .020, 1500)
elif KIND in ('leafA', 'leafB', 'shrub'):
    pal, kind, size = {'leafA': (np.array([[.052, .092, .024], [.070, .115, .030], [.042, .078, .022], [.088, .128, .036]]), 'oval', .054), 'leafB': (np.array([[.074, .112, .028], [.098, .134, .034], [.056, .094, .026], [.122, .142, .038]]), 'heart', .050), 'shrub': (np.array([[.050, .092, .026], [.070, .115, .030], [.090, .125, .034]]), 'narrow', .070)}[KIND]
    base = np.array([.5, .01, 0]); ax = np.array([0, 1., 0]); twig_leaves(base, ax, .92, 30, size, pal, kind)
    for i in range(13):  # 잎 무리 사이로 하늘이 비치도록 성기게 둔다 (빽빽하면 카드 한 장이 큰 잎 하나로 보인다)
        u = .10 + .76 * (i + rng.uniform(-.3, .3)) / 13; s = 1 if i % 2 else -1; L = (.52 * (1 - u * .62)) * rng.uniform(.62, 1.10); d = norm(np.array([s * 1., .55 + .7 * u + rng.normal(0, .18), rng.normal(0, .25)])); b0 = base + ax * u * .92; twig_leaves(b0, d, L, int(5 + 27 * L), size, pal, kind)
        for j in range(2): v = rng.uniform(.35, .75); s2 = 1 if j else -1; dd = norm(d + np.array([-d[1], d[0], 0]) * s2 * rng.uniform(.6, 1.1)); twig_leaves(b0 + d * L * v, dd, L * rng.uniform(.28, .5), int(3 + 16 * L), size * .92, pal * .92, kind)
    for i in range(10): q = np.array([rng.uniform(.22, .78), rng.uniform(.2, .8), rng.uniform(-.10, -.03)]); d = norm(np.array([rng.normal(), rng.normal() + .5, 0])); twig_leaves(q, d, .22, 9, size, pal * .85, kind)
V, C = np.concatenate(VV), np.concatenate(CC); q = [f for f in FF]; lo, hi = V[:, :2].min(0), V[:, :2].max(0); k = .985 / max(hi[1] - 0, 2 * max(.5 - lo[0], hi[0] - .5)); V = V * [k, k, 1]; V[:, 0] += .5 - .5 * k; V[:, 1] -= max(0, (lo[1] * k)) - .004; reset(); add_mesh('fol', V, np.concatenate(q), C); bpy.context.scene.render.film_transparent = True
bpy.context.scene.render.use_file_extension = False; shoot(T, 0)
