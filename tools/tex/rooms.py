# tools/blender/rooms.py 결과를 4x4 아틀라스로: 방마다 밝기를 맞추고 sRGB 로 저장
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from post import srgb, u8, OUT, ROOT
from PIL import Image
A = np.zeros((2048, 2048, 3), 'f4')
for k in range(16):
    a = np.load(f'{ROOT}/build/rooms/r{k}.npy'); L = a.mean(-1); a = a * (.17 / np.exp(np.log(L + 1e-3).mean())); a = a / (1 + np.maximum(a.max(-1, keepdims=True) - .6, 0) * .55); im = np.dstack([np.asarray(Image.fromarray(a[..., c]).resize((512, 512), Image.LANCZOS)) for c in range(3)]); A[(k // 4) * 512:(k // 4 + 1) * 512, (k % 4) * 512:(k % 4 + 1) * 512] = im
Image.fromarray(u8(srgb(A))).save(f'{OUT}/rooms_c.png'); print('rooms', A.mean((0, 1)))
