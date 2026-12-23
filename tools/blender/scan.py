# 가상 포토그래메트리: 실제 형상을 타일 가능하게 흩뿌리고 바로 위에서 촬영해
# 알베도/노멀/높이/AO 를 뽑는다.  blender -b -P scan.py -- <이름> [해상도] [샘플]
import bpy, sys, os, math, numpy as np
args = sys.argv[sys.argv.index('--') + 1:]
NAME = args[0]; RES = int(args[1]) if len(args) > 1 else 2048; SPP = int(args[2]) if len(args) > 2 else 24
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, 'build', 'scan'); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(abs(hash(NAME)) % 1000 if False else sum(map(ord, NAME)))

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA'):
        try: p.compute_device_type = t; p.get_devices(); break
        except Exception: pass
    for d in p.devices: d.use = d.type != 'CPU'
    sc.cycles.device = 'GPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; sc.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'; sc.cycles.filter_width = 1.2; sc.cycles.max_bounces = 1
    return sc

def pnoise(x, y, period, seed, octs=5, gain=0.5):  # 주기적 펄린 노이즈(타일 가능)
    out = np.zeros_like(x, dtype=np.float32); a = 1.0; f = period; r = np.random.default_rng(seed)
    for o in range(octs):
        ang = r.random((f, f)) * 2 * np.pi; gx, gy = np.cos(ang), np.sin(ang); X = x * f; Y = y * f; xi = np.floor(X).astype(int); yi = np.floor(Y).astype(int); fx = X - xi; fy = Y - yi; u = fx**3 * (fx * (fx * 6 - 15) + 10); v = fy**3 * (fy * (fy * 6 - 15) + 10)
        def g(i, j): return gx[(yi + j) % f, (xi + i) % f] * (fx - i) + gy[(yi + j) % f, (xi + i) % f] * (fy - j)
        out += a * ((g(0,0) * (1-u) + g(1,0) * u) * (1-v) + (g(0,1) * (1-u) + g(1,1) * u) * v) * 1.5; a *= gain; f *= 2
    return out

def ico(sub):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1); o = bpy.context.object; m = o.data; v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', v); f = np.array([p.vertices[:] for p in m.polygons]); bpy.data.objects.remove(o); return v.reshape(-1, 3), f

def stone(sub, cuts, seed, flat=0.65):  # 구를 여러 평면으로 깎아 쇄석 모양을 만든다
    r = np.random.default_rng(seed); v, f = ico(sub); v = v.copy()
    for _ in range(cuts): n = r.normal(size=3); n /= np.linalg.norm(n); d = r.uniform(0.55, 0.9); e = np.maximum(0, v @ n - d); v -= e[:, None] * n * 0.96
    v += 0.025 * np.sin(v[:, [1, 2, 0]] * 9 + r.random(3) * 6); v *= np.array([1, r.uniform(0.65, 0.95), flat * r.uniform(0.8, 1.2)]); return v, f

def rotm(yaw, tx, ty):  # (n,) -> (n,3,3)
    cy, sy, ca, sa, cb, sb = np.cos(yaw), np.sin(yaw), np.cos(tx), np.sin(tx), np.cos(ty), np.sin(ty); z = np.zeros_like(cy); o = np.ones_like(cy)
    Z = np.stack([np.stack([cy, -sy, z], -1), np.stack([sy, cy, z], -1), np.stack([z, z, o], -1)], -2); X = np.stack([np.stack([o, z, z], -1), np.stack([z, ca, -sa], -1), np.stack([z, sa, ca], -1)], -2); Y = np.stack([np.stack([cb, z, sb], -1), np.stack([z, o, z], -1), np.stack([-sb, z, cb], -1)], -2); return Z @ X @ Y

def add_mesh(name, V, F, C, smooth=False):  # V(n,3) F(m,k) C(n,3) 선형색
    me = bpy.data.meshes.new(name); n = len(V); m, k = F.shape; me.vertices.add(n); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(m * k); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(m); me.polygons.foreach_set('loop_start', np.arange(0, m * k, k, dtype=np.int32))
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(m, bool))
    me.update(calc_edges=True); a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([C, np.ones((n, 1))], 1).astype(np.float32).ravel()); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    mat = bpy.data.materials.get('vc')
    if not mat:
        mat = bpy.data.materials.new('vc'); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'Col'; d = nt.nodes.new('ShaderNodeBsdfDiffuse'); ou = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(at.outputs['Color'], d.inputs['Color']); nt.links.new(d.outputs[0], ou.inputs[0])
    me.materials.append(mat); return o

def wrap(pos, T, r):  # 경계 근처 인스턴스를 반대편에 복제
    P = [pos]; I = [np.arange(len(pos))]
    for dx in (-T, 0, T):
        for dy in (-T, 0, T):
            if dx == 0 and dy == 0: continue
            q = pos + np.array([dx, dy, 0]); k = (q[:, 0] > -r) & (q[:, 0] < T + r) & (q[:, 1] > -r) & (q[:, 1] < T + r); P.append(q[k]); I.append(np.nonzero(k)[0])
    return np.concatenate(P), np.concatenate(I)

def scatter(name, protos, pos, R, scl, col, T, r, colvar=0.0, smooth=False, vcol=None):
    P, I = wrap(pos, T, r); pid = rng.integers(0, len(protos), len(pos))[I]
    for k, (v, f) in enumerate(protos):
        s = np.nonzero(pid == k)[0]
        if not len(s): continue
        i = I[s]; n = len(s); sc = scl[i] if scl.ndim > 1 else scl[i][:, None]
        V = np.einsum('nij,nvj->nvi', R[i], v[None] * sc[:, None, :]) + P[s][:, None, :]; F = f[None] + (np.arange(n) * len(v))[:, None, None]; C = np.repeat(col[i][:, None, :], len(v), 1)
        if vcol is not None: C = C * vcol[k][None]
        if colvar: C = C * (1 + colvar * (rng.random((n, len(v), 1)) - 0.5))
        add_mesh(name + str(k), V.reshape(-1, 3), F.reshape(-1, f.shape[1]), C.reshape(-1, 3), smooth)

def ground(T, n, hfun, cfun):
    g = np.linspace(-0.05, 1.05, n); X, Y = np.meshgrid(g, g); H = hfun(X % 1, Y % 1); C = cfun(X % 1, Y % 1, H); V = np.stack([X * T, Y * T, H], -1).reshape(-1, 3); i = np.arange(n - 1); a = (i[:, None] * n + i).ravel(); F = np.stack([a, a + 1, a + n + 1, a + n], 1); add_mesh('ground', V, F, C.reshape(-1, 3), True)
    return H

def poisson(T, r, tries=1.0):  # 격자 지터 (타일 안전)
    m = int(T / r); g = (np.stack(np.meshgrid(np.arange(m), np.arange(m)), -1).reshape(-1, 2) + rng.random((m * m, 2)) * 0.95) * (T / m); k = rng.random(len(g)) < tries; return g[k]

def shoot(T, zref):
    sc = bpy.context.scene; cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = T; co = bpy.data.objects.new('c', cam); co.location = (T / 2, T / 2, 5); sc.collection.objects.link(co); sc.camera = co; cam.clip_end = 20
    w = bpy.data.worlds.new('w'); sc.world = w; w.light_settings.distance = T * 0.03; sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.resolution_percentage = 100; vl = sc.view_layers[0]
    vl.use_pass_diffuse_color = True; vl.use_pass_normal = True; vl.use_pass_position = True; vl.use_pass_ambient_occlusion = True
    st = sc.render.image_settings
    if hasattr(st, 'media_type'): st.media_type = 'MULTI_LAYER_IMAGE'
    st.file_format = 'OPEN_EXR_MULTILAYER'; st.color_depth = '32'; path = os.path.join(OUT, NAME + '.exr'); sc.render.filepath = path; sc.render.use_file_extension = False; bpy.ops.render.render(write_still=True)
    import OpenImageIO as oiio
    inp = oiio.ImageInput.open(path); P = {}; k = 0
    while inp.seek_subimage(k, 0): P[inp.spec().get_string_attribute('oiio:subimagename').split('.')[-1]] = np.array(inp.read_image(k, 0, 0, inp.spec().nchannels, oiio.FLOAT)); k += 1
    inp.close(); alb = P['Diffuse Color']; nrm = P['Normal']; pos = P['Position'][..., 2:3]; ao = P['Ambient Occlusion'][..., :1]
    np.savez(os.path.join(OUT, NAME + '.npz'), a=P['Combined'][..., 3].astype('f4'), alb=alb.astype('f4'), nrm=nrm.astype('f4'), h=pos.astype('f4'), ao=ao.astype('f4')); os.remove(path); print('SCAN', NAME, alb.mean((0, 1)), pos.min(), pos.max(), 'DONE')

if NAME != '_none': reset()
lin = lambda r, g, b: np.array([r, g, b], float)
if NAME == 'asphalt':
    T = 2.0; ground(T, 512, lambda x, y: -0.0022 + 0.0009 * pnoise(x, y, 24, 1, 5), lambda x, y, h: np.stack([0.030 + 0.012 * pnoise(x, y, 6, 2)] * 3, -1) * lin(1, 0.985, 0.96))
    pro = [stone(2, 9, i, 0.7) for i in range(10)]
    for rad, sp, tr in ((0.0058, 0.0083, 0.86), (0.0034, 0.0056, 0.80), (0.0018, 0.0040, 0.75)):
        p = poisson(T, sp, tr); n = len(p); sc = rad * rng.uniform(0.65, 1.2, n); z = -sc * 0.50 - rng.random(n) * 0.0012; z = np.minimum(z, 0.0008 - sc * 0.55); g = np.clip(rng.normal(0.125, 0.045, n), 0.05, 0.34); warm = rng.normal(0, 0.035, n); c = np.stack([g * (1 + warm), g, g * (1 - warm)], 1); br = rng.random(n) < 0.03; c[br] = c[br] * 1.9
        scatter('st%f' % rad, pro, np.stack([p[:, 0], p[:, 1], z], 1), rotm(rng.random(n) * 6.28, rng.normal(0, .25, n), rng.normal(0, .25, n)), sc, c, T, 0.02, 0.18)
    shoot(T, 0)
elif NAME == 'gravel':
    T = 2.0; ground(T, 300, lambda x, y: -0.02 + 0.008 * pnoise(x, y, 5, 3), lambda x, y, h: np.stack([0.16 + 0 * x] * 3, -1) * lin(1, .9, .76)); pro = [stone(3, 12, 40 + i, 0.62) for i in range(14)]
    for rad, sp, zo, tr in ((0.010, 0.013, -0.014, 1), (0.016, 0.022, -0.004, 0.9), (0.023, 0.040, 0.006, 0.62), (0.007, 0.012, 0.004, 0.5)):
        p = poisson(T, sp, tr); n = len(p); sc = rad * rng.uniform(0.6, 1.25, n); g = np.clip(rng.normal(0.36, 0.085, n), .14, .62); warm = rng.normal(0.075, 0.05, n); c = np.stack([g * (1 + warm), g, g * (1 - warm * 1.3)], 1)
        scatter('g%f' % rad, pro, np.stack([p[:, 0], p[:, 1], zo + rng.normal(0, .003, n) + 0.006 * pnoise(p[:, 0] / T, p[:, 1] / T, 4, 9)], 1), rotm(rng.random(n) * 6.28, rng.normal(0, .5, n), rng.normal(0, .5, n)), sc, c, T, 0.05, 0.12)
    shoot(T, 0)
elif NAME in ('grass', 'drygrass'):
    dry = NAME == 'drygrass'; T = 2.5; soil = lin(.105, .078, .050)
    ground(T, 400, lambda x, y: 0.012 * pnoise(x, y, 5, 4) - 0.004, lambda x, y, h: (0.8 + 0.5 * pnoise(x, y, 20, 5))[..., None] * soil)
    def blade(seed):
        r = np.random.default_rng(seed); S = 4; t = np.linspace(0, 1, S); bend = r.uniform(0.35, 1.25); w = 0.052 * (1 - t**2.2) + 0.003; y = np.sin(t * bend) / bend; z = (1 - np.cos(t * bend)) / bend * .9 + t * .15; tw = r.uniform(-.8, .8) * t; cx = r.uniform(-.25, .25) * t**2
        L = np.stack([cx - w * np.cos(tw), z, y + w * np.sin(tw) * .3], 1); Rr = np.stack([cx + w * np.cos(tw), z, y - w * np.sin(tw) * .3], 1); v = np.concatenate([L, Rr]); i = np.arange(S - 1); f = np.stack([i, i + S, i + S + 1, i + 1], 1); g = np.concatenate([0.42 + 0.68 * t, 0.36 + 0.64 * t]); return v, f, g[:, None] * np.ones(3)
    B = [blade(i) for i in range(16)]; N = 400000 if not dry else 260000
    p = rng.random((N, 2)) * T; u, v = p[:, 0] / T, p[:, 1] / T; dens = pnoise(u, v, 4, 7, 4) + (0.8 if not dry else 0.35); k = rng.random(N) < np.clip(dens * 1.5 + .25, .05, 1); p = p[k]; n = len(p); u, v = u[k], v[k]; patch = pnoise(u, v, 3, 8, 3)
    base = np.array([[.075, .135, .026], [.105, .165, .034], [.055, .105, .024], [.135, .165, .050]]) if not dry else np.array([[.24, .19, .085], [.19, .165, .065], [.10, .125, .036], [.29, .235, .12]]); c = base[rng.integers(0, 4, n)] * rng.uniform(.75, 1.25, (n, 1)); d = rng.random(n) < (0.10 + 0.14 * np.clip(patch, 0, 1)); c[d] = lin(.27, .215, .105) * rng.uniform(.7, 1.1, (d.sum(), 1)); c *= (1 + 0.22 * patch)[:, None]
    sc = rng.uniform(.030, .062, n) * (1 + .4 * patch); scatter('b', [(b[0], b[1]) for b in B], np.concatenate([p, 0.010 * pnoise(u, v, 5, 4)[:, None] - .004], 1), rotm(rng.random(n) * 6.28, rng.normal(0.15, .35, n), rng.normal(0, .35, n)), sc, c, T, 0.08, 0, True, [b[2] for b in B])
    a = np.linspace(0, 2 * np.pi, 9)[:-1]; leaf = np.concatenate([[[0, 0, 0]], np.stack([np.cos(a), np.sin(a) * .8, .12 * np.cos(2 * a)], 1)]); lf = np.stack([np.zeros(8, int), np.arange(1, 9), np.roll(np.arange(1, 9), -1)], 1)  # 클로버 잎
    m = 2600 if not dry else 700; q = rng.random((m, 2)) * T; kk = pnoise(q[:, 0] / T, q[:, 1] / T, 5, 13, 3) > .12; q = q[kk]; m = len(q); scatter('clv', [(leaf, lf)], np.concatenate([q, rng.uniform(.015, .035, (m, 1))], 1), rotm(rng.random(m) * 6.28, rng.normal(0, .3, m), rng.normal(0, .3, m)), rng.uniform(.006, .011, m), lin(.07, .15, .035) * rng.uniform(.7, 1.3, (m, 1)), T, .03)
    shoot(T, 0)
elif NAME == 'forest':
    T = 3.0; ground(T, 500, lambda x, y: 0.03 * pnoise(x, y, 4, 21) + .004 * pnoise(x, y, 40, 22, 3), lambda x, y, h: (0.75 + 0.6 * pnoise(x, y, 14, 23))[..., None] * lin(.085, .058, .036))
    zf = lambda p: 0.03 * pnoise(p[:, 0] / T, p[:, 1] / T, 4, 21)
    needle = np.array([[-.5, -.022, 0], [.5, -.012, .02], [.5, .012, .02], [-.5, .022, 0], [0, 0, .05]]); nf = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
    n = 210000; p = rng.random((n, 2)) * T; pal = np.array([[.20, .115, .055], [.27, .165, .075], [.14, .085, .045], [.10, .068, .04]]); c = pal[rng.integers(0, 4, n)] * rng.uniform(.65, 1.2, (n, 1)); scatter('nd', [(needle, nf)], np.concatenate([p, zf(p)[:, None] + rng.random((n, 1)) * .012], 1), rotm(rng.random(n) * 6.28, rng.normal(0, .15, n), rng.normal(0, .22, n)), rng.uniform(.022, .042, n), c, T, .05)
    a = np.linspace(0, 1, 7); w = np.sin(np.pi * a**.8) * .30; L = np.stack([a - .5, w, .10 * w + .10 * (a - .5)**2], 1); R = L * [1, -1, 1]; M = np.stack([a - .5, 0 * a, -.02 + .1 * (a - .5)**2], 1); lv = np.concatenate([L, M, R]); i = np.arange(6); lf = np.concatenate([np.stack([i, i + 1, i + 8, i + 7], 1), np.stack([i + 7, i + 8, i + 15, i + 14], 1)])
    n = 1300; p = rng.random((n, 2)) * T; pal = np.array([[.30, .165, .055], [.22, .115, .045], [.36, .24, .09], [.13, .085, .05], [.16, .16, .05]]); scatter('lf', [(lv, lf)], np.concatenate([p, zf(p)[:, None] + .010 + rng.random((n, 1)) * .012], 1), rotm(rng.random(n) * 6.28, rng.normal(0, .35, n), rng.normal(0, .35, n)), rng.uniform(.035, .075, n), pal[rng.integers(0, 5, n)] * rng.uniform(.7, 1.15, (n, 1)), T, .08, .1)
    th = np.linspace(0, 6.283, 7)[:-1]; K = 7; ts = np.linspace(-.5, .5, K); rr = np.random.default_rng(5); tw = []
    for q in range(6): cx = np.cumsum(rr.normal(0, .035, K)); cv = np.concatenate([np.stack([np.full(6, t), cx[j] + np.cos(th) * .018 * (1 - .5 * (t + .5)), .018 + np.sin(th) * .018], 1) for j, t in enumerate(ts)]); fi = np.concatenate([np.stack([j * 6 + np.arange(6), j * 6 + np.roll(np.arange(6), -1), (j + 1) * 6 + np.roll(np.arange(6), -1), (j + 1) * 6 + np.arange(6)], 1) for j in range(K - 1)]); tw.append((cv, fi))
    n = 900; p = rng.random((n, 2)) * T; scatter('tw', tw, np.concatenate([p, zf(p)[:, None] + .012], 1), rotm(rng.random(n) * 6.28, 0 * p[:, 0], rng.normal(0, .06, n)), rng.uniform(.06, .32, n), lin(.13, .095, .065) * rng.uniform(.5, 1.5, (n, 1)), T, .35, .15, True)
    n = 26000; p = rng.random((n, 2)) * T; k = pnoise(p[:, 0] / T, p[:, 1] / T, 5, 31, 4) > .14; p = p[k]; n = len(p); pro = [stone(1, 3, 90 + i, .9) for i in range(5)]; scatter('ms', pro, np.concatenate([p, zf(p)[:, None] + .004], 1), rotm(rng.random(n) * 6.28, rng.normal(0, .4, n), rng.normal(0, .4, n)), rng.uniform(.005, .014, n), lin(.085, .125, .028) * rng.uniform(.55, 1.4, (n, 1)), T, .04, .3)
    pro = [stone(3, 10, 70 + i, .6) for i in range(6)]; n = 130; p = rng.random((n, 2)) * T; scatter('rk', pro, np.concatenate([p, zf(p)[:, None] + .004], 1), rotm(rng.random(n) * 6.28, rng.normal(0, .2, n), rng.normal(0, .2, n)), rng.uniform(.012, .05, n), lin(.22, .21, .19) * rng.uniform(.6, 1.3, (n, 1)), T, .08, .1); shoot(T, 0)
elif NAME == 'dirt':
    T = 2.0; ground(T, 700, lambda x, y: .010 * pnoise(x, y, 6, 51, 7, .58), lambda x, y, h: (0.95 + 0.35 * pnoise(x, y, 9, 52, 6) + h * 12)[..., None] * lin(.205, .150, .098)); zf = lambda p: .010 * pnoise(p[:, 0] / T, p[:, 1] / T, 6, 51, 7, .58); pro = [stone(2, 9, 60 + i, .65) for i in range(10)]
    for rad, n in ((.0035, 42000), (.008, 4200), (.017, 420)): p = rng.random((n, 2)) * T; g = np.clip(rng.normal(.26, .06, n), .1, .5); scatter('p%f' % rad, pro, np.concatenate([p, zf(p)[:, None] + rad * .1], 1), rotm(rng.random(n) * 6.28, rng.normal(0, .4, n), rng.normal(0, .4, n)), rad * rng.uniform(.6, 1.4, n), np.stack([g * 1.08, g * .95, g * .78], 1), T, .04, .12)
    shoot(T, 0)
