# 스캔 결과(npz)를 엔진용 PNG 3장으로: _c(알베도 sRGB + 높이), _n(노멀 xy), _r(거칠기, AO)
import numpy as np, sys, os
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, 'assets_src', 'tex'); os.makedirs(OUT, exist_ok=True)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
def u8(x): return (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)
def save(name, alb, nrm, h, rough, ao):  # alb 선형, nrm (n_u, n_v, n_z) v는 아래 방향
    lo, hi = np.percentile(h, .5), np.percentile(h, 99.5); hh = (h - lo) / max(hi - lo, 1e-6); Image.fromarray(np.dstack([u8(srgb(alb)), u8(hh)])).save(f'{OUT}/{name}_c.png', compress_level=1)
    n = nrm / np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-6); Image.fromarray(np.dstack([u8(n[..., 0] * .5 + .5), u8(n[..., 1] * .5 + .5), np.full(h.shape, 255, np.uint8)])).save(f'{OUT}/{name}_n.png', compress_level=1)
    Image.fromarray(np.dstack([u8(rough), u8(ao), np.zeros(h.shape, np.uint8)])).save(f'{OUT}/{name}_r.png', compress_level=1); print(name, 'albedo', alb.mean((0, 1)).round(3), 'nz', n[..., 2].mean().round(3), 'rough', float(np.mean(rough)).__round__(3), 'ao', float(np.mean(ao)).__round__(3))
def foliage(name):
    from scipy import ndimage as nd
    d = np.load(f'{ROOT}/build/scan/{name}.npz'); a = d['a']; k = np.maximum(a, 1e-4)[..., None]; alb = d['alb'] / k; n = d['nrm']; ao = d['ao'][..., 0] / k[..., 0]; n = np.stack([n[..., 0], -n[..., 1], np.abs(n[..., 2])], -1); s = a > .35; idx = nd.distance_transform_edt(~s, return_distances=False, return_indices=True); alb = np.minimum(alb, .6)[idx[0], idx[1]]; n = n[idx[0], idx[1]]; ao = ao[idx[0], idx[1]]; alb *= (.45 + .55 * np.clip(ao, 0, 1))[..., None]; n[..., :2] *= .7; n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray(np.dstack([u8(srgb(alb)), u8(a)])).save(f'{OUT}/{name}_c.png'); Image.fromarray(np.dstack([u8(n[..., 0] * .5 + .5), u8(n[..., 1] * .5 + .5), u8(np.ones_like(a))])).save(f'{OUT}/{name}_n.png'); Image.fromarray(np.dstack([u8(np.full_like(a, .62)), u8(ao), u8(a * 0)])).save(f'{OUT}/{name}_r.png'); print(name, 'coverage', a.mean().round(3), 'alb', alb[s].mean(0).round(3))
if __name__ == '__main__':
    for name in sys.argv[1:]:
        if name in ('spruce', 'leafA', 'leafB', 'shrub'): foliage(name); continue
        d = np.load(f'{ROOT}/build/scan/{name}.npz'); alb, n, h, ao = d['alb'], d['nrm'], d['h'][..., 0], d['ao'][..., 0]; n = np.stack([n[..., 0], -n[..., 1], np.maximum(n[..., 2], .05)], -1); L = alb.mean(-1)
        if name == 'asphalt': r = np.clip(.93 - .9 * np.clip(L - .05, 0, .3), .6, .95); n[..., :2] *= .8
        elif name == 'gravel': r = np.clip(.88 - .2 * L, .6, .95)
        elif 'grass' in name: r = np.full_like(h, .82) - .12 * np.clip(L * 4, 0, 1); n[..., :2] *= .55; alb = alb * (.55 + .45 * ao[..., None])
        elif name == 'forest': r = np.full_like(h, .90); n[..., :2] *= .75; alb = alb * (.7 + .3 * ao[..., None])
        else: r = np.full_like(h, .93)
        save(name, alb, n, h, r, ao)
