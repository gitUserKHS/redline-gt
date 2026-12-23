# 시내 교통 차량: 세단, 해치백, SUV, 승합차, 소형 화물차, 시내버스. 인스턴싱용이라 유리는 불투명 재질을 쓴다
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from cars import *
from lod import simplify
REN = dict(plate='civplate', paint='civpaint', glass='civglass', glass_dark='civglass', led_head='civhead', led_drl='civhead', led_tail='civtail', lens=None, lens_red=None, lamp_in='lamp_in', paint_dark='trim', carbon='trim', interior=None, exhaust='chrome', **{k: None for k in ('seat', 'seat_red', 'suit', 'helmet', 'visor', 'screen', 'alu')})
VC = dict(underbody=(.012, .012, .013), trim=(.018, .018, .019), lamp_in=(.10, .10, .11), chrome=(.45, .45, .46), grille=(.012, .012, .013), civplate=(.72, .72, .70), tire=(.025, .025, .026), rim=(.30, .30, .32), disc=(.2, .2, .2), civglass=(.010, .012, .014), civred=(.10, .006, .005), civwhite=(.66, .67, .68), civtaxi=(.75, .62, .10), civsign=(.5, .25, .02))
def plate_uv(P): # 번호판 앞면: u, v 를 0..1 로
    uv = np.zeros((len(P), 2)); 
    for s in (-1, 1): k = P[:, 2] * s > 0; uv[k] = np.stack([.5 - s * P[k, 0] / .52, .5 - (P[k, 1] - (P[k, 1].min() + P[k, 1].max()) / 2) / .112], 1) if k.any() else 0
    return uv
def finish(m, name, lods=(30000, 7500, 1700, 300)): # 재질 이름을 바꾸고 LOD 를 만들어 저장. 2단계부터는 어두운 부품을 정점 색으로 합친다
    q = {}
    for k, v in m.parts.items():
        r = REN.get(k, k)
        if r: q.setdefault(r, []).extend(v)
    W = {}
    for k, v in q.items(): j = join(v); N = j.N / np.maximum(np.linalg.norm(j.N, axis=1, keepdims=True), 1e-20); W[k] = (j.P, N, rmsh.orient(j.P, N, j.I), j.uv)
    wheel = Model(); D = m.wheels
    for l, tg in enumerate(lods):
        src = {k: v[:3] for k, v in W.items()}
        if l == 3: src = {k: v for k, v in src.items() if k in ('civpaint', 'civglass', 'civwhite', 'civhead', 'civtail', 'civred', 'underbody')}
        o = simplify(src, tg, bw=[6, 3, 1.2, .4][l]); R = {}
        if l: # 바퀴를 몸체에 붙인다 (0단계는 따로 돈다)
            for (x, y, z, R_, wd) in D:
                for mat, a in civ_wheel(True if l < 3 else 2).parts.items():
                    for g in a: k = R_ / .335; P = g.P * [wd, k, k]; N = g.N; s = 1 if x > 0 else -1; P = P * [s, 1, 1] + [x, y, z]; N = N * [s, 1, 1]; R.setdefault(mat, []).append((P, N, rmsh.orient(P, N, g.I)))
        for k, v in R.items(): a = [v_ for v_ in v] + ([o[k]] if k in o else []); c = np.cumsum([0] + [len(x[0]) for x in a]); o[k] = (np.concatenate([x[0] for x in a]), np.concatenate([x[1] for x in a]), np.concatenate([x[2] + c[i] for i, x in enumerate(a)]))
        out = {}; col = {}
        for k, (P, N, I) in o.items():
            uv = plate_uv(P) if k == 'civplate' else np.tile([.05, 0.], (len(P), 1)) if k == 'civpaint' else np.zeros((len(P), 2))
            if k == 'civpaint' and l < 2 and getattr(m, 'grooves', None): g = groove_uv(Mesh(P, N, I), m.grooves, .09 if l == 0 else .16); P, N, uv = g.P, g.N, g.uv; I = rmsh.orient(P, N, g.I)
            if k == 'tire': uv = np.stack([P[:, 2] * 0, P[:, 0] * 0 + .02], 1)
            if l >= 2 and k in VC: out.setdefault('civmix', []).append((P, N, uv, np.tile(VC[k] + (1.,), (len(P), 1)), I))
            else: out.setdefault(k, []).append((P, N, uv, np.ones((len(P), 4)), I))
        L = []
        for k, a in out.items(): c = np.cumsum([0] + [len(x[0]) for x in a]); L.append((name + '_' + k, k, *[np.concatenate([x[i] for x in a]) for i in range(4)], np.concatenate([x[4] + c[i] for i, x in enumerate(a)])))
        rmsh.write(f'{OUT}/{name}_{l}.rmsh', L); print(name, l, 'tris', sum(len(x[-1]) for x in L), 'parts', len(L))
def civ_wheel(lo):
    m = Model(); w, R, rim = .225, .335, .225; h = w / 2; s = {False: 40, True: 14, 2: 8}[lo]
    if lo == 2: m.add('tire', lathe([(-h, R), (h, R), (h, R), (h, 1e-4)], s, 'x'), False); return m
    p = [(-h * .8, rim - .004), (-h * 1.0, rim + .02), (-h * 1.03, rim + .06), (-h * .95, R - .014), (-h * .8, R - .002), (h * .8, R - .002), (h * .95, R - .014), (h * 1.03, rim + .06), (h * 1.0, rim + .02), (h * .8, rim - .004)]; T = lathe(p, s, 'x'); T.uv = T.uv * [1, 0] + [0, .5]; m.add('tire', T, False); f = h * .72
    if lo: m.add('rim', lathe([(f + .02, rim), (f - .02, rim * .75), (f, .05), (f + .01, 1e-4)], s, 'x'), False); return m
    b = lathe([(h * .80, rim + .001), (h * .86, rim - .004), (h * .7, rim - .018), (-h * .7, rim - .02)], s, 'x'); m.add('rim', b, False); m.add('trim', lathe([(-.02, rim - .02), (-.02, 1e-4)], s, 'x'), False); m.add('disc', lathe([(.0, .15), (.0, .05)], 24, 'x'), False)
    for i in range(5):
        a = i * 2 * np.pi / 5
        for o in (-.13, .13):
            t = np.linspace(0, 1, 5); r = .045 + (rim - .055) * t; P = []; I = []
            for q in range(5): rad = np.array([0, np.cos(a + o * (.6 + .4 * t[q])), np.sin(a + o * (.6 + .4 * t[q]))]); tn = np.array([0, -rad[2], rad[1]]); ww = .020 + .004 * t[q]; x = f - .012 * (1 - t[q]); P += [rad * r[q] - tn * ww + [x - .02, 0, 0], rad * r[q] - tn * ww * .8 + [x, 0, 0], rad * r[q] + tn * ww * .8 + [x, 0, 0], rad * r[q] + tn * ww + [x - .02, 0, 0]]
            for q in range(4):
                for k in range(3): u = q * 4 + k; I += [[u, u + 1, u + 5], [u, u + 5, u + 4]]
            P = np.array(P); N = np.tile([1., 0, 0], (len(P), 1)); m.add('rim', Mesh(P, N, I).renormal(), False)
    m.add('rim', lathe([(f - .03, .062), (f - .004, .058), (f, .045), (f + .004, .03), (f + .004, 1e-4)], 20, 'x'), False); return m
def put_wheels(m, zf, zr, tr, R, wscale=1): m.wheels = [(x * tr, R, z, R, wscale) for z in (zf, zr) for x in (-1, 1)]
def car(name, d, lvl): # cars.make 를 빌려 쓰되 실내는 만들지 않는다
    d['late'] = True; keep = Model.write; got = []
    Model.write = lambda s, path, prefix='body': got.append(s); make(name, d, lvl, lvl < 3); Model.write = keep; m = got[0]
    put_wheels(m, d['zf'], d['zr'], d['tr'], d['wr'])
    return m

def base(L0, L1, zf, zr, W, hood, belt, deck, st, dlo, **k): # 공통 뼈대: L0 앞끝, L1 뒤끝, W 반폭
    a, b = L0, L1; zs = [a, a - .12, a - .34, (a + zf) / 2 - .02, zf, zf - .34, zf - .64, .30 * zf, -.10, (zr + .10) * .42 - .1, zr + .38, zr, zr - (zr - b) * .34, zr - (zr - b) * .64, b + .13, b]; zs = sorted(set(round(z, 4) for z in zs), reverse=True)
    d = dict(wr=k.get('wr', .335), zf=zf, zr=zr, archF=k.get('arch', .372), archR=k.get('arch', .372), ybot=k.get('ybot', .20), zs=zs, tr=W - .125, flare=.006)
    wf = lambda e0, mid, e1: {a: W * e0, a - .36: W * (mid - .025), zf: W * mid, 0: W * mid, zr: W * mid, b + .4: W * (mid - .02), b: W * e1}
    d['x'] = {1: {a: .28, 0: .30, b: .28}, 2: {a: .52, 0: .57, b: .54}, 3: {a: W * .77, zf: W * .83, 0: W * .855, zr: W * .86, b: W * .79}, 4: wf(.875, .962, .89), 5: wf(.915, .998, .925), 6: wf(.925, .995, .93), 7: wf(.87, .945, .86)}
    h0, h1, h2 = hood; b0, b1 = belt; d0, d1 = deck; f7 = d['ybot'] + .005
    d['y'] = {0: {a: h0, a - .12: h0 + .06, a - .36: h0 + (h1 - h0) * .62, zf: h1, zf - .5: h2, 0: b0 + .035, zr + .4: b1 + .035, zr - .2: d0, b + .15: d1 + .005, b: d1 - .025}}
    d['y'][1] = {z: y - .002 for z, y in d['y'][0].items()}; d['y'][2] = {z: y - .008 for z, y in d['y'][0].items()}; d['y'][3] = {z: y - .026 for z, y in d['y'][0].items()}
    d['y'][4] = {a: h0 - .06, a - .36: h0 + (h1 - h0) * .62 - .075, zf: h1 - .075, zf - .5: b0 - .055, 0: b0 - .045, zr + .4: b1 - .045, zr - .2: d0 - .085, b: d1 - .11}; m5 = .62; d['y'][5] = {z: f7 + (y - f7) * .70 for z, y in d['y'][4].items()}; d['y'][6] = {z: f7 + (y - f7) * .33 for z, y in d['y'][4].items()}; d['y'][7] = {a: f7 + .02, zf: f7, zr: f7 + .01, b: f7 + .10}
    s = k.get('bow', 1.); d['bowF'] = {0: 0, W * .31: .010 * s, W * .59: .042 * s, W * .80: .105 * s, W * .92: .19 * s, W: .29 * s}; d['bowR'] = {0: 0, W * .55: .02, W * .8: .055, W * .93: .115, W: .20}; d['fadeF'] = (zf - .1, a); d['fadeR'] = (zr - .1, b)
    d['front'] = dict(y=[h0, h0 - .16, h0 - .34, d['ybot']], z=[a, a + .035, a + .045, a + .01]); d['rear'] = dict(y=[d1 - .025, d1 - .24, d1 - .50, d['ybot'] + .11], z=[b, b - .015, b - .045, b + .03]); d['creaseR'] = 1.2; d['crease'] = {4: .55, 5: .25}
    zc = [q[0] for q in st]; n = len(st); c0, c1 = zc[0], zc[-1]; top = max(q[1] for q in st); rw = k.get('roofw', .655) * W / .92
    f = lambda z: np.interp(-z, [-c0, -(c0 - .55), -(c0 - .95), -(c0 - 1.3), -(c1 + .6), -c1], [.76 * W, .715 * W, rw + .02, rw, rw - .012, k.get('taper', .60) * W]); d['cab'] = dict(st=st, z0=c0 - .24, z1=c1 + .24, xr={z: float(f(z)) for z in zc}, xb={c0: W * .865, c0 - .5: W * .873, 0: W * .878, zr + .2: W * k.get('xbr', .87), c1: W * k.get('xbe', .72)}, yb={c0: b0 + .005, 0: b0 + .008, zr + .3: b1 + .008, c1: min(d0, st[-1][1]) - .03}, drop={c0: .012, c0 - .5: .03, 0: .042, zr: .046, c1: .03}, bow={c0: .26, c0 - .5: .20, c0 - .9: .12, c0 - 1.2: .04, c0 - 1.5: 0, c1 + .9: -.02, c1 + .4: -.08, c1: k.get('bowe', -.14)}, bulge=.022, cr=.7)
    j0, j1 = k['jw']; r0, r1 = k['jr']
    def ws(M): r, j = M.uv[:, 0], M.uv[:, 1]; return np.maximum.reduce([(r - 1.88) * .29, (j - j1) * .3, (j0 - j) * .2])
    def rwf(M): r, j = M.uv[:, 0], M.uv[:, 1]; return np.maximum.reduce([(r - 1.80) * .27, (j - r1) * .32, (r0 - j) * .34])
    def sw(poly): return lambda M: (lambda f: np.where((M.N[:, 0] > .3) & (M.uv[:, 0] > 2.03), np.maximum(f, (2.08 - M.uv[:, 0]) * .1), np.abs(f) + .01))(sd_poly(M.P[:, 2], M.P[:, 1], poly, .022))
    d['wins'] = [dict(f=ws, frit=.03), dict(f=rwf, frit=.03)] + [dict(f=sw(p), frit=.018) for p in dlo]; d['seaty'] = .3; d['seatz'] = 0
    return d
def lamps(a, h0, W, kind): # 앞뒤 램프와 그릴
    x = W / .92
    if kind == 0: head = [(.50, h0 - .115), (.66, h0 - .070), (.82, h0 - .020), (.86, h0 - .055), (.84, h0 - .135), (.70, h0 - .175), (.52, h0 - .185)]; gr = [(-.2, h0 - .095), (.44, h0 - .105), (.42, h0 - .20), (.34, h0 - .30), (-.2, h0 - .315)]
    elif kind == 1: head = [(.52, h0 - .055), (.70, h0 - .030), (.84, h0 - .015), (.865, h0 - .10), (.82, h0 - .185), (.62, h0 - .195), (.53, h0 - .15)]; gr = [(-.2, h0 - .10), (.49, h0 - .10), (.47, h0 - .175), (-.2, h0 - .175)]
    else: head = [(.56, h0 - .035), (.72, h0 - .02), (.84, h0 - .01), (.86, h0 - .07), (.82, h0 - .11), (.58, h0 - .115)]; gr = [(-.2, h0 - .06), (.52, h0 - .06), (.56, h0 - .16), (.46, h0 - .34), (-.2, h0 - .36)]
    head = [(q[0] * x, q[1]) for q in head]; gr = [(q[0] * x, q[1]) for q in gr]; cy = sum(q[1] for q in head) / len(head); drl = lambda u, v: np.maximum(np.abs(sd_poly(u, v, head, .01) + .016) - .006, v * 0 - 1); core = lambda u, v: np.minimum(np.hypot(u - .64 * x, v - cy + .005) - .032, np.hypot(u - .74 * x, v - cy - .014) - .030)
    return head, gr, b_lamp([('led_drl', drl, .02), ('led_head', core, .025)], None, .045)
def common(d, a, b, h0, d1, W, kind, tailp, plate_y, hatch=False, extra=None, grd=(.03, .10, 'slat', .042)):
    head, gr, lf = lamps(a, h0, W, kind); led = lambda u, v: sd_poly(u, v, tailp, .012) + .016
    d['holes'] = [dict(proj=front(.05, a - .75), poly=head, r=.014, rim=.004, build=lf), dict(proj=front(.1), poly=gr, r=.02, rim=.008, rimmat='chrome', build=b_grille(*grd)), dict(proj=front(.05), poly=[(-.2, h0 - .40), (.60 * W, h0 - .40), (.66 * W, h0 - .47), (.60 * W, h0 - .53), (-.2, h0 - .53)], r=.02, rim=.004, build=b_grille(.05, .10, 'none')), dict(proj=rear(.05), poly=tailp, r=.012, rim=.003, build=b_lamp([('led_tail', led, .01)], None, .018, (-.05, 0, 1), 'lens_red', 'civred'))]
    zf, zr = d['zf'], d['zr']; yb = d['ybot']; b0 = d['y'][4][0]; w = W * .80; z0 = zf - .52; zm = d.get('zm', -.28); door = lambda p, q: [(p, b0 + .2), (p + .02, b0 - .1), (p - .01, yb + .14), (p - .05, yb + .07), (q + .02, yb + .07), (q, yb + .2), (q, b0 + .2)]
    d['grooves'] = [g_side(door(z0, zm), .03), g_side([(zm - .012, b0 + .2), (zm - .012, yb + .07), (zr + .46, yb + .07), (zr + .36, yb + .28), (zr + .20, b0 - .12), (zr + .16, b0 + .2)], .03), g_top([(-w, zf - .55), (-w, a - .5), (-w * .85, a - .22), (0, a - .13), (w * .85, a - .22), (w, a - .5), (w, zf - .55)]), g_sline([(a, yb + .22), (zf + .42, yb + .20)], .1), g_sline([(zr - .42, yb + .34), (b, yb + .37)], .1)]
    if not hatch: d['grooves'].append(g_top([(-w * .92, zr + .1), (-w * .92, b + .16), (0, b + .06), (w * .92, b + .16), (w * .92, zr + .1)]))
    def ex(m, d, lo, CAB):
        zb = d['cab']['st'][0][0]; mirror_part(m, (W * .86, b0 + .02, zb - .47), (W * 1.09, b0 + .085, zb - .52), (.10, .068, .07)); m.add('plate', rbox((0, plate_y, b - .035), (.26, .055, .012), .006), False); m.add('plate', rbox((0, h0 - .37, a + .052), (.26, .055, .010), .006), False); m.add('underbody', rbox((0, yb - .0, 0), (W * .72, .07, (a - b) * .43), .04), False)
        for z in (zm + .12, zr + .42): m.add('civpaint', rbox((W * .985, b0 - .115, z), (.014, .014, .085), .010, 2))
        m.add('trim', rbox((W * .955, yb + .035, (zf + zr) / 2), (.018, .035, (zf - zr) / 2 - .42), .015, 2)); m.add('trim', rbox((0, yb + .065, b - .015), (W * .74, .06, .03), .025, 2), False)
        if extra: extra(m)
    d['extra'] = ex; return d

def sedan(taxi=False):
    a, b, W = 2.36, -2.44, .925; st = [(1.12, .955), (.92, 1.060), (.57, 1.235), (.22, 1.375), (-.10, 1.440), (-.48, 1.462), (-.88, 1.442), (-1.24, 1.365), (-1.60, 1.235), (-1.90, 1.115), (-2.06, 1.045)]; d = base(a, b, 1.42, -1.41, W, (.735, .935, .99), (.965, 1.0), (1.05, 1.06), st, [[(.74, 1.00), (.45, 1.125), (.12, 1.265), (-.12, 1.330), (-.30, 1.350), (-.30, 1.008), (.1, 1.0)], [(-.39, 1.355), (-.80, 1.342), (-1.12, 1.285), (-1.40, 1.185), (-1.62, 1.075), (-1.3, 1.045), (-.39, 1.012)]], jw=(.55, 3.75), jr=(6.35, 9.0))
    t = [(.36, 1.005), (.62, 1.000), (.84, .985), (.87, .93), (.85, .865), (.62, .875), (.40, .89)]; sg = (lambda m: (m.add('civtaxi', rbox((0, 1.535, -.42), (.27, .07, .085), .03), False))) if taxi else None; return common(d, a, b, .735, 1.06, W, 0, t, .80, extra=sg)
def hatch():
    a, b, W = 2.02, -2.02, .89; st = [(1.04, .985), (.86, 1.090), (.55, 1.265), (.24, 1.405), (-.06, 1.475), (-.45, 1.500), (-.88, 1.492), (-1.28, 1.465), (-1.62, 1.405), (-1.84, 1.215), (-1.97, 1.030)]; d = base(a, b, 1.28, -1.28, W, (.77, .955, 1.01), (.985, 1.02), (1.03, 1.03), st, [[(.68, 1.02), (.42, 1.150), (.14, 1.290), (-.10, 1.360), (-.26, 1.378), (-.26, 1.028), (.1, 1.02)], [(-.35, 1.385), (-.85, 1.385), (-1.22, 1.355), (-1.46, 1.255), (-1.50, 1.115), (-1.3, 1.07), (-.35, 1.032)]], jw=(.55, 3.7), jr=(8.2, 9.55), taper=.70, xbe=.84, xbr=.89, bowe=-.05); d['zm'] = -.24
    t = [(.60, 1.005), (.82, .995), (.855, .93), (.83, .80), (.68, .78), (.60, .85)]; return common(d, a, b, .77, 1.03, W, 1, t, .72, True)
def suv():
    a, b, W = 2.32, -2.36, .955; st = [(1.16, 1.105), (.98, 1.205), (.66, 1.385), (.36, 1.545), (.06, 1.635), (-.40, 1.668), (-.95, 1.665), (-1.45, 1.640), (-1.90, 1.585), (-2.14, 1.360), (-2.28, 1.150)]; d = base(a, b, 1.40, -1.40, W, (.90, 1.075, 1.125), (1.10, 1.13), (1.14, 1.14), st, [[(.80, 1.14), (.54, 1.275), (.26, 1.420), (.02, 1.505), (-.20, 1.530), (-.20, 1.150), (.2, 1.14)], [(-.29, 1.538), (-.75, 1.540), (-1.08, 1.530), (-1.08, 1.165), (-.29, 1.152)], [(-1.16, 1.526), (-1.55, 1.505), (-1.80, 1.440), (-1.84, 1.26), (-1.72, 1.185), (-1.16, 1.168)]], jw=(.55, 3.7), jr=(8.25, 9.55), wr=.365, arch=.412, ybot=.27, taper=.72, xbe=.86, xbr=.90, bowe=-.05, bow=.8); d['zm'] = -.20
    t = [(.54, 1.115), (.84, 1.105), (.885, 1.05), (.875, .90), (.79, .89), (.77, 1.02), (.54, 1.04)]; rail = lambda m: m.add('chrome', tube(spline(np.array([[.60, 1.60, .10], [.605, 1.675, .0], [.60, 1.700, -.9], [.59, 1.665, -1.75], [.585, 1.60, -1.85]]), n=4), .016, 6)); return common(d, a, b, .90, 1.14, W, 2, t, .86, True, rail, (.03, .10, 'vslat', .06))
def van():
    a, b, W = 2.50, -2.62, .985; st = [(1.95, 1.075), (1.74, 1.215), (1.36, 1.470), (1.00, 1.700), (.66, 1.840), (.10, 1.920), (-.80, 1.940), (-1.60, 1.930), (-2.30, 1.885), (-2.50, 1.560), (-2.58, 1.150)]; d = base(a, b, 1.62, -1.58, W, (.84, 1.02, 1.09), (1.09, 1.10), (1.11, 1.11), st, [[(1.42, 1.17), (1.12, 1.385), (.84, 1.570), (.66, 1.66), (.52, 1.70), (.52, 1.13), (1.2, 1.12)], [(.43, 1.715), (-.75, 1.750), (-.75, 1.13), (.43, 1.13)], [(-.84, 1.750), (-1.9, 1.735), (-2.16, 1.69), (-2.22, 1.25), (-2.1, 1.14), (-.84, 1.13)]], jw=(.5, 3.75), jr=(8.25, 9.45), wr=.345, arch=.39, ybot=.21, roofw=.80, taper=.80, xbe=.90, xbr=.90, bowe=-.03, bow=.75); d['zm'] = .47
    t = [(.80, 1.42), (.93, 1.41), (.935, 1.05), (.90, .84), (.80, .85)]; return common(d, a, b, .84, 1.11, W, 2, t, .74, True, None, (.03, .10, 'slat', .05))

def shell(c, h, r, seg, fn=None): # 잘게 나눈 둥근 상자
    m = rbox(c, h, r, 3).refine(lambda M: np.zeros(len(M.P)), seg, 5)
    if fn: m.P = fn(m.P.copy()); m.renormal()
    return m
def holes(m, S, L): # L: (투영 a,b / 유효 / 다각형 / 재질 / 깊이 / 방향)
    for ax, sg, poly, mat, dep, r in L:
        i = {0: (2, 1), 2: (0, 1)}[ax]; ok = S.N[:, ax] * sg > .35
        def f(M): v = sd_poly(M.P[:, i[0]], M.P[:, i[1]], poly, r); return np.where(M.N[:, ax] * sg > .35, v, np.abs(v) + .02)
        S = S.refine(f, .10, 3); I, S, seg = S.cut(f(S)); D = np.zeros(3); D[ax] = -sg; m.add('trim', wall(seg, D, dep + .004), False); m.add(mat, I.moved(D * dep), False)
    return S
def arches(m, S, zs, R, y, W):
    for z in zs:
        for s in (-1, 1):
            def f(M): return np.where((M.P[:, 0] * s > 0) & (np.abs(M.N[:, 1]) < 1.1), np.maximum(np.hypot(M.P[:, 2] - z, M.P[:, 1] - y) - R, .35 * W - M.P[:, 0] * s), 9.)
            S = S.refine(f, .10, 3); _, S, seg = S.cut(f(S)); q = lathe([(.0, R + .01), (.36, R + .01)], 18, 'x', (-.2, np.pi + .2)); P = q.P.copy(); q.P = np.stack([s * (W - .37 + P[:, 0]), y + P[:, 2], z + P[:, 1]], 1); n = q.N; q.N = -np.stack([n[:, 0] * 0, n[:, 2], n[:, 1]], 1); m.add('underbody', q, False)
    return S
def bus(seg=.45):
    m = Model(); L, W, H = 5.45, 1.245, 3.15; y0 = .32; S = shell((0, (H + y0) / 2, 0), (W, (H - y0) / 2, L), .16, seg, lambda P: P - np.stack([P[:, 0] * 0, P[:, 0] * 0, np.where(P[:, 2] > L - .3, .10 * ((P[:, 1] - 1.0) / 2).clip(0) ** 2 + .16 * (np.abs(P[:, 0]) / W) ** 3, 0)], 1)); zf, zr = 2.75, -2.65
    Ls = [(2, 1, [(-1.12, 1.18), (1.12, 1.18), (1.10, 2.62), (-1.10, 2.62)], 'civglass', .012, .06), (2, 1, [(-.98, 2.74), (.98, 2.74), (.96, 3.0), (-.96, 3.0)], 'civsign', .015, .03), (2, -1, [(-.95, 1.75), (.95, 1.75), (.92, 2.75), (-.92, 2.75)], 'civglass', .012, .06)]
    for s in (-1, 1): Ls += [(2, 1, [(s * .62, .72), (s * 1.08, .72), (s * 1.08, .92), (s * .66, .92)], 'civhead', .02, .03), (2, -1, [(s * .98, .80), (s * 1.12, .80), (s * 1.12, 1.45), (s * .98, 1.45)], 'civtail', .015, .02)]
    for z0, z1 in ((3.05, 4.05), (1.45, 2.92), (-.15, 1.32), (-1.70, -.28), (-3.2, -1.83), (-4.75, -3.33)): Ls.append((0, -1, [(z0, 1.28), (z1, 1.28), (z1, 2.62), (z0, 2.62)], 'civglass', .012, .05))
    for z0, z1 in ((1.75, 2.92), (.52, 1.62), (-3.2, -1.9), (-4.75, -3.33)): Ls.append((0, 1, [(z0, 1.28), (z1, 1.28), (z1, 2.62), (z0, 2.62)], 'civglass', .012, .05))
    for z0, z1 in ((3.72, 4.92), (-1.62, .28)): Ls.append((0, 1, [(z0, .42), (z1, .42), (z1, 2.66), (z0, 2.66)], 'civglass', .02, .04))
    S = arches(m, S, (zf, zr), .56, .47, W); S = holes(m, S, Ls); _, lo, _ = S.cut(S.P[:, 1] - .80); I, up, _ = S.cut(S.P[:, 1] - .80); m.add('trim', I.sub(np.ones(len(I.I), bool)), False) if False else m.add('civpaint', S, False); m.add('civwhite', rbox((0, H + .10, -.6), (.85, .11, 1.5), .08), False); m.add('civwhite', rbox((0, H + .08, 2.6), (.7, .08, .8), .06), False); m.add('underbody', rbox((0, .36, 0), (W * .9, .14, L * .93), .05), False); m.add('trim', rbox((0, .46, L - .02), (W * .9, .13, .06), .05), False); m.add('trim', rbox((0, .46, -L + .01), (W * .93, .13, .05), .05), False); m.add('plate', rbox((0, .55, -L - .05), (.26, .06, .01), .005), False)
    for s in (-1, 1): m.add('trim', tube(np.array([[s * 1.12, 2.7, L - .1], [s * 1.3, 2.68, L + .22], [s * 1.32, 2.3, L + .26]]), .022, 6), False); m.add('trim', rbox((s * 1.32, 2.12, L + .25), (.11, .20, .05), .04), False)
    put_wheels(m, zf, zr, W - .16, .47, 1.25)
    return m
def truck(seg=.30):
    m = Model(); W = .87; H = 1.97; zf, zr = 1.55, -1.05
    def cab(P): t = ((P[:, 1] - 1.0) / .95).clip(0, 1); f = P[:, 2] > 1.5; P[:, 2] -= np.where(f, .52 * t ** 1.25 + .08 * (np.abs(P[:, 0]) / W) ** 3, 0); P[:, 0] *= 1 - .09 * t; return P
    S = shell((0, (H + .30) / 2, 1.62), (W, (H - .30) / 2, .80), .10, seg, cab); S = arches(m, S, (zf,), .37, .32, W); Ls = [(2, 1, [(-.76, 1.12), (.76, 1.12), (.70, 1.80), (-.70, 1.80)], 'civglass', .010, .05), (2, 1, [(-.42, .74), (.42, .74), (.42, .90), (-.42, .90)], 'trim', .015, .02)]
    for s in (-1, 1): Ls += [(2, 1, [(s * .50, .70), (s * .80, .72), (s * .81, .92), (s * .52, .92)], 'civhead', .02, .03), (0, s, [(1.98, 1.14), (1.62, 1.75), (1.12, 1.75), (1.12, 1.12)], 'civglass', .010, .04)]
    S = holes(m, S, Ls); m.add('civpaint', S, False); B = shell((0, 1.53, -.95), (.93, .86, 1.66), .03, .6); m.add('civwhite', B, False); [m.add('trim', rbox((s * .925, y, -.95), (.012, .02, 1.66), .008, 2), False) for s in (-1, 1) for y in (.70, 2.37)]; m.add('trim', rbox((0, 1.53, -2.615), (.008, .84, .008), .004, 2), False); [m.add('chrome', rbox((s * .35, 1.5, -2.63), (.012, .80, .012), .008, 2), False) for s in (-1, 1)]
    m.add('underbody', rbox((0, .50, -.5), (.42, .10, 2.05), .03), False); m.add('underbody', rbox((0, .36, 1.6), (.72, .10, .7), .03), False); [m.add('civtail', rbox((s * .70, .52, -2.62), (.14, .055, .02), .012, 2), False) for s in (-1, 1)]; m.add('trim', rbox((0, .52, -2.58), (.88, .075, .04), .02, 2), False); m.add('plate', rbox((0, .53, -2.63), (.24, .05, .01), .005), False); m.add('trim', rbox((0, .42, 2.44), (.80, .11, .06), .04, 2), False); m.add('plate', rbox((0, .47, 2.505), (.24, .05, .01), .005), False)
    for s in (-1, 1): m.add('trim', rbox((s * 1.0, 1.28, 2.02), (.07, .14, .035), .03, 2), False); m.add('trim', tube(np.array([[s * .82, 1.12, 2.02], [s * .98, 1.16, 2.02]]), .014, 5), False)
    put_wheels(m, zf, zr, W - .13, .32)
    return m

if __name__ == '__main__':
    import subprocess; J = ['sedan', 'taxi', 'hatch', 'suv', 'van', 'bus', 'truck', 'wheel']; sel = sys.argv[1:] or J
    if len(sel) > 1: ps = [subprocess.Popen([sys.executable, __file__, n]) for n in sel]; sys.exit(max(p.wait() for p in ps))
    n = sel[0]
    if n == 'wheel':
        m = civ_wheel(False); L = []
        for k, v in m.parts.items(): j = join(v); N = j.N / np.maximum(np.linalg.norm(j.N, axis=1, keepdims=True), 1e-20); L.append(('w_' + k, k, j.P, N, j.uv, np.ones((len(j.P), 4)), rmsh.orient(j.P, N, j.I)))
        rmsh.write(f'{OUT}/civ_wheel.rmsh', L)
    elif n in ('bus', 'truck'): finish(globals()[n](), 'civ_' + n, (26000, 7000, 1500, 240))
    else: finish(car(n, sedan(True) if n == 'taxi' else globals()[n](), 3), 'civ_' + n)
