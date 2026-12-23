# numpy 로 굽는 텍스처: 암벽, 콘크리트, 나무껍질, 범용 노이즈, 타이어/카본/브레이크, 연기, 광고판
import numpy as np, os, sys
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from post import save, srgb, u8, OUT, ROOT
from PIL import Image, ImageDraw, ImageFont, ImageFilter
def grid(n): g = (np.arange(n) + .5) / n; return np.meshgrid(g, g)
def pn(x, y, f0x, f0y, seed, octs=6, gain=.5, ridge=False):
    out = np.zeros(x.shape, 'f4'); a = 1.; r = np.random.default_rng(seed); fx, fy = f0x, f0y
    for o in range(octs):
        an = r.random((fy, fx)) * 2 * np.pi; gx, gy = np.cos(an).astype('f4'), np.sin(an).astype('f4'); X = x * fx; Y = y * fy; xi = np.floor(X).astype('i4'); yi = np.floor(Y).astype('i4'); u = (X - xi).astype('f4'); v = (Y - yi).astype('f4'); U = u**3 * (u * (u * 6 - 15) + 10); W = v**3 * (v * (v * 6 - 15) + 10)
        g = lambda i, j: gx[(yi + j) % fy, (xi + i) % fx] * (u - i) + gy[(yi + j) % fy, (xi + i) % fx] * (v - j)
        k = ((g(0, 0) * (1 - U) + g(1, 0) * U) * (1 - W) + (g(0, 1) * (1 - U) + g(1, 1) * U) * W) * 1.5; out += a * ((1 - np.abs(k) * 2) if ridge else k); a *= gain; fx *= 2; fy *= 2
        if fx > x.shape[1] // 2: break
    return out
def worley(n, m, seed, sx=1., sy=1.):  # 주기적 F1,F2,id
    r = np.random.default_rng(seed); p = r.random((m, 2)); from scipy.spatial import cKDTree
    P = np.concatenate([p + [i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)]) * [sx, sy]; x, y = grid(n); d, i = cKDTree(P).query(np.stack([x.ravel() * sx, y.ravel() * sy], 1), k=2, workers=-1); return d[:, 0].reshape(n, n), d[:, 1].reshape(n, n), (i[:, 0] % m).reshape(n, n)
def nrm(h, T): n = h.shape[0]; e = T / n; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * e); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * e); return np.dstack([-gx, -gy, np.ones_like(h)])
def aof(h, T, rs=(3, 9, 27, 70), k=9.): o = np.ones_like(h); n = h.shape[0]; return np.clip(np.prod([1 - np.clip((nd.uniform_filter(h, r, mode='wrap') - h) / (r * T / n) * k / len(rs), 0, .6) for r in rs], 0), .1, 1)
def rock():  # 여러 크기의 기울어진 절리면 + 층리 + 균열
    n = 2048; T = 6.; x, y = grid(n); h = np.zeros((n, n), 'f4'); wx = pn(x, y, 4, 4, 1, 6, .55); wy = pn(x, y, 4, 4, 2, 6, .55); crack = np.zeros_like(h); idv = np.zeros_like(h)
    for k, (m, amp, tilt, wa, sx, sy) in enumerate(((46, .30, .55, .035, 1, 1.5), (240, .12, .50, .018, 1, 1.7), (1300, .040, .42, .009, 1, 1.4))):
        r = np.random.default_rng(50 + k); p = r.random((m, 2)); from scipy.spatial import cKDTree
        P = np.concatenate([p + [i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)]); X = x + wx * wa; Y = y + wy * wa; d, i = cKDTree(P * [sx, sy]).query(np.stack([X.ravel() * sx, Y.ravel() * sy], 1), k=2, workers=-1); c = i[:, 0]; tl = r.normal(0, tilt, (m, 2)); lift = r.random(m); dx = (X.ravel() - P[c, 0]) * T; dy = (Y.ravel() - P[c, 1]) * T; j = c % m
        h += (amp * lift[j] + tl[j, 0] * dx * .55 + (tl[j, 1] + .28) * dy * .55).reshape(n, n).astype('f4') * (1 if k == 0 else .8); e = ((d[:, 1] - d[:, 0]).reshape(n, n) * np.sqrt(m)); w = np.exp(-(e / (.10 if k else .07))**1.4); crack = np.maximum(crack, w * (1, .75, .45)[k]); idv += (lift[j].reshape(n, n) - .5) * (.6, .5, .35)[k]; h -= w * amp * .55
    st = pn(x, (y + .02 * wx) % 1, 2, 22, 3, 6, .6); h += .030 * st + .024 * pn(x, y, 20, 26, 8, 6, .60, True) + .10 * pn(x, y, 3, 3, 7, 5); h = nd.gaussian_filter(h, .8, mode='wrap'); a = aof(h, T, (3, 9, 27, 81), 6.); cur = np.clip((h - nd.gaussian_filter(h, 7, mode='wrap')) * 26, -1, 1); t2 = pn(x, y, 5, 5, 11, 7, .6); t3 = pn(x, y, 40, 40, 14, 4, .6)
    c = np.array([.250, .238, .222]) * (1 + .22 * st + .34 * idv + .26 * cur + .16 * t3)[..., None]; w = np.clip(t2 * 1.7 - .15 + idv * .4, 0, 1)[..., None]; c = c * (1 - w * .5) + np.array([.285, .215, .150]) * w * .5; li = np.clip(pn(x, y, 11, 11, 12, 6, .62) * 3.2 - .9, 0, 1)[..., None] * (a[..., None] > .5); c = c * (1 - .55 * li) + np.array([.38, .39, .33]) * .55 * li; mo = np.clip(pn(x, y, 4, 4, 13, 7, .6) * 2.2 - .75, 0, 1)[..., None]; c = c * (1 - .5 * mo) + np.array([.070, .085, .036]) * .5 * mo; c *= (.42 + .58 * a[..., None]) * (1 - .55 * crack[..., None]); N = nrm(h, T); N[..., :2] *= .8; save('rock', np.clip(c, .01, 1), N, h, np.clip(.84 + .1 * t2 - .05 * cur, .5, 1), a)
def concrete():
    n = 2048; T = 3.; x, y = grid(n); h = .0012 * pn(x, y, 8, 8, 1, 7, .6); f1, f2, i = worley(n, 1500, 2); pore = np.clip(1 - f1 / (.0035 * np.random.default_rng(3).uniform(.2, 1.4, 1500)[i]), 0, 1); h -= .003 * np.sqrt(pore); seam = np.minimum(np.abs(y - .5), np.minimum(y, 1 - y)); h -= .004 * np.exp(-(seam * n / 3)**2); st = pn(x, y, 14, 2, 4, 6, .6); b = pn(x, y, 3, 3, 5, 7, .58)
    c = np.array([.40, .385, .36]) * (1 + .20 * b + .14 * np.clip(st, -1, .3) - .5 * pore - .35 * np.exp(-(seam * n / 4)**2))[..., None]; stn = np.clip(pn(x, y, 10, 1, 6, 5, .6) * 1.8 - .3, 0, 1)[..., None] * np.clip(1.2 - (y % .5) * 2.4, 0, 1)[..., None]; c *= 1 - .35 * stn * np.array([.8, 1, 1.2]); save('concrete', np.clip(c, .05, .8), nrm(h, T), h, .80 + .12 * b, aof(h, T, (3, 9)))
def bark():
    n = 1024; T = 1.; x, y = grid(n); wx = pn(x, y, 6, 2, 1, 5) * .03; r = pn((x + wx) % 1, y, 13, 3, 2, 6, .55, True); r2 = pn((x + wx) % 1, y, 26, 9, 3, 5, .6); h = .022 * np.clip(r * .9, -1, 1) + .006 * r2; a = aof(h, T, (3, 9, 27), 7); c = np.array([.165, .125, .095]) * (1 + .42 * np.clip(r, -1, 1) + .25 * r2)[..., None] * (.5 + .5 * a[..., None]); g = np.clip(pn(x, y, 4, 3, 4, 6, .6) * 2 - .3, 0, 1)[..., None]; c = c * (1 - .4 * g) + np.array([.15, .16, .11]) * .4 * g; save('bark', np.clip(c, .02, 1), nrm(h, T), h, np.full_like(h, .92), a)
def noise():  # R: 저주파, G: 중주파, B: 고주파, A: 워리
    n = 1024; x, y = grid(n); s = lambda k: u8((k - k.min()) / (k.max() - k.min())); f1, f2, i = worley(n, 420, 9); Image.fromarray(np.dstack([s(pn(x, y, 4, 4, 1, 6)), s(pn(x, y, 16, 16, 2, 5)), s(pn(x, y, 64, 64, 3, 4)), s(f2 - f1)])).save(f'{OUT}/noise_c.png')
def carparts():
    n = 512; x, y = grid(n); k = 16; X = x * k; Y = y * k; tw = ((np.floor(X) + np.floor(Y)) % 4) < 2; u = np.where(tw, X % 1, Y % 1); th = np.sin(np.pi * u); fib = .5 + .5 * np.sin(np.where(tw, Y, X) * 2 * np.pi * 7); h = th * .4 + fib * .05; c = np.repeat((.018 + .034 * tw * th + .012 * th + .006 * fib)[..., None], 3, 2); N = np.dstack([np.where(tw, np.cos(np.pi * u) * -.5, 0), np.where(tw, 0, np.cos(np.pi * u) * -.5), np.ones((n, n))]); save('carbon', c, N, h, .35 + .15 * (1 - th), np.ones((n, n)))
    # 타이어: u=둘레, v=단면(0 안쪽 비드 ~ 1 바깥 비드). 트레드 0.30~0.70
    W, H = 2048, 1024; x, y = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H); h = np.zeros((H, W), 'f4'); tr = (y > .285) & (y < .715); v = (y - .285) / .43
    for g in (.18, .39, .61, .82): h -= np.exp(-((v - g) / .022)**4) * tr
    lat = lambda k, sl, a, b, w: np.exp(-(((x * k + sl * v) % 1 - .5) / w)**4) * ((v > a) & (v < b)); h -= .8 * lat(64, 3.0, .0, .16, .10) * tr + .8 * lat(64, -3.0, .84, 1., .10) * tr + .55 * lat(64, 2.2, .20, .37, .07) * tr + .55 * lat(64, -2.2, .63, .80, .07) * tr; h = np.clip(h, -1, 0); side = ~tr; vv = np.where(y < .5, y / .285, (1 - y) / .285); h += side * (.10 * np.exp(-((vv - .86) / .02)**2) + .12 * np.exp(-((vv - .30) / .015)**2) + .05 * (np.sin(x * 2 * np.pi * 400) > .0) * ((vv > .72) & (vv < .82)))
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); f = ImageFont.truetype('C:/Windows/Fonts/ariblk.ttf', 74)
    for i in range(4):
        for row, flip in ((H - 150, True), (150, False)):
            t = Image.new('L', (520, 100), 0); ImageDraw.Draw(t).text((8, -8), 'HANBIT  R-SPEC', font=f, fill=255); t = t.resize((430, 78)); t = t.transpose(Image.ROTATE_180) if not flip else t; im.paste(t, (i * W // 4 + 40, row - 39))
    L = np.asarray(im, 'f4') / 255; h += L * .16; hh = nd.gaussian_filter(h, 1.0, mode=('nearest', 'wrap')); sc = np.where(tr, 7., 5.)[..., None]; gx = (np.roll(hh, -1, 1) - np.roll(hh, 1, 1)); gy = np.gradient(hh, axis=0) * 2; N = np.dstack([-gx * sc[..., 0] * .22, -gy * sc[..., 0] * .22, np.ones((H, W))]); c = np.full((H, W, 3), .022) * (1 + .5 * L[..., None]) * np.where(h < -.4, .5, 1.)[..., None]; dust = np.random.default_rng(1).normal(0, .06, (H, W)); c = c * (1 + dust[..., None]); save('tire', c, N, h, np.where(tr, .82, .70) - .12 * L, np.clip(1 + h * .7, .2, 1))
    n = 1024; x, y = grid(n); X, Y = x * 2 - 1, y * 2 - 1; r = np.sqrt(X * X + Y * Y); th = np.arctan2(Y, X); hole = np.zeros((n, n))
    for k in range(6): rr = .52 + k * .072; m = 18; a = (th + k * .22 + rr * .8) * m / (2 * np.pi); hole = np.maximum(hole, (np.hypot((a - np.round(a)) * 2 * np.pi / m * rr, r - rr) < .0125) * 1.)
    ring = .5 + .5 * np.sin(r * 900) * .3 + nd.gaussian_filter1d(np.random.default_rng(4).normal(0, 1, n), 1)[(r * n / 1.5).astype(int) % n] * .5; hole = nd.gaussian_filter(hole, .8); c = np.repeat((.42 * (1 + .10 * ring) * (1 - .93 * hole))[..., None], 3, 2) * [1, .98, .95]; h = -hole; save('disc', c, nrm(h * .006, .3), h, .30 + .14 * ring * .5 + hole * .5, 1 - .8 * hole)
def smoke():  # 연기 2x2: rgb=노멀(조명용), a=밀도
    n = 512; A = np.zeros((n * 2, n * 2, 4), 'u1'); x, y = grid(n)
    for k in range(4):
        X, Y = (x - .5) * 2, (y - .5) * 2; w1 = pn(x, y, 3, 3, 20 + k, 6, .55) * .34; w2 = pn(x, y, 3, 3, 40 + k, 6, .55) * .34; r = np.hypot(X + w1, Y + w2); d = np.clip(1.15 - r / .86, 0, 1)**.75; d *= np.clip(.88 + pn(x, y, 5, 5, 60 + k, 6, .6) * .95, 0, 1.3); edge = np.clip((1 - np.maximum(np.abs(X), np.abs(Y))) * 6, 0, 1) * np.clip((1 - np.hypot(X, Y)) * 5, 0, 1); d = np.clip(d * edge, 0, 1); hh = nd.gaussian_filter(d, 7) * .9 + nd.gaussian_filter(d, 2) * .25; gx = np.gradient(hh, axis=1) * n * .11; gy = np.gradient(hh, axis=0) * n * .11; l = np.sqrt(gx**2 + gy**2 + 1); t = np.dstack([u8(-gx / l * .5 + .5), u8(-gy / l * .5 + .5), u8(1 / l), u8(d)]); A[(k // 2) * n:(k // 2 + 1) * n, (k % 2) * n:(k % 2 + 1) * n] = t
    Image.fromarray(A).save(f'{OUT}/smoke_c.png')
def ads():  # 가상 스폰서 8종, 2048x2048 = 8행(각 2048x256)
    F = 'C:/Windows/Fonts/'; im = Image.new('RGB', (2048, 2048)); D = [('HANBIT TIRES', 'ariblk.ttf', '#101114', '#ffcf1a', 0), ('NOVA ENERGY', 'ariblk.ttf', '#d8141c', '#ffffff', 1), ('MIRINAE', 'bahnschrift.ttf', '#f4f4f2', '#12233f', 2), ('서부정유  SEOBU OIL', 'malgunbd.ttf', '#0b4ea2', '#ffffff', 3), ('KESTREL WATCHES', 'georgiab.ttf', '#0d2a22', '#e7d9a8', 0), ('PULSE AUDIO', 'ariblk.ttf', '#ff6a13', '#111111', 1), ('하늘은행  HANEUL BANK', 'malgunbd.ttf', '#ffffff', '#0a7a5a', 2), ('REDLINE GT', 'ariblk.ttf', '#16181d', '#ff3b30', 3)]
    for i, (t, f, bg, fg, st) in enumerate(D):
        a = Image.new('RGB', (2048, 256), bg); d = ImageDraw.Draw(a); s = 170; ft = ImageFont.truetype(F + f, s)
        while d.textlength(t, font=ft) > 1560: s -= 6; ft = ImageFont.truetype(F + f, s)
        w = d.textlength(t, font=ft); bb = d.textbbox((0, 0), t, font=ft); x0 = (2048 - w) / 2 + 90; yy = 128 - (bb[1] + bb[3]) / 2; d.text((x0, yy), t, font=ft, fill=fg); cx = x0 - 130
        if st == 0: d.ellipse((cx - 70, 58, cx + 70, 198), outline=fg, width=22); d.ellipse((cx - 28, 100, cx + 28, 156), fill=fg)
        elif st == 1: d.polygon([(cx + 20, 48), (cx - 62, 146), (cx - 6, 146), (cx - 26, 208), (cx + 62, 108), (cx + 4, 108)], fill=fg)
        elif st == 2: d.polygon([(cx - 76, 190), (cx, 60), (cx + 76, 190), (cx + 34, 190), (cx, 128), (cx - 34, 190)], fill=fg)
        else: [d.polygon([(cx - 80 + k * 44, 196), (cx - 40 + k * 44, 60), (cx - 12 + k * 44, 60), (cx - 52 + k * 44, 196)], fill=fg) for k in range(3)]
        d.rectangle((0, 0, 2047, 7), fill=fg); d.rectangle((0, 248, 2047, 255), fill=fg); im.paste(a, (0, i * 256))
    im.save(f'{OUT}/ads_c.png')
if __name__ == '__main__':
    for k in sys.argv[1:]: globals()[k]()
