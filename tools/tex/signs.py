# 숫자 아틀라스와 거리 표지판 (글자는 시스템 글꼴을 그려서 만든다)
from PIL import Image, ImageDraw, ImageFont
import os
R = os.path.join(os.path.dirname(__file__), '..', '..', 'assets_src', 'tex')
def font(sz, names=('ariblk.ttf', 'arialbd.ttf')):
    for n in names:
        try: return ImageFont.truetype('C:/Windows/Fonts/' + n, sz)
        except OSError: pass
def fit(d, box, txt, f, fill):
    b = d.textbbox((0, 0), txt, font=f); w, h = b[2] - b[0], b[3] - b[1]; im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).text((-b[0], -b[1]), txt, font=f, fill=255); im = im.resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS); return im
# 숫자 10칸
W, H = 128, 160; a = Image.new('RGBA', (W * 10, H), (0, 0, 0, 255)); d = ImageDraw.Draw(a); f = font(150)
for i in range(10): m = fit(d, (0, 0, W - 22, H - 12), str(i), f, 255); a.paste((255, 255, 255, 255), (i * W + 11, 6), m)
a.save(f'{R}/digits_c.png')
# 표지판 4칸(50,100,150,마샬)
s = Image.new('RGBA', (1024, 256), (235, 235, 230, 255)); d = ImageDraw.Draw(s)
for i, t in enumerate(['50', '100', '150']):
    x = i * 256; d.rectangle((x, 0, x + 255, 255), fill=(236, 236, 232, 255)); d.rectangle((x + 8, 8, x + 247, 247), outline=(200, 30, 24, 255), width=12); m = fit(d, (0, 0, 190, 130), t, font(170), 255); s.paste((18, 18, 20, 255), (x + 33, 62), m)
d.rectangle((768, 0, 1023, 255), fill=(240, 120, 20, 255)); d.rectangle((768 + 90, 40, 768 + 166, 216), fill=(245, 245, 240, 255)); d.rectangle((768 + 40, 90, 768 + 216, 166), fill=(245, 245, 240, 255)); s.save(f'{R}/signs_c.png')
print('signs ok')
