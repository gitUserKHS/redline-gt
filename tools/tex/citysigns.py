# 도시 간판 아틀라스 (전부 지어낸 상호). 2048x2048: 위 절반 가로 간판 8x16, 그 아래 세로 간판 16개, 맨 아래 광고판 4개
import os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = random.Random(7); W = 2048; im = Image.new('RGB', (W, W), (20, 20, 22)); F = 'C:/Windows/Fonts/'
def font(n, s):
    for c in n:
        if os.path.exists(F + c): return ImageFont.truetype(F + c, s)
    return ImageFont.truetype(F + 'malgunbd.ttf', s)
KO = [['malgunbd.ttf'], ['malgunbd.ttf'], ['NanumGothicBold.ttf', 'malgunbd.ttf'], ['gulim.ttc'], ['batang.ttc']]; EN = [['segoeuib.ttf'], ['arialbd.ttf'], ['georgiab.ttf'], ['impact.ttf'], ['bahnschrift.ttf'], ['trebucbd.ttf']]
H = ['달빛식당','새벽커피','한강약국','온누리안경','바른치과','골목분식','소문난국밥','별밤노래방','늘봄꽃집','하루서점','미르헤어','청춘포차','든든세탁','참새방앗간','구름베이커리','불꽃갈비','은하수PC방','푸른마트','햇살부동산','모퉁이카페','대왕김밥','착한정형외과','오늘의스시','바다횟집','황금족발','동네빵집','라온문구','산들한의원','해돋이학원','누리은행','빛고을사진관','초록약국','옛날통닭','장미미용실','한빛내과','도담키즈','까치복권','행운전당포','청솔태권도','무지개세차','NOVA MOTORS','VENTO CAFE','MIDNIGHT RAMEN','BLUE HARBOR','LUMEN','CITY FIT 24','PIXEL ARCADE','GRAND SOUND','OCTANE','RIVERSIDE HOTEL','ATLAS BANK','DELI & CO','TYPHOON TIRES','NEON BAR','URBAN THREADS','KINO','MONO COFFEE','REDLINE TUNING','SEOBANG','HARU MART','ZENITH','ORBIT','FLORA','STUDIO 9']
V = ['별밤노래방','은하수PC방','바른치과','누리학원','황금족발','달빛포차','한빛내과','미르헤어','청춘당구장','OCTANE','NEON BAR','호텔리버','온누리안경','ZENITH','산들한의원','대왕찜닭']
def pal():
    return R.choice([((180,18,22),(255,250,240)),((12,70,160),(255,255,255)),((245,245,240),(190,20,24)),((245,245,240),(20,60,140)),((16,110,60),(255,255,245)),((250,190,20),(40,25,10)),((18,18,20),(255,210,120)),((18,18,20),(120,220,255)),((18,18,20),(255,90,140)),((235,120,20),(255,255,255)),((90,30,110),(255,235,180)),((245,245,240),(20,20,22)),((30,34,40),(240,240,240))])
def fit(t, w, h, fs):
    s = h
    while s > 8:
        f = font(fs, s); b = f.getbbox(t)
        if b[2]-b[0] <= w and b[3]-b[1] <= h: return f, b
        s -= 2
    return f, b
names = H * 2
for k in range(128):
    x, y = (k % 8) * 256, (k // 8) * 64; bg, fg = pal(); c = Image.new('RGB', (256, 64), bg); d = ImageDraw.Draw(c); t = names[k]; ko = any(ord(q) > 0x1100 for q in t); f, b = fit(t, 206 if k % 3 else 160, 36, R.choice(KO if ko else EN)); w = b[2]-b[0]; ox = 128 - w/2; 
    if k % 3 == 0: d.ellipse((14, 14, 50, 50), fill=fg); d.ellipse((22, 22, 42, 42), fill=bg); ox = 62
    d.text((ox - b[0], 32 - (b[3]+b[1])/2), t, font=f, fill=fg)
    if k % 4 == 1: d.rectangle((0, 58, 256, 64), fill=fg)
    if k % 5 == 2: d.rectangle((3, 3, 252, 60), outline=fg, width=2)
    im.paste(c, (x, y))
for k in range(16):
    bg, fg = pal(); c = Image.new('RGB', (128, 512), bg); d = ImageDraw.Draw(c); t = V[k].replace(' ', ''); n = len(t); s = min(92, 470 // n); f = font(R.choice(KO), s)
    for i, q in enumerate(t):
        b = f.getbbox(q); d.text((64 - (b[2]+b[0])/2, 256 + (i - n/2 + .5) * (470/n if n > 4 else s*1.12) - (b[3]+b[1])/2), q, font=f, fill=fg)
    d.rectangle((4, 4, 123, 507), outline=fg, width=3); im.paste(c, (k * 128, 1024))
AD = [('REDLINE','도시를 달려라',(150,10,16),(20,4,8)),('VENTO RS','바람보다 먼저',(10,60,120),(2,8,22)),('LUMEN','밤을 켜다',(230,150,40),(60,12,40)),('ORBIT 5','지금, 더 빠르게',(20,140,130),(4,18,30))]
for k, (a, b2, c0, c1) in enumerate(AD):
    c = Image.new('RGB', (512, 512)); px = c.load()
    for y in range(512):
        for x in range(512):
            f = min(1, max(0, (y + (x - 256) * .35) / 512)); px[x, y] = tuple(int(c0[q] * (1 - f) + c1[q] * f) for q in range(3))
    g = Image.new('RGB', (512, 512)); d = ImageDraw.Draw(g)
    for i in range(16): x = R.randint(-100, 600); d.line((x, 512, x + 260, 180), fill=(R.randint(40, 120),) * 3, width=R.randint(1, 7))
    g = g.filter(ImageFilter.GaussianBlur(3)); c = Image.blend(c, Image.composite(Image.new('RGB', (512, 512), (255, 255, 255)), c, g.convert('L')), .8); d = ImageDraw.Draw(c); f, b = fit(a, 440, 96, ['bahnschrift.ttf']); d.text((256 - (b[2]+b[0])/2, 70), a, font=f, fill=(255, 255, 255)); f, b = fit(b2, 400, 50, ['malgunbd.ttf']); d.text((256 - (b[2]+b[0])/2, 400), b2, font=f, fill=(255, 255, 255)); im.paste(c, (k * 512, 1536))
im.save('assets_src/tex/citysigns_c.png'); print('ok')
