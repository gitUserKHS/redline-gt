// 지형(CDLOD), 도로, 연석, 갓길, 호수, 풀
#include "surface.hlsli"
Texture2DArray tLayC : register(t0); Texture2DArray tLayN : register(t1); Texture2DArray tLayR : register(t2);
#define L_GRASS 0
#define L_DRY 1
#define L_FOREST 2
#define L_DIRT 3
#define L_GRAVEL 4
#define L_ROCK 5
#define L_ASPHALT 6
#define L_CONCRETE 7
static const float2 NEAR_ORG = float2(-624, -884); static const float2 FAR_ORG = float2(400 - 6144, 140 - 6144);
cbuffer Patch : register(b1) { float4 pOrg; float4 pMorph; }; // 원점 xz, 크기, 격자간격 ; 모프 시작/끝
float hSample(float2 p) {
    float2 un = (p - NEAR_ORG + .5) / 2048, uf = ((p - FAR_ORG) / 6 + .5) / 2048; float2 e = min(un, 1 - un); float w = saturate(min(e.x, e.y) * 60); float f = 0; if (w < 1) f = tFarH.SampleLevel(sClamp, uf, 0); if (w > 0) f = lerp(f, tNearH.SampleLevel(sClamp, un, 0), w); return f;
}
struct TV { float4 pos : SV_Position; float3 wp : TEXCOORD0; float4 cur : TEXCOORD1; float4 prv : TEXCOORD2; };
TV VSTerrain(uint vid : SV_VertexID) { // 33x33 격자, 인덱스 버퍼 사용
    TV o; float2 g = float2(vid % 33, vid / 33); float2 p = pOrg.xy + g * pOrg.w; float d = length(float3(p.x, 0, p.y) - float3(gCamPos.x, 0, gCamPos.z)); float m = saturate((d - pMorph.x) / (pMorph.y - pMorph.x)); g -= frac(g * .5) * 2 * m; p = pOrg.xy + g * pOrg.w; float3 wp = float3(p.x, hSample(p), p.y); o.wp = wp; o.pos = mul(float4(wp, 1), gViewProj); o.cur = mul(float4(wp, 1), gViewProjNJ); o.prv = mul(float4(wp, 1), gPrevVPNJ); return o;
}
float3 terrainNormal(float2 p, float d) {
    float2 un = (p - NEAR_ORG + .5) / 2048; float2 e2 = min(un, 1 - un); bool nr = min(e2.x, e2.y) > .004; float e = nr ? max(1, d * .004) : max(6, d * .003); float h0 = hSample(p - float2(e, 0)), h1 = hSample(p + float2(e, 0)), h2 = hSample(p - float2(0, e)), h3 = hSample(p + float2(0, e)); return normalize(float3(h0 - h1, 2 * e, h2 - h3));
}
struct Layer { float3 c; float h; float2 n; float r, ao; };
Layer fetch(float2 uv, int l, float2 dx, float2 dy) { Layer o; float4 c = tLayC.SampleGrad(sAniso, float3(uv, l), dx, dy); o.c = c.rgb; o.h = c.a; o.n = tLayN.SampleGrad(sAniso, float3(uv, l), dx, dy).xy * 2 - 1; float2 r = tLayR.SampleGrad(sAniso, float3(uv, l), dx, dy).xy; o.r = r.x; o.ao = r.y; return o; }
// 타일 반복 제거: 회전된 두 번째 샘플을 저주파 노이즈로 섞는다
Layer fetch2(float2 p, float sc, int l, float2 dx, float2 dy, float nz) { Layer a = fetch(p * sc, l, dx * sc, dy * sc); float w = smoothstep(.40, .60, nz); if (w > .01) { float2x2 R = float2x2(.8, .6, -.6, .8); Layer b = fetch(mul(p, R) * sc * .73 + .37, l, mul(dx, R) * sc * .73, mul(dy, R) * sc * .73); b.n = mul(R, b.n); a.c = lerp(a.c, b.c, w); a.h = lerp(a.h, b.h, w); a.n = lerp(a.n, b.n, w); a.r = lerp(a.r, b.r, w); a.ao = lerp(a.ao, b.ao, w); } return a; }
void blendLayer(inout Layer a, Layer b, float w) { if (w <= .001) return; float ha = a.h * .5 + (1 - w), hb = b.h * .5 + w; float m = max(ha, hb) - .16; float wa = max(ha - m, 0), wb = max(hb - m, 0); float k = wb / (wa + wb); a.c = lerp(a.c, b.c, k); a.h = lerp(a.h, b.h, k); a.n = lerp(a.n, b.n, k); a.r = lerp(a.r, b.r, k); a.ao = lerp(a.ao, b.ao, k); }
Surf shadeTerrain(float3 wp, float3 gn, float2 px, float dist) {
    Surf s; float2 p = wp.xz; float2 dx = ddx(p), dy = ddy(p); float2 un = (p - NEAR_ORG + .5) / 2048; bool inn = all(un > .002) && all(un < .998); float4 mac = tNoise.Sample(sWrap, p * .0016); float4 md = tNoise.Sample(sWrap, p * .011); float4 fi = tNoise.Sample(sWrap, p * .07);
    float4 sp = inn ? tSplat.SampleLevel(sClamp, un + (fi.rg - .5) * 1.4 / 2048, 0) : float4(0, 0, smoothstep(.42, .55, mac.r + .12), 0); float slope = 1 - gn.y; float grassMow = inn ? tZone.SampleLevel(sClamp, un, 0) * 25 : 25;
    Layer L = fetch2(p, .40, L_GRASS, dx, dy, md.g); L.c *= float3(1.35, 1.55, 1.10) * (.80 + .5 * mac.g); float mow = 1 - smoothstep(13, 19, grassMow); // 트랙 가장자리는 깎은 잔디
    { float dry = saturate((mac.r * .6 + md.r * .7 - .56) * 3.2) * .75; if (dry > .02) { Layer d = fetch2(p, .40, L_DRY, dx, dy, md.b); d.c *= 1.5; blendLayer(L, d, dry); } }
    if (dist > 60) { float3 far = float3(.062, .080, .026) * (.75 + .6 * mac.g + .3 * md.r); L.c = lerp(L.c, far, saturate((dist - 60) / 500) * .7); }
    if (sp.b > .02) blendLayer(L, fetch2(p, .33, L_FOREST, dx, dy, md.g), sp.b); if (sp.a > .02) blendLayer(L, fetch2(p, .5, L_DIRT, dx, dy, md.g), sp.a * (.55 + .45 * fi.g)); if (sp.r > .02) blendLayer(L, fetch2(p, .5, L_GRAVEL, dx, dy, md.g), sp.r);
    if (sp.g > .02) { Layer a = fetch2(p, .5, L_ASPHALT, dx, dy, md.g); a.c *= 1.15; blendLayer(L, a, smoothstep(.45, .55, sp.g)); }
    float3 T = normalize(float3(1, 0, 0) - gn * gn.x), B = normalize(float3(0, 0, 1) - gn * gn.z); float3 n = normalize(gn * max(.25, sqrt(saturate(1 - dot(L.n, L.n)))) + T * L.n.x + B * L.n.y);
    float rk = smoothstep(.22, .40, slope + (md.r - .5) * .16 + (fi.g - .5) * .06); float hi = smoothstep(380, 760, wp.y + (mac.r - .5) * 500); rk = max(rk, hi); if (rk > .01) { // 절벽: 삼면 투영
        float3 w = pow(abs(gn), 4); w /= w.x + w.y + w.z; float sc = dist > 700 ? .022 : .11; float3 q = wp * sc; float3 qx = ddx(q), qy = ddy(q); Layer a = fetch(float2(q.z, -q.y), L_ROCK, float2(qx.z, -qx.y), float2(qy.z, -qy.y)), b = fetch(float2(q.x, -q.y), L_ROCK, float2(qx.x, -qx.y), float2(qy.x, -qy.y)), c = fetch(q.xz, L_ROCK, qx.xz, qy.xz); if (dist > 180) { float3 q2 = wp * .017; a.c = lerp(a.c, tLayC.Sample(sAniso, float3(q2.z, -q2.y, L_ROCK)).rgb, .5); b.c = lerp(b.c, tLayC.Sample(sAniso, float3(q2.x, -q2.y, L_ROCK)).rgb, .5); }
        Layer R; R.c = a.c * w.x + b.c * w.z + c.c * w.y; R.h = a.h * w.x + b.h * w.z + c.h * w.y; R.r = a.r * w.x + b.r * w.z + c.r * w.y; R.ao = a.ao * w.x + b.ao * w.z + c.ao * w.y; R.n = 0; float3 rn = normalize(gn + (float3(0, -a.n.y, a.n.x) * w.x + float3(b.n.x, -b.n.y, 0) * w.z + float3(c.n.x, 0, c.n.y) * w.y) * 1.1); float ha = L.h * .4 + 1 - rk, hb = R.h * .6 + rk, m = max(ha, hb) - .15; float k = max(hb - m, 0) / (max(ha - m, 0) + max(hb - m, 0)); L.c = lerp(L.c, R.c * (.85 + .4 * mac.g), k); L.r = lerp(L.r, R.r, k); L.ao = lerp(L.ao, R.ao, k); n = normalize(lerp(n, rn, k)); L.h = lerp(L.h, R.h, k); }
    float sn = smoothstep(.50, .72, (wp.y - 640) / 700 + gn.y * .55 - .28 + (mac.r - .5) * .7 + (md.g - .5) * .25); L.c = lerp(L.c, float3(.80, .83, .88), sn); L.r = lerp(L.r, .72, sn); n = normalize(lerp(n, gn, sn * .6));
    float wetEdge = 1 - smoothstep(3.2, 4.6, wp.y + (md.g - .5)); L.c *= 1 - .55 * wetEdge; // 호숫가
    s.albedo = L.c; s.ao = L.ao; s.n = n; s.gn = gn; s.rough = L.r; s.metal = 0; s.param = 0; s.model = SM_DEFAULT; s.emissive = 0; s.alpha = 1;
    if (gWeather.x > 0) { float pud = smoothstep(.62, .70, md.r * .55 + fi.r * .25 + (1 - L.h) * .25) * saturate(1 - slope * 14) * (sp.r > .4 ? .3 : 1) * step(dist, 200); wetten(s, gWeather.x, pud * gWeather.x * .8); } return s;
}
PSOut PSTerrain(TV i) { float d = length(i.wp - gCamPos.xyz); return emit(shadeTerrain(i.wp, terrainNormal(i.wp.xz, d), i.pos.xy, d), i.wp, i.cur, i.prv, i.pos.xy); }
void PSTerrainShadow(TV i) { }

// --- 도로 ---
struct RIn { float3 p : POSITION; float4 n : NORMAL; float4 t : TANGENT; float2 uv : TEXCOORD; float4 c : COLOR; }; // uv: 횡거리(m), 진행거리(m) ; c.r 레이싱라인 거리(0..1=0..6m), c.g 제동 자국, c.b (반폭-5)/5, c.a 종류
struct RV { float4 pos : SV_Position; float3 wp : TEXCOORD0; float3 n : TEXCOORD1; float3 t : TEXCOORD2; float2 uv : TEXCOORD3; float4 c : COLOR; float4 cur : TEXCOORD4; float4 prv : TEXCOORD5; };
RV VSRoad(RIn v) { RV o; o.wp = v.p; o.n = v.n.xyz; o.t = v.t.xyz; o.uv = v.uv; o.c = v.c; o.pos = mul(float4(v.p, 1), gViewProj); o.cur = mul(float4(v.p, 1), gViewProjNJ); o.prv = mul(float4(v.p, 1), gPrevVPNJ); return o; }
float box(float x, float a, float b, float w) { return saturate((x - a) / w + .5) * saturate((b - x) / w + .5); }
PSOut PSRoad(RV i) {
    float2 p = i.wp.xz, dx = ddx(p), dy = ddy(p); float dist = length(i.wp - gCamPos.xyz); float lat = i.uv.x, s = i.uv.y, hw = i.c.b * 5 + 5, al = abs(lat); float3 gn = normalize(i.n); float4 mac = tNoise.Sample(sAniso, float2(lat * .02, s * .0043)); float4 md = tNoise.Sample(sAniso, float2(lat * .11, s * .031)); float4 fi = tNoise.Sample(sAniso, p * .19); float4 str = tNoise.Sample(sAniso, float2(lat * .55, s * .006));
    Layer L = fetch2(p, .5, L_ASPHALT, dx, dy, md.g); float far = saturate(dist / 90); float3 c = L.c * 1.25 * (.70 + .30 * mac.r + .24 * (md.g - .5)); c *= float3(1.0, .99, .965); float rough = L.r;
    // 레이싱 라인의 고무 착색 + 세로 줄무늬
    float ld = i.c.r * 6; float rub = exp(-sq(ld / 1.75)) * (.42 + .4 * str.g) + exp(-sq((ld - .85) / .34)) * .22; rub = saturate(rub * (.55 + .75 * i.c.g)); c = lerp(c, c * .36, rub * .85); rough = lerp(rough, .62, rub * .7); L.n *= 1 - .45 * rub;
    // 포장 이음매, 보수 자국, 균열
    float seam = box(abs(lat + .18 * (mac.g - .5)), 0, .012 + .012 * far, .012 + fwidth(lat)); c *= 1 - .45 * seam * (.4 + .6 * step(.4, md.r)); float blk = floor(s / 47 + hash11(floor(lat / 4)) * 3); float pt = step(.86, hash21(float2(blk, floor(lat / 3.5 + 7)))); c *= 1 - .16 * pt; rough -= .05 * pt; float cr = 1 - smoothstep(.0, .012 + .03 * far, abs(tNoise.Sample(sAniso, p * .035).g - .5)); float crm = smoothstep(.64, .76, mac.b * .4 + md.r * .7); c *= 1 - .45 * cr * crm; L.n *= 1 + cr * crm;
    // 흰 가장자리선, 출발선, 그리드 칸
    float wl = fwidth(lat) + .004, ws = fwidth(s) + .004; float paint = box(al, hw - .32, hw - .16, wl); float ls = s > gTrackInfo.x * .5 ? s - gTrackInfo.x : s; float chk = 0; if (abs(ls) < 1.0) { float2 q = floor(float2(lat, ls + 1) / .5); chk = 1; float w = fmod(abs(q.x + q.y), 2) < 1; paint = max(paint, w * box(ls, -1, 1, ws) * step(al, hw - .16)); if (!w) c = lerp(c, .02, .8); }
    if (ls < -5 && ls > -5 - 8 * 12) { float k = floor((-ls - 5) / 8); float side = fmod(k, 2) < 1 ? -1 : 1; float u = lat - side * 2.9, v = frac((-ls - 5) / 8) * 8; float w = 1.18, t = .13; float g = box(v, 0, t, ws) * step(abs(u), w) + (box(abs(u), w - t, w, wl)) * step(v, 1.6); paint = max(paint, saturate(g)); }
    float wear = smoothstep(.22, .52, fi.g * .6 + fi.b * .3 + L.h * .35 - rub * .25); paint *= lerp(.35, 1, wear) * .92; c = lerp(c, float3(.62, .62, .59), paint); rough = lerp(rough, .58, paint); L.n *= 1 - paint * .5;
    // 가장자리의 먼지와 낙엽 가루
    float dust = smoothstep(hw - 1.3, hw + .4, al + (md.r - .5) * 1.4) * .38; c = lerp(c, float3(.155, .125, .088), dust * (.5 + .5 * fi.r)); rough = lerp(rough, .93, dust);
    Surf o; float3 T = normalize(float3(1, 0, 0) - gn * gn.x), B = normalize(float3(0, 0, 1) - gn * gn.z); float ns = 1 - .5 * far; o.n = normalize(gn * max(.3, sqrt(saturate(1 - dot(L.n, L.n)))) + (T * L.n.x + B * L.n.y) * ns); o.gn = gn; o.albedo = c; o.rough = saturate(rough); o.metal = 0; o.ao = lerp(L.ao, 1, .35); o.param = 0; o.model = SM_DEFAULT; o.emissive = 0; o.alpha = 1;
#ifndef CUBEPASS
    if (gTrackInfo.y > 0) { // 주행 라인 안내: 화살표가 앞쪽으로 이어지고 제동 구간은 붉어진다
        float pd = length(i.wp.xz - gPlayer.xz); float fa = smoothstep(4, 14, pd) * (1 - smoothstep(110, 190, pd)); float q = frac((s + abs(lat - (lat - ld)) * .0) / 3.2 + ld * .22); float w = fwidth(ld) + .02; float ar = saturate((.46 - ld) / w) * smoothstep(0, .06, q) * (1 - smoothstep(.55, .61, q)); float br = saturate(i.c.g * 1.7 - .25); float3 cl = lerp(float3(.03, .75, .28), br > .5 ? float3(1, .04, .02) : float3(1, .55, .02), smoothstep(.12, .45, br)); float m = ar * fa * .62; o.albedo = lerp(o.albedo, cl * .5, m); o.emissive = cl * m * lerp(1.5, .22, gWeather.z) * (gWeather.x > .5 ? .5 : 1); }
#endif
    if (gWeather.x > 0) { float low = mac.r * .45 + md.r * .40 + md.g * .15 + smoothstep(hw - 2.4, hw, al) * .10; float pud = smoothstep(.535, .60, low + (.5 - L.h) * .05); float dryline = exp(-sq(ld / 1.5)) * .35; float w = gWeather.x; wetten(o, w * (1 - dryline * .5), saturate(pud * (1 - dryline)) * w); if (gWeather.y > .05 && dist < 35) { float3 r = rainRipple(p, gCamPos.w) * gWeather.y * .12 * saturate(pud + .25) * saturate(1 - dist / 35); o.n = normalize(o.n + r); } }
    return emit(o, i.wp, i.cur, i.prv, i.pos.xy);
}
PSOut PSKerb(RV i) { // uv.x: 폭 방향 0~1.45, uv.y: 진행 거리
    float2 p = i.wp.xz, dx = ddx(p), dy = ddy(p); float3 gn = normalize(i.n); Layer L = fetch(p * .5, L_CONCRETE, dx * .5, dy * .5); float4 fi = tNoise.Sample(sAniso, p * .23); float4 md = tNoise.Sample(sAniso, float2(i.uv.x * .4, i.uv.y * .05)); float k = frac(i.uv.y / 3.2); float w = fwidth(i.uv.y) / 3.2 + .003; float red = saturate((k - .0) / w) * saturate((.5 - k) / w + .5); float3 c = lerp(float3(.66, .65, .62), float3(.50, .030, .022), red); float wear = smoothstep(.36, .58, fi.g * .55 + fi.b * .3 + L.h * .3); c = lerp(L.c * .75, c * (.75 + .4 * L.c.g), lerp(.25, 1, wear)); float tyre = saturate(md.g * 1.7 - .55) * exp(-sq((i.uv.x - .3) / .5)); c *= 1 - .72 * tyre; c = lerp(c, float3(.13, .105, .075), smoothstep(1.1, 1.45, i.uv.x + fi.r * .3) * .7);
    Surf o; float3 T = normalize(float3(1, 0, 0) - gn * gn.x), B = normalize(float3(0, 0, 1) - gn * gn.z); o.n = normalize(gn + (T * L.n.x + B * L.n.y) * .6); o.gn = gn; o.albedo = c; o.rough = lerp(.62, .85, 1 - wear); o.metal = 0; o.ao = 1; o.param = 0; o.model = 0; o.emissive = 0; o.alpha = 1; if (gWeather.x > 0) wetten(o, gWeather.x, 0); return emit(o, i.wp, i.cur, i.prv, i.pos.xy);
}
PSOut PSApron(RV i) { float d = length(i.wp - gCamPos.xyz); return emit(shadeTerrain(i.wp, normalize(i.n), i.pos.xy, d), i.wp, i.cur, i.prv, i.pos.xy); }

// --- 호수 ---
TV VSWater(uint vid : SV_VertexID) { TV o; float2 q = float2(vid == 1 || vid == 2 || vid == 4 ? 1 : 0, vid == 2 || vid == 4 || vid == 5 ? 1 : 0); float3 wp = gWorld.x > .5 ? float3(lerp(-5700, 6500, q.x), 3.2, lerp(-5990, -900, q.y)) : float3(lerp(-1500, 20, q.x), 3.2, lerp(-1200, 1300, q.y)); o.wp = wp; o.pos = mul(float4(wp, 1), gViewProj); o.cur = mul(float4(wp, 1), gViewProjNJ); o.prv = mul(float4(wp, 1), gPrevVPNJ); return o; }
PSOut PSWater(TV i) {
    float t = gCamPos.w; float2 p = i.wp.xz; float dist = length(i.wp - gCamPos.xyz); float2 g = 0; float a = 1; float2x2 R = float2x2(.8, .6, -.6, .8); float2 q = p * .035; [unroll] for (int k = 0; k < 4; k++) { float2 u = q + gWind.xy * t * .02 * (k + 1); float e = .004; float h = tNoise.Sample(sAniso, u).r, hx = tNoise.Sample(sAniso, u + float2(e, 0)).r, hy = tNoise.Sample(sAniso, u + float2(0, e)).r; g += float2(h - hx, h - hy) * a; q = mul(q, R) * 2.3; a *= .75; }
    float depth = i.wp.y - hSample(p); clip(depth + .02); Surf s; float ns = 1.1 / (1 + dist * .004); s.n = normalize(float3(g.x * ns, 1, g.y * ns)); s.gn = float3(0, 1, 0); float sh = saturate(depth / 2.2); float foam = smoothstep(.16, .0, depth + .10 * tNoise.Sample(sWrap, p * .12 + t * .01).g - .05); s.albedo = lerp(lerp(float3(.085, .075, .045), float3(.012, .030, .030), sh), .55, foam * .55); s.rough = lerp(.05 + saturate(dist / 2500) * .16, .8, foam); s.metal = 0; s.ao = 1; s.param = 0; s.model = SM_WATER; s.emissive = 0; s.alpha = 1; return emit(s, i.wp, i.cur, i.prv, i.pos.xy);
}

// --- 풀: 컴퓨트로 포기를 고르고 버텍스 셰이더가 잎을 만든다 ---
struct Tuft { float3 p; float h; float2 dir; float tint; float kind; };
#ifdef GRASS_CS
AppendStructuredBuffer<Tuft> oTuft : register(u0); cbuffer GrassCB : register(b1) { float4 gCenter; float4 gFr[6]; }; // xy 격자 원점(셀), z 셀 크기, w 최대 거리
[numthreads(8, 8, 1)] void CSGrass(uint3 id : SV_DispatchThreadID) {
    float cs = gCenter.z; float2 c = gCenter.xy + float2(id.xy); float2 r = hash22(c * 1.37 + 11.3), r2 = hash22(c * 2.11 + 3.1); float2 p = (c + r) * cs; float2 v = p - gCamPos.xz; float d = length(v); if (d > gCenter.w) return; float keep = 1 - smoothstep(.35, 1, d / gCenter.w) * .72; if (r2.x > keep) return;
    float2 un = (p - NEAR_ORG + .5) / 2048; if (any(un < .01) || any(un > .99)) return; float z = tZone.SampleLevel(sClamp, un, 0) * 25; if (z < .62) return; float4 sp = tSplat.SampleLevel(sClamp, un, 0); if (max(sp.r, sp.g) > .30) return; float h = hSample(p); if (h < 3.7) return; float3 wp = float3(p.x, h - .015, p.y); [unroll] for (int k = 0; k < 5; k++) if (dot(gFr[k], float4(wp, 1)) < -.6) return;
    float2 e = float2(hSample(p + float2(1, 0)) - h, hSample(p + float2(0, 1)) - h); if (dot(e, e) > .55) return; float4 mac = tNoise.SampleLevel(sWrap, p * .0016, 0), md = tNoise.SampleLevel(sWrap, p * .011, 0), fi = tNoise.SampleLevel(sWrap, p * .07, 0); if (sp.a * .8 + sp.b * .75 > r2.y + .1) return; float mow = smoothstep(13, 19, z + (fi.r - .5) * 3); float len = lerp(.075, .20 + .28 * md.g, mow) * (.7 + .6 * r.x) * (1 - .4 * sp.b); if (z < 1.4) len *= .7;
    Tuft t; t.p = wp; t.h = len; float a = r.y * 6.2832; t.dir = float2(cos(a), sin(a)); t.tint = saturate((mac.r * .6 + md.r * .7 - .56) * 3.2) * .7 + (r2.y - .5) * .25; t.kind = d; oTuft.Append(t);
}
#endif
StructuredBuffer<Tuft> gTuft : register(t6);
struct GV { float4 pos : SV_Position; float3 wp : TEXCOORD0; float3 n : TEXCOORD1; float4 c : COLOR; float4 cur : TEXCOORD2; float4 prv : TEXCOORD3; };
GV VSGrass(uint vid : SV_VertexID, uint iid : SV_InstanceID) { // 잎 9장 x 삼각형 3개
    static const float2 P[9] = { float2(-1,0), float2(1,0), float2(-.75,.5), float2(1,0), float2(.75,.5), float2(-.75,.5), float2(-.75,.5), float2(.75,.5), float2(0,1) };
    Tuft t = gTuft[iid]; uint b = vid / 9; float2 q = P[vid % 9]; float2 r = hash22(float2(b * 3.7 + frac(t.p.x) * 17, frac(t.p.z) * 31 + b)); float2 r2 = hash22(r * 91 + b); float a = r.x * 6.2832; float2 d = float2(cos(a), sin(a)); float2 off = (hash22(r2 * 57 + 3) - .5) * .30; float h = t.h * (.55 + .75 * r2.x); float w = lerp(.0032, .0055, r2.y) * (1 + t.kind * .055) * (t.h > .12 ? 1.25 : 1); float lean = (.25 + .65 * r.y) * h; float y = q.y; float3 base = t.p + float3(off.x, 0, off.y); base.y += 0; float gst = tNoise.SampleLevel(sWrap, t.p.xz * .012 - gWind.xy * gCamPos.w * .07, 0).r; float2 wnd = gWind.xy * (gst * 1.6 - .45) * gWind.z * h * .8 + float2(sin(gCamPos.w * 3.1 + a * 5), cos(gCamPos.w * 2.7 + a * 3)) * h * .05;
    float2 pv = t.p.xz - gPlayer.xz; float pd = length(pv); float push = saturate(1 - pd / 2.2) * .5; float3 wp = base; wp.xz += (d * lean + wnd) * y * y + pv / max(pd, .1) * push * h * y; wp.y += h * y * (1 - .22 * y * r.y) * (1 - push * .6); float2 sd = float2(-d.y, d.x); wp.xz += sd * q.x * w;
    GV o; o.wp = wp; float3 n = normalize(float3(d.x * .45 + sd.x * q.x * .5, 1.0, d.y * .45 + sd.y * q.x * .5)); o.n = n; float3 g0 = lerp(float3(.070, .128, .022), float3(.125, .175, .038), r2.y), dr = float3(.24, .195, .085); float3 col = lerp(g0, dr, saturate(t.tint + (r2.x > .93 ? .7 : 0))); o.c = float4(col * lerp(.42, 1.12, y), lerp(.35, 1, y)); o.pos = mul(float4(wp, 1), gViewProj); o.cur = mul(float4(wp, 1), gViewProjNJ); o.prv = mul(float4(wp, 1), gPrevVPNJ); return o;
}
PSOut PSGrass(GV i) { Surf s; s.albedo = i.c.rgb; s.ao = i.c.a; s.n = normalize(i.n); s.gn = float3(0, 1, 0); s.rough = lerp(.55, .30, gWeather.x); s.metal = 0; s.param = .55; s.model = SM_FOLIAGE; s.emissive = 0; s.alpha = 1; return emit(s, i.wp, i.cur, i.prv, i.pos.xy); }
