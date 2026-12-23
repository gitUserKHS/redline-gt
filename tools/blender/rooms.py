# 창 너머로 보이는 실내 16종을 Cycles 로 구워 한 장(4x4)으로 묶는다. blender -b -P tools/blender/rooms.py -- [번호...]
# 앞면(창)을 꽉 채우는 투시로 찍으므로 셰이더는 방 상자와 만난 점을 같은 투시로 되짚어 읽는다: 배율 = D/(D+깊이), D = 방 깊이
import bpy, sys, os, math, random, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, 'build', 'rooms'); os.makedirs(OUT, exist_ok=True)
W, H, D = 7.0, 4.0, 7.0
class B:
    def __init__(s): s.v, s.f, s.c = [], [], []
    def quad(s, p, c): n = len(s.v); s.v += p; s.f.append((n, n + 1, n + 2, n + 3)); s.c.append(c)
    def box(s, x0, y0, z0, x1, y1, z1, c): n = len(s.v); s.v += [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]; s.f += [tuple(n + i for i in q) for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))]; s.c += [c] * 6
    def cyl(s, x, y, z0, z1, r0, r1, c, n=14):
        k = len(s.v); s.v += [(x + r * math.cos(a * 2 * math.pi / n), y + r * math.sin(a * 2 * math.pi / n), z) for z, r in ((z0, r0), (z1, r1)) for a in range(n)]
        for i in range(n): j = (i + 1) % n; s.f.append((k + i, k + j, k + n + j, k + n + i)); s.c.append(c)
        s.f.append(tuple(k + n + i for i in range(n))); s.c.append(c); s.f.append(tuple(k + n - 1 - i for i in range(n))); s.c.append(c)
    def ball(s, x, y, z, r, c, sz=1., n=12):
        for j in range(n // 2): a0, a1 = math.pi * j / (n // 2) - math.pi / 2, math.pi * (j + 1) / (n // 2) - math.pi / 2; s.cyl(x, y, z + math.sin(a0) * r * sz, z + math.sin(a1) * r * sz, max(1e-3, math.cos(a0) * r), max(1e-3, math.cos(a1) * r), c, n)
    def make(s, name, rough=.5, emit=0., metal=0.):
        if not s.v: return
        m = bpy.data.meshes.new(name); m.from_pydata(s.v, [], s.f); a = m.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); d = []
        for p, c in zip(m.polygons, s.c): d += list(c + (1,) if len(c) == 3 else c) * len(p.vertices)
        a.data.foreach_set('color', d); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); t = bpy.data.materials.new(name); t.use_nodes = True; nt = t.node_tree; b = nt.nodes['Principled BSDF']; k = nt.nodes.new('ShaderNodeVertexColor'); k.layer_name = 'Col'; nt.links.new(k.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
        if emit: nt.links.new(k.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
        m.materials.append(t)
def room(k):
    R = random.Random(100 + k); S, G, E, M = B(), B(), B(), B(); warm, neu, cool = (1, .72, .44), (1, .90, .76), (.88, .95, 1)
    def shell(wall, floor, ceil, side=None): S.quad([(0, D, 0), (W, D, 0), (W, D, H), (0, D, H)], wall); S.quad([(0, 0, 0), (0, D, 0), (0, D, H), (0, 0, H)], side or wall); S.quad([(W, D, 0), (W, 0, 0), (W, 0, H), (W, D, H)], side or wall); S.quad([(0, 0, H), (0, D, H), (W, D, H), (W, 0, H)], ceil); G.quad([(0, 0, 0), (W, 0, 0), (W, D, 0), (0, D, 0)], floor); S.box(0, D - .03, 0, W, D, .12, tuple(q * .6 for q in wall))
    def tiles(a, b, s, wood=False):
        nx, ny = int(W / s) + 1, int(D / s) + 1
        for i in range(nx):
            for j in range(ny): v = R.uniform(.80, 1.14); c = [q * v for q in (a if (i + j) & 1 or wood else b)]; G.quad([(i * s, j * s, .003), (min(W, i * s + s * .985), j * s, .003), (min(W, i * s + s * .985), min(D, j * s + s * .985), .003), (i * s, min(D, j * s + s * .985), .003)], tuple(c))
    def troffer(c, e=1., nx=3, ny=4, sx=.6, sy=1.2):
        for i in range(nx):
            for j in range(ny): x, y = W * (i + .5) / nx, D * (j + .5) / ny; E.box(x - sx / 2, y - sy / 2, H - .02, x + sx / 2, y + sy / 2, H - .005, tuple(q * e for q in c)); S.box(x - sx / 2 - .04, y - sy / 2 - .04, H - .012, x + sx / 2 + .04, y + sy / 2 + .04, H, (.7, .7, .7))
    def goods(x0, y0, x1, y1, z0, z1, ax, face, pal, dens=.94):  # 선반 가득한 상품. ax: 늘어선 축
        nz = max(1, int((z1 - z0) / .38)); L = (x1 - x0) if ax == 0 else (y1 - y0)
        for z in range(nz + 1): S.box(x0, y0, z0 + z * (z1 - z0) / nz - .02, x1, y1, z0 + z * (z1 - z0) / nz, (.62, .62, .60))
        for z in range(nz):
            t = 0; zz = z0 + z * (z1 - z0) / nz
            while t < L - .12:
                w = R.uniform(.05, .13); n = R.randint(1, 5); c = R.choice(pal); c = tuple(min(.9, q * R.uniform(.7, 1.25)) for q in c); h = R.uniform(.14, .32)
                for i in range(n):
                    if t + w > L: break
                    if R.random() < dens: d = R.uniform(.0, .05); (S if R.random() < .7 else M).box(*((x0 + t, y0 + (d if face < 0 else .06), zz, x0 + t + w * .92, y1 - (d if face > 0 else .06), zz + h) if ax == 0 else (x0 + (d if face < 0 else .06), y0 + t, zz, x1 - (d if face > 0 else .06), y0 + t + w * .92, zz + h)), c)
                    t += w
                t += R.uniform(0, .02)
    def table(x, y, r, c, leg=(.04, .04, .045), h=.74): S.cyl(x, y, h - .03, h, r, r, c, 20); M.cyl(x, y, 0, h - .03, .035, .035, leg, 8); M.cyl(x, y, 0, .02, r * .55, r * .5, leg, 16)
    def chair(x, y, a, c, leg=(.05, .045, .04)):
        ca, sa = math.cos(a), math.sin(a); P = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
        for u in (-.18, .18):
            for v in (-.18, .18): q = P(u, v); M.cyl(q[0], q[1], 0, .44, .014, .014, leg, 6)
        q = P(0, 0); S.cyl(q[0], q[1], .44, .49, .23, .23, c, 14)
        for i in range(7): q = P(-.20 + i * .067, -.21); S.box(q[0] - .034, q[1] - .034, .5, q[0] + .034, q[1] + .034, .86, c)
    def pend(x, y, z, r, c, e=1., shade=(.03, .03, .03)): M.cyl(x, y, z + .1, H, .006, .006, (.02, .02, .02), 6); M.cyl(x, y, z, z + .2, r, r * .25, shade, 18); E.ball(x, y, z + .02, r * .55, tuple(q * e for q in c), .7)
    def person(x, y, c1, c2, a=1.): S.cyl(x - .07, y, 0, .85 * a, .07, .08, c2, 10); S.cyl(x + .07, y, 0, .85 * a, .07, .08, c2, 10); S.cyl(x, y, .82 * a, 1.42 * a, .15, .20, c1, 12); S.ball(x, y, 1.62 * a, .11, (.55, .38, .28), 1.2); S.cyl(x - .23, y, .85 * a, 1.4 * a, .04, .05, c1, 8); S.cyl(x + .23, y, .85 * a, 1.4 * a, .04, .05, c1, 8)
    def plant(x, y, s=1.):
        S.cyl(x, y, 0, .35 * s, .15 * s, .19 * s, (.35, .33, .30), 12)
        for i in range(70): a, b, l = R.uniform(0, 6.28), R.uniform(.1, 1.2), R.uniform(.25, .75) * s; q = (x + math.cos(a) * math.sin(b) * l, y + math.sin(a) * math.sin(b) * l, .35 * s + math.cos(b) * l * 1.3); S.box(q[0] - .05 * s, q[1] - .04 * s, q[2], q[0] + .05 * s, q[1] + .04 * s, q[2] + .012, (.05, .16 * R.uniform(.6, 1.3), .04))
    def frame(x, z, w, h, c, y=D): M.box(x - w / 2 - .03, y - .04, z - h / 2 - .03, x + w / 2 + .03, y - .01, z + h / 2 + .03, (.03, .03, .03)); S.box(x - w / 2, y - .05, z - h / 2, x + w / 2, y - .02, z + h / 2, c)
    snack = [(.75, .08, .05), (.85, .55, .05), (.08, .25, .65), (.10, .50, .15), (.85, .85, .80), (.65, .20, .45), (.90, .35, .05), (.15, .55, .60), (.05, .05, .06)]; pale = [(.85, .84, .80), (.75, .55, .60), (.55, .72, .75), (.80, .74, .60), (.30, .42, .60), (.20, .20, .22)]
    if k == 0:  # 편의점
        shell((.75, .74, .70), (.55, .54, .50), (.82, .82, .80)); tiles((.62, .61, .57), (.55, .54, .50), .45); troffer(cool, 1.2, 3, 5, .3, 1.2); goods(.05, 1.2, .5, D - .1, .15, 2.1, 1, 1, snack); goods(.6, D - .5, W - .1, D - .08, .15, 2.2, 0, -1, snack)
        for x in (2.0, 3.6): goods(x, 2.0, x + .35, 5.6, .15, 1.5, 1, -1, snack); goods(x + .4, 2.0, x + .75, 5.6, .15, 1.5, 1, 1, snack)
        S.box(5.0, 1.2, 0, 5.6, 4.6, 1.0, (.70, .68, .62)); S.box(4.95, 1.15, 1.0, 5.65, 4.65, 1.05, (.12, .12, .13)); M.box(5.2, 1.8, 1.05, 5.45, 2.2, 1.4, (.05, .05, .05)); person(6.1, 2.6, (.10, .30, .22), (.05, .05, .07)); goods(W - .4, 1.2, W - .05, 4.6, 1.1, 2.5, 1, -1, snack); [E.box(5.0, 1.3 + i * .85, 2.75, 5.02, 2.0 + i * .85, 3.2, R.choice([(1, .8, .4), (.5, .8, 1), (1, .4, .3)])) for i in range(4)]
    elif k == 1:  # 카페
        shell((.20, .15, .11), (.30, .18, .10), (.05, .05, .05), (.42, .36, .30)); tiles((.34, .20, .11), (.30, .18, .10), .35, True); S.box(.2, D - 1.6, 0, 4.6, D - 1.0, 1.05, (.24, .13, .07)); S.box(.15, D - 1.65, 1.05, 4.65, D - .95, 1.10, (.62, .60, .56)); goods(.4, D - .35, 4.4, D - .05, 1.3, 2.6, 0, -1, [(.5, .3, .18), (.7, .65, .55), (.12, .10, .09)], .7); person(2.4, D - .7, (.06, .06, .06), (.05, .05, .05)); E.box(.5, D - .06, 2.85, 4.3, D - .04, 3.35, (.35, .26, .16)); M.box(3.2, D - 1.5, 1.1, 3.9, D - 1.1, 1.55, (.6, .6, .6))
        for x, y in ((1.2, 1.3), (3.2, 1.8), (5.3, 1.2), (5.6, 3.6), (1.4, 3.7)): table(x, y, .36, (.45, .28, .16)); chair(x - .55, y, -math.pi / 2, (.10, .07, .05)); chair(x + .55, y, math.pi / 2, (.10, .07, .05)); pend(x, y, 2.35, .19, warm, 16)
        person(5.85, 3.6, (.45, .42, .38), (.05, .07, .14), .78); person(.65, 1.3, (.35, .10, .08), (.1, .1, .1), .78); plant(6.5, 5.8, 1.5); plant(.5, 5.0, 1.1); [frame(5.3 + i * .85, 2.0, .6, .8, R.choice(pale)) for i in range(2)]
    elif k == 2:  # 옷가게
        shell((.78, .77, .74), (.48, .46, .43), (.72, .72, .70)); tiles((.50, .48, .45), (.47, .45, .42), .8); cl = [(.10, .10, .11), (.60, .56, .48), (.32, .10, .09), (.12, .18, .30), (.72, .70, .66), (.35, .33, .22), (.55, .40, .30)]
        for x, s in ((.35, 1), (W - .35, -1)):
            for y0 in (1.0, 3.6): M.cyl(x, y0, 1.75, 1.78, .02, .02, (.1, .1, .1)); M.box(x - .015, y0, 1.72, x + .015, y0 + 2.2, 1.75, (.1, .1, .1)); [S.box(x - .22, y0 + .05 + i * .075, .75 + R.uniform(-.2, .15), x + .22, y0 + .05 + i * .075 + R.uniform(.03, .06), 1.70, R.choice(cl)) for i in range(28)]; S.box(x - .3, y0, 2.0, x + .3, y0 + 2.2, 2.04, (.45, .30, .18)); [S.box(x - .2, y0 + .2 + i * .5, 2.04, x + .2, y0 + .5 + i * .5, 2.04 + R.uniform(.08, .3), R.choice(cl)) for i in range(4)]
        for x, y in ((1.7, 1.0), (3.5, .9), (5.2, 1.1)): c1, c2 = R.choice(cl), R.choice(cl); S.cyl(x, y, 0, .10, .32, .32, (.7, .7, .68), 20); person(x, y, c1, c2, 1.05)
        S.box(2.4, 3.2, 0, 4.6, 4.2, .85, (.50, .34, .20)); [S.box(2.5 + i * .42, 3.3, .85, 2.85 + i * .42, 3.65, .85 + R.uniform(.05, .22), R.choice(cl)) for i in range(5)]; [S.box(2.5 + i * .42, 3.75, .85, 2.85 + i * .42, 4.1, .85 + R.uniform(.05, .22), R.choice(cl)) for i in range(5)]; S.box(2.2, D - 1.2, 0, 4.8, D - .7, 1.05, (.16, .15, .15)); person(3.4, D - .5, (.1, .1, .1), (.1, .1, .1)); E.box(2.3, D - .05, 2.4, 4.7, D - .03, 2.95, (.5, .42, .32)); [E.cyl(.9 + i * 1.3, y, H - .06, H - .02, .09, .09, tuple(q * 7 for q in neu), 12) for i in range(5) for y in (.9, 2.4, 3.9, 5.4)]
    elif k == 3:  # 식당
        shell((.42, .16, .09), (.22, .15, .11), (.10, .08, .07), (.50, .40, .30)); tiles((.24, .17, .12), (.20, .14, .10), .5)
        for x in (1.1, 3.5, 5.9):
            for y in (1.2, 3.0, 4.8): S.box(x - .6, y - .38, .70, x + .6, y + .38, .74, (.45, .28, .15)); M.box(x - .05, y - .05, 0, x + .05, y + .05, .7, (.05, .05, .05)); [chair(x + u, y + v, 0 if v > 0 else math.pi, (.18, .09, .05)) for u in (-.3, .3) for v in (-.62, .62)]; M.cyl(x, y, .74, .82, .14, .16, (.4, .4, .42)); [S.cyl(x + u, y + v, .74, .78, .07, .08, (.8, .8, .78), 10) for u, v in ((-.35, .2), (.35, -.2), (-.3, -.22), (.3, .22))]; M.cyl(x, y, 1.75, H, .09, .09, (.45, .45, .46)); pend(x + .3, y, 2.2, .16, warm, 14, (.35, .06, .04))
        for i in range(7): x, y = R.choice((1.1, 3.5, 5.9)) + R.choice((-.3, .3)), R.choice((1.2, 3.0, 4.8)) + R.choice((-.62, .62)); person(x, y, R.choice([(.1, .1, .12), (.5, .48, .45), (.12, .2, .35), (.4, .1, .1)]), (.06, .06, .08), .78)
        [frame(.9 + i * 1.05, 2.5, .8, .55, (.85, .80, .65)) for i in range(6)]; S.box(.2, D - .9, 0, 2.6, D - .4, 1.1, (.28, .15, .08))
    elif k == 4:  # 휴대폰 매장
        shell((.86, .87, .88), (.70, .70, .70), (.88, .88, .88)); tiles((.74, .74, .74), (.70, .70, .70), .6)
        for y in (1.6, 3.4, 5.2): S.box(1.0, y - .35, .82, 6.0, y + .35, .88, (.62, .44, .28)); [S.box(x - .05, y - .25, 0, x + .05, y + .25, .82, (.8, .8, .8)) for x in (1.3, 5.7)]; [(M.box(1.35 + i * .48, y - .05, .90, 1.43 + i * .48, y + .03, 1.02, (.03, .03, .04)), E.box(1.355 + i * .48, y - .055, .91, 1.425 + i * .48, y - .05, 1.01, R.choice([(.3, .6, 1.4), (1.2, .5, .3), (.9, .9, 1)]))) for i in range(10)]
        E.box(.8, D - .06, 1.5, 3.2, D - .04, 2.8, (.5, 1.0, 2.2)); E.box(3.8, D - .06, 1.5, 6.2, D - .04, 2.8, (2.0, .8, .5)); [E.box(.4 + i * .8, 0.3, H - .02, .46 + i * .8, D - .3, H - .005, tuple(q * 4 for q in cool)) for i in range(9)]; person(2.2, 4.2, (.10, .20, .55), (.05, .05, .06)); person(4.6, 2.5, (.4, .4, .42), (.1, .1, .12))
    elif k == 5:  # 약국, 화장품
        shell((.82, .84, .82), (.62, .62, .60), (.86, .86, .85)); tiles((.66, .66, .64), (.62, .62, .60), .6); troffer(cool, 1.4, 3, 3, .6, .6); goods(.05, .9, .4, D - .2, .2, 2.6, 1, 1, pale); goods(W - .4, .9, W - .05, D - .2, .2, 2.6, 1, -1, pale); goods(.5, D - .4, W - .5, D - .05, 1.0, 2.7, 0, -1, pale + snack[:3]); S.box(1.2, D - 1.7, 0, 5.8, D - 1.2, 1.0, (.80, .82, .80)); S.box(1.15, D - 1.75, 1.0, 5.85, D - 1.15, 1.04, (.3, .5, .45)); person(3.2, D - .8, (.85, .85, .85), (.2, .2, .25)); goods(2.6, 1.6, 4.4, 2.0, .2, 1.3, 0, -1, pale); E.box(2.6, D - .05, 3.0, 4.4, D - .03, 3.5, (.2, 1.4, .7))
    elif k == 6:  # 빵집, 서점
        shell((.52, .38, .24), (.42, .30, .20), (.60, .56, .50)); tiles((.44, .31, .21), (.40, .28, .19), .3, True); bread = [(.55, .30, .10), (.62, .38, .15), (.45, .22, .08), (.75, .58, .35)]
        for y in (1.1, 3.0): S.box(.8, y, 0, 6.2, y + .9, .75, (.36, .22, .12)); [S.ball(1.0 + i * .24, y + .2 + j * .25, .80, .085, R.choice(bread), .6, 8) for i in range(21) for j in range(3)]; S.box(.8, y + .05, 1.15, 6.2, y + .6, 1.17, (.40, .25, .14)); [S.ball(1.0 + i * .26, y + .3, 1.22, .08, R.choice(bread), .6, 8) for i in range(20)]
        goods(.3, D - .4, 6.7, D - .05, .3, 2.9, 0, -1, [(.5, .1, .08), (.1, .2, .4), (.7, .6, .4), (.12, .3, .2), (.8, .78, .7), (.3, .2, .15)]); [pend(1.2 + i * 1.15, y, 2.5, .17, warm, 15, (.55, .45, .30)) for i in range(5) for y in (1.5, 3.4, 5.2)]; person(5.6, 4.8, (.80, .78, .74), (.1, .1, .1)); person(2.6, 2.4, (.25, .30, .20), (.15, .15, .2))
    elif k == 7:  # 미용실
        shell((.30, .31, .33), (.40, .40, .40), (.55, .55, .55), (.66, .64, .60)); tiles((.42, .42, .42), (.38, .38, .38), .6)
        for y in (1.2, 2.8, 4.4):
            for x, s in ((.05, 1), (W - .05, -1)): M.box(min(x, x + s * .03), y - .4, .9, max(x, x + s * .03), y + .4, 2.3, (.75, .78, .80)); [E.box(min(x, x + s * .05), y + q - .03, .9, max(x, x + s * .05), y + q + .03, 2.3, tuple(v * 5 for v in neu)) for q in (-.45, .45)]; S.box(min(x, x + s * .35), y - .4, .75, max(x, x + s * .35), y + .4, .80, (.3, .2, .12)); cx = x + s * 1.05; M.cyl(cx, y, 0, .45, .05, .05, (.6, .6, .6)); S.box(cx - .3, y - .3, .45, cx + .3, y + .3, .6, (.04, .04, .045)); S.box(cx + (.2 if s < 0 else -.3) * -1 - .05, y - .3, .6, cx + (.2 if s < 0 else -.3) * -1 + .05, y + .3, 1.2, (.04, .04, .045))
        person(1.9, 1.2, (.05, .05, .05), (.05, .05, .05)); person(5.2, 2.9, (.4, .1, .15), (.1, .1, .1)); [E.cyl(1.2 + i * 1.5, y, H - .05, H - .02, .1, .1, tuple(q * 7 for q in neu), 12) for i in range(4) for y in (1, 2.6, 4.2, 5.8)]; goods(1.5, D - .4, 5.5, D - .05, .4, 2.2, 0, -1, pale)
    elif k in (8, 9, 14):  # 사무실 둘, 강의실
        shell((.70, .70, .67), (.17, .18, .20), (.80, .80, .78)); tiles((.18, .19, .21), (.15, .16, .18), .5); troffer(cool if k != 9 else neu, 1.6, 2 + (k != 9), 4, .6, 1.2)
        if k == 14: S.box(1, D - .06, 1.0, 6, D - .02, 2.4, (.78, .80, .78)); [(S.box(x - .35, y - .22, .70, x + .35, y + .22, .74, (.62, .48, .32)), chair(x, y + .5 - 1.0, math.pi, (.10, .22, .40))) for x in (1.0, 2.3, 3.6, 4.9, 6.1) for y in (1.6, 3.0, 4.4)]; person(3.2, D - 1.0, (.2, .2, .35), (.08, .08, .08)); [person(R.choice((1.0, 2.3, 3.6, 4.9, 6.1)), R.choice((1.1, 2.5, 3.9)), R.choice([(.5, .5, .5), (.1, .12, .3), (.5, .15, .1)]), (.05, .05, .08), .76) for i in range(7)]
        else:
            for x in (1.3, 3.5, 5.7):
                for y in (1.3, 3.2, 5.1): S.box(x - .7, y - .35, .70, x + .7, y + .35, .74, (.66, .62, .55)); M.box(x - .28, y + .02, .95, x + .28, y + .05, 1.28, (.02, .02, .02)); E.box(x - .26, y + .012, .97, x + .26, y + .018, 1.26, R.choice([(.25, .4, .6), (.5, .5, .5), (.1, .15, .25)])); S.box(x - .7, y + .36, 0, x + .7, y + .40, 1.25, (.32, .36, .42)); [S.box(x + u, y - .2, .74, x + u + .2, y + .1, .74 + R.uniform(.02, .2), R.choice([(.8, .8, .78), (.2, .3, .5), (.5, .4, .3)])) for u in (-.65, .42)]; chair(x + R.uniform(-.2, .2), y - .65, math.pi, (.05, .05, .06)); R.random() < .5 and person(x, y - .6, R.choice([(.5, .55, .65), (.12, .12, .14), (.6, .58, .55)]), (.06, .06, .08), .78)
            goods(.1, D - .4, 3.0, D - .05, .1, 2.0, 0, -1, [(.2, .3, .5), (.75, .75, .72), (.3, .3, .3), (.5, .15, .1)]); plant(6.4, D - .6, 1.6)
    elif k == 10:  # 빈 사무실, 창고
        shell((.55, .54, .51), (.30, .30, .29), (.60, .60, .58)); troffer(cool, .9, 2, 3, .3, 1.2); [S.box(x, y, 0, x + R.uniform(.4, .8), y + R.uniform(.4, .8), R.uniform(.3, 1.5), (.45 * R.uniform(.7, 1.1), .32, .20)) for x, y in [(R.uniform(.2, 6), R.uniform(3, 6.2)) for _ in range(18)]]; M.box(3.4, 0, 0, 3.7, .3, H, (.5, .5, .48))
    elif k == 11:  # 거실
        shell((.62, .56, .46), (.36, .24, .14), (.75, .74, .70)); tiles((.38, .25, .15), (.34, .22, .13), .25, True); S.box(1.0, 4.6, .15, 4.0, 5.6, .48, (.32, .34, .36)); S.box(1.0, 5.4, .48, 4.0, 5.7, .95, (.32, .34, .36)); [S.box(1.2 + i * .9, 5.1, .5, 1.6 + i * .9, 5.35, .85, R.choice([(.6, .4, .1), (.5, .5, .48), (.15, .25, .3)])) for i in range(3)]; S.box(1.6, 3.2, .3, 3.4, 4.0, .36, (.30, .18, .10)); G.box(.8, 2.6, .004, 4.4, 5.2, .02, (.50, .46, .40)); M.box(W - .12, 2.4, 1.0, W - .05, 4.2, 2.0, (.02, .02, .02)); E.box(W - .13, 2.45, 1.05, W - .12, 4.15, 1.95, (.4, .7, 1.4)); S.box(W - .5, 2.0, 0, W - .05, 4.6, .45, (.35, .22, .13)); E.cyl(3.5, 3.5, H - .1, H - .03, .4, .4, tuple(q * 5 for q in neu), 24); E.cyl(.6, 5.8, 1.4, 1.75, .22, .14, tuple(q * 6 for q in warm), 16); M.cyl(.6, 5.8, 0, 1.4, .015, .015, (.1, .1, .1)); frame(2.5, 2.2, 1.4, .8, (.35, .45, .5)); plant(5.6, 6.2, 1.6); person(3.2, 4.8, (.5, .3, .3), (.15, .15, .2), .78)
        for x in (.12, W - .25): [S.box(x, .05 + i * .1, .1, x + .12, .12 + i * .1, 3.6, (.62, .58, .50)) for i in range(7)]
    elif k == 12:  # 침실
        shell((.45, .50, .55), (.38, .28, .19), (.74, .74, .72)); S.box(2.0, 3.6, .2, 5.0, 6.4, .55, (.78, .76, .72)); S.box(2.0, 3.6, .5, 5.0, 5.4, .64, (.25, .32, .45)); S.box(1.9, 6.4, 0, 5.1, 6.6, 1.2, (.30, .20, .12)); [S.box(x, 5.7, .55, x + 1.0, 6.3, .75, (.85, .84, .82)) for x in (2.3, 3.7)]; [(S.box(x, 6.0, 0, x + .5, 6.5, .5, (.3, .2, .12)), E.cyl(x + .25, 6.25, .75, 1.05, .16, .1, tuple(q * 9 for q in warm), 14)) for x in (1.3, 5.2)]; S.box(.05, 2.0, 0, .6, 5.0, 2.4, (.60, .55, .48)); E.cyl(3.5, 3.2, H - .1, H - .03, .3, .3, tuple(q * 2.5 for q in warm), 20); frame(3.5, 2.3, 1.2, .7, (.6, .5, .4)); [S.box(x, .05 + i * .1, .1, x + .12, .12 + i * .1, 3.6, (.40, .44, .52)) for i in range(9) for x in (.12, W - .25)]
    elif k == 13:  # 주방, 식탁
        shell((.70, .68, .62), (.50, .46, .40), (.80, .80, .78)); tiles((.52, .48, .42), (.48, .44, .38), .6); S.box(.3, D - .65, 0, 6.7, D - .05, .9, (.72, .71, .68)); S.box(.25, D - .7, .9, 6.75, D - .05, .94, (.14, .14, .14)); S.box(.3, D - .4, 1.6, 4.6, D - .05, 2.5, (.72, .71, .68)); M.box(5.2, D - .75, 0, 6.1, D - .05, 1.95, (.55, .56, .58)); M.box(2.4, D - .5, 1.5, 3.2, D - .05, 1.75, (.5, .5, .5)); S.box(2.2, 2.6, .72, 4.8, 3.6, .77, (.48, .32, .19)); [chair(2.8 + i * .7, y, a, (.62, .46, .30)) for i in range(3) for y, a in ((2.3, math.pi), (3.9, 0))]; [pend(2.8 + i * .7, 3.1, 1.95, .16, warm, 18, (.6, .58, .55)) for i in range(3)]; [S.cyl(R.uniform(.5, 5), D - .4, .94, 1.0 + R.uniform(.05, .3), .06, .05, R.choice(pale)) for i in range(14)]; E.box(.5, D - .42, 1.57, 4.4, D - .3, 1.59, tuple(q * 5 for q in neu)); person(1.6, D - 1.1, (.55, .2, .15), (.1, .12, .2))
    else:  # 헬스장
        shell((.16, .17, .18), (.10, .10, .11), (.08, .08, .08), (.55, .56, .57)); [E.box(.6 + i * 1.15, .4, H - .25, .68 + i * 1.15, D - .4, H - .22, tuple(q * 5 for q in cool)) for i in range(6)]; M.box(.5, D - .04, .5, 6.5, D - .02, 2.8, (.70, .72, .74))
        for i in range(6): x = .8 + i * 1.08; M.box(x - .35, .7, .05, x + .35, 2.3, .22, (.04, .04, .045)); [M.box(x + s * .33 - .02, .85, .2, x + s * .33 + .02, .9, 1.25, (.5, .5, .5)) for s in (-1, 1)]; M.box(x - .35, .8, 1.2, x + .35, .95, 1.5, (.03, .03, .03)); E.box(x - .15, .955, 1.28, x + .15, .96, 1.45, (.4, 1.2, 1.6)); i % 2 and person(x, 1.5, R.choice([(.6, .1, .1), (.1, .3, .6), (.8, .8, .8)]), (.05, .05, .05))
        [M.box(1 + i * 1.5, 4.5, 0, 1.1 + i * 1.5, 5.6, 2.2, (.6, .1, .05)) for i in range(4)]
    S.make('S', .55); G.make('G', .28); E.make('E', .5, 1.); M.make('M', .3, 0, .35)
def main():
    a = sys.argv; ks = [int(x) for x in a[a.index('--') + 1:]] if '--' in a and len(a) > a.index('--') + 1 else range(16)
    for k in ks:
        bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; room(k); s.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA'):
            try: pr.compute_device_type = t; pr.get_devices(); [setattr(d, 'use', True) for d in pr.devices]; s.cycles.device = 'GPU'; break
            except Exception: pass
        c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); s.collection.objects.link(o); o.location = (W / 2, -D, H / 2); o.rotation_euler = (math.pi / 2, 0, 0); c.sensor_fit = 'HORIZONTAL'; c.angle = 2 * math.atan(W / 2 / D); s.camera = o; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.10, .13, .18, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .3
        s.render.resolution_x = 1024; s.render.resolution_y = int(1024 * H / W); s.cycles.samples = 160; s.cycles.use_denoising = True; s.cycles.max_bounces = 6; s.view_settings.view_transform = 'Raw'; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.filepath = f'{OUT}/r{k}.exr'; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(f'{OUT}/r{k}.exr'); n = np.empty(im.size[0] * im.size[1] * 4, 'f4'); im.pixels.foreach_get(n); np.save(f'{OUT}/r{k}.npy', n.reshape(im.size[1], im.size[0], 4)[::-1, :, :3])
main()
