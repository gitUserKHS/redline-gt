# 건물 외벽 재질 10종 + 때 자국 지도. 색은 평균 0.5 로 맞춰 셰이더에서 건물색을 곱한다 (줄눈은 높이로 구분). python tools/tex/walls.py [이름]
import numpy as np, sys, os
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from post import save, u8, OUT
from procedural import grid, pn, worley, nrm, aof
from PIL import Image
N = 1024
def G(h, s): return nd.gaussian_filter(h, s, mode='wrap')
def norm(c): m = c.reshape(-1, 3).mean(0); return np.clip(c / m.mean() * .5, .01, 1)
def cells(nx, ny, off, warp=0, seed=1):  # 엇갈려 쌓은 칸: 칸 번호, 칸 안 좌표(0~1)
    x, y = grid(N)
    if warp: x = (x + warp * pn(x, y, 9, 9, seed, 5)) % 1; y = (y + warp * pn(x, y, 9, 9, seed + 1, 5)) % 1
    r = np.floor(y * ny).astype(int) % ny; X = x * nx + (r % 2) * off; i = np.floor(X).astype(int) % nx; return i, r, X % 1, (y * ny) % 1
def pick(i, r, nx, ny, seed, k=1): return np.random.default_rng(seed).random((ny, nx, k)).astype('f4')[r, i]
def bricks(name, T, nx, ny, off, gap, seed, cols, var, rough, chip, warp, glossy=False):
    i, r, u, v = cells(nx, ny, off, warp, seed); bw, bh = T / nx, T / ny; x, y = grid(N); fine = pn(x, y, 60, 60, seed + 3, 5, .62); mid = pn(x, y, 12, 12, seed + 4, 6, .6)
    d = np.minimum(np.minimum(u, 1 - u) * bw, np.minimum(v, 1 - v) * bh) + chip * np.clip(pn(x, y, 40, 40, seed + 5, 5, .6) - .1, -.3, 1); e = np.clip((d - gap) / (gap * .9), 0, 1); e = e * e * (3 - 2 * e); q = pick(i, r, nx, ny, seed + 6, 4); lift = (q[..., 0] - .5)
    tilt = (q[..., 1] - .5) * (u - .5) + (q[..., 2] - .5) * (v - .5); body = .0012 * lift * var + .0016 * tilt * var + (.0009 if not glossy else .00012) * fine + .0006 * mid; f1, f2, w = worley(N, 1400, seed + 7); pit = np.clip(1 - f1 / (.004 * (.3 + pick(w % nx, w % ny, nx, ny, seed + 8)[..., 0])), 0, 1) * (0 if glossy else 1)
    h = e * (gap * .75 + body) - pit * .0012 * e + (1 - e) * .0007 * fine; col = np.array(cols, 'f4'); c = col[(q[..., 3] * len(col)).astype(int) % len(col)]; c = c * (1 + var * .30 * lift + .16 * mid + .14 * fine - .35 * pit)[..., None]; burn = np.clip(q[..., 1] * 4 - 3.2, 0, 1) * var; c *= (1 - .45 * burn)[..., None]
    m = np.array([.46, .44, .41]) * (1 + .22 * fine + .20 * mid)[..., None]; a = aof(h, T, (3, 9, 23), 9.); c = norm(c) * e[..., None] + m * .82 * (1 - e[..., None]); c *= (.55 + .45 * a[..., None]); hh = np.clip(e * .85 + .1 * (fine + .5), 0, 1); save(name, np.clip(c, .01, 1), nrm(G(h, .6), T), hh, np.clip(np.where(e > .5, rough + .10 * fine + .06 * lift, .93), .08, 1), a)
def brickA(): bricks('wbrickA', 1.8, 8, 24, .5, .0055, 11, [(.52, .5, .48), (.58, .5, .45), (.45, .43, .42), (.6, .55, .5), (.5, .46, .42)], .8, .84, .002, .0008)
def brickB(): bricks('wbrickB', 1.8, 8, 24, .5, .0065, 31, [(.62, .5, .42), (.40, .36, .34), (.7, .6, .5), (.52, .42, .36), (.30, .28, .28), (.6, .5, .46)], 1.5, .90, .006, .0022)
def tile(): bricks('wtile', 1.6, 16, 32, 0, .0030, 51, [(.52, .5, .48), (.55, .53, .5), (.47, .46, .45)], .45, .38, .0004, .0002, True)
def stone():
    T = 2.4; i, r, u, v = cells(2, 4, .5); x, y = grid(N); d = np.minimum(np.minimum(u, 1 - u) * T / 2, np.minimum(v, 1 - v) * T / 4); e = np.clip((d - .004) / .008, 0, 1); q = pick(i, r, 2, 4, 5, 4); f1, f2, w = worley(N, 5200, 6); pit = np.clip(1 - f1 / (.0045 * np.random.default_rng(7).uniform(0, 1.3, 5200)[w]), 0, 1); st = pn(x, y, 3, 14, 8, 7, .6); fine = pn(x, y, 70, 70, 9, 4, .6); mid = pn(x, y, 7, 7, 10, 7, .58)
    h = e * (.006 + .0025 * (q[..., 0] - .5)) + .0012 * mid + .0004 * fine - .0022 * pit; c = np.array([.53, .50, .46]) * (1 + .13 * st + .15 * mid + .10 * fine + .22 * (q[..., 1] - .5) - .42 * pit)[..., None] * (1 + (q[..., 2:3] - .5) * np.array([.10, 0, -.12])); a = aof(h, T, (3, 9, 23), 7.); c = norm(c) * e[..., None] + .30 * (1 - e[..., None]); save('wstone', c * (.6 + .4 * a[..., None]), nrm(G(h, .6), T), np.clip(e * .8 + .1 * mid, 0, 1), .80 + .08 * mid - .05 * fine, a)
def granite():
    T = 1.8; i, r, u, v = cells(2, 3, 0); x, y = grid(N); d = np.minimum(np.minimum(u, 1 - u) * T / 2, np.minimum(v, 1 - v) * T / 3); e = np.clip((d - .003) / .003, 0, 1); q = pick(i, r, 2, 3, 15, 3); f1, f2, w = worley(N, 60000, 16); g = np.random.default_rng(17).choice([.30, .46, .55, .62, .74, .12], 60000, p=[.16, .22, .24, .2, .1, .08])[w]; g = G(g.astype('f4'), .7); m = pn(x, y, 5, 5, 18, 6); h = e * (.004 + .0012 * (q[..., 0] - .5)) + .0008 * ((q[..., 1] - .5) * (u - .5) + (q[..., 2] - .5) * (v - .5))
    c = np.repeat((g * (1 + .10 * m + .14 * (q[..., 0] - .5)))[..., None], 3, 2) * np.array([1.02, 1, .97]); c = norm(c) * e[..., None] + .12 * (1 - e[..., None]); save('wgranite', c, nrm(G(h, .8), T), e * .8, .34 + .16 * m + .10 * (g - .5) + (1 - e) * .5, aof(h, T, (3, 9), 6.))
def plaster():
    T = 2.; x, y = grid(N); f1, f2, w = worley(N, 26000, 21); gr = np.clip(1 - f1 * 120, 0, 1); mid = pn(x, y, 6, 6, 22, 7, .55); tr = pn(x, y, 22, 30, 23, 5, .6); cr = 1 - np.clip(np.abs(pn(x, y, 4, 4, 24, 7, .6)) / .008, 0, 1); cr *= np.clip(pn(x, y, 3, 3, 25, 4) * 3 - .5, 0, 1); h = .0010 * gr + .0014 * tr + .001 * mid - .002 * cr; c = np.array([.5, .49, .47]) * (1 + .12 * mid + .08 * tr + .07 * (gr - .4) - .45 * cr)[..., None]; save('wplaster', norm(c), nrm(G(h, .6), T), np.clip(.5 + tr * .5, 0, 1), .88 + .05 * mid, aof(h, T, (3, 9), 9.))
def concrete():
    T = 2.4; x, y = grid(N); sx = np.minimum(np.abs((x * 2) % 1), 1 - (x * 2) % 1) * T / 2; sy = np.minimum(y, 1 - y) * T; seam = np.minimum(sx, sy); hx = ((x * 4) % 1 - .5) * T / 4; hy = ((y * 4) % 1 - .5) * T / 4; hd = np.hypot(hx, hy); hole = np.clip((.016 - hd) / .004, 0, 1); rim = np.exp(-((hd - .019) / .003)**2); f1, f2, w = worley(N, 1500, 32); rr = np.random.default_rng(33).random(1500)[w]; pore = np.clip(1 - f1 / (.0045 * rr**2 + 1e-4), 0, 1); b = pn(x, y, 3, 3, 34, 8, .58); f = pn(x, y, 40, 40, 35, 5, .6); pan = np.random.default_rng(36).random(2)[(x * 2).astype(int) % 2]
    h = .0010 * b + .0004 * f - .0025 * np.sqrt(pore) - .012 * hole - .0022 * np.exp(-(seam / .004)**2) + .0006 * rim; st = pn(x, y, 26, 2, 37, 6, .6); c = np.array([.50, .49, .47]) * (1 + .20 * b + .09 * f + .10 * (pan - .5) + .13 * np.clip(st, -1, .4) - .45 * pore - .7 * hole - .35 * np.exp(-(seam / .005)**2))[..., None]; save('wconcrete', norm(c), nrm(G(h, .7), T), np.clip(.5 + b * .5 - hole * .5, 0, 1), .82 + .10 * b, aof(h, T, (3, 9, 19), 7.))
def paint():
    T = 3.; x, y = grid(N); f1, f2, w = worley(N, 40000, 41); rl = np.clip(1 - f1 * 170, 0, 1); b = pn(x, y, 3, 3, 42, 7, .55); st = pn(x, y, 20, 2, 43, 6, .62); cr = 1 - np.clip(np.abs(pn(x, y, 3, 3, 44, 8, .62)) / .005, 0, 1); cr *= np.clip(pn(x, y, 2, 2, 45, 4) * 3 - .7, 0, 1); seam = np.exp(-(np.minimum(y, 1 - y) * T / .012)**2); h = .0006 * rl + .0012 * b - .002 * cr - .004 * seam; c = np.array([.5, .5, .49]) * (1 + .07 * b + .08 * np.clip(st, -1, .3) - .30 * cr - .22 * seam)[..., None]; save('wpaint', norm(c), nrm(G(h, .6), T), .5 + .4 * b, .74 + .08 * b + .05 * st, aof(h, T, (3, 9), 8.))
def ribbed():
    T = 1.2; x, y = grid(N); p = (y * 12) % 1; w = np.clip((np.abs(p - .5) - .22) / .07, 0, 1); w = w * w * (3 - 2 * w); b = pn(x, y, 3, 3, 52, 6, .55); br = pn(x, y, 4, 120, 53, 3, .6); h = .014 * w + .0004 * b; c = np.array([.5, .5, .5]) * (1 + .10 * b + .05 * br - .20 * (1 - w))[..., None]; sc = np.clip(pn(x, y, 60, 8, 54, 4, .6) - .55, 0, 1); save('wribbed', norm(c * (1 + sc[..., None])), nrm(h, T), w, .46 + .12 * b + .1 * br, aof(h, T, (5, 13, 31), 7.))
def alu():
    T = 2.; x, y = grid(N); b = pn(x, y, 3, 3, 62, 7, .55); oil = pn(x, y, 2, 2, 63, 3, .5); f = pn(x, y, 90, 90, 64, 3, .6); sc = 1 - np.clip(np.abs(pn(x, y, 14, 9, 65, 5, .6)) / .006, 0, 1); sc *= np.clip(pn(x, y, 5, 5, 66, 4) * 4 - 1.2, 0, 1); h = .0030 * oil + .00008 * f; c = np.array([.5, .5, .5]) * (1 + .06 * b + .03 * f + .12 * sc)[..., None]; save('walu', norm(c), nrm(G(h, 1), T), .5 + .3 * b, .40 + .14 * b + .05 * f, np.ones_like(h))
def grime():  # R 흘러내린 자국(위->아래로 옅어짐), G 그을음 얼룩, B 녹물, A 잔 먼지
    n = 1024; r = np.random.default_rng(71); D = np.zeros((n, n), 'f4'); R = np.zeros((n, n), 'f4'); yy = np.arange(n)
    for A, cnt, wmin, wmax in ((D, 900, .8, 7), (R, 60, 1.5, 5)):
        for k in range(cnt):
            x0 = r.random() * n; y0 = r.random() * n; L = r.uniform(60, 620) * (r.random()**.6); w = r.uniform(wmin, wmax) * (r.random()**1.5 + .25); a = r.uniform(.12, .75); t = np.arange(int(L)); wob = np.cumsum(r.normal(0, .05, len(t))); prof = a * (1 - t / L)**1.3 * np.clip(t / 5, 0, 1); xs = np.arange(-int(w * 3) - 1, int(w * 3) + 2)
            for d in xs: X = (x0 + wob + d).astype(int) % n; A[(int(y0) + t) % n, X] = np.maximum(A[(int(y0) + t) % n, X], prof * np.exp(-(d / w)**2))
    x, y = grid(n); s = np.clip(pn(x, y, 5, 5, 72, 8, .62) * 1.2 + .5, 0, 1); f = np.clip(pn(x, y, 50, 50, 73, 5, .62) * 1.1 + .5, 0, 1); D = np.clip(G(D, .7) * (.75 + .5 * f), 0, 1); Image.fromarray(np.dstack([u8(D), u8(s), u8(np.clip(G(R, .8), 0, 1)), u8(f)])).save(f'{OUT}/grime_c.png')
ALL = [brickA, brickB, tile, stone, granite, plaster, concrete, paint, ribbed, alu, grime]
def go(k): ALL[k]()
if __name__ == '__main__':
    from multiprocessing import Pool
    k = [i for i, f in enumerate(ALL) if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]]; Pool(min(6, len(k))).map(go, k, chunksize=1)
