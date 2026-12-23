// 도시 빛: 최대 높이 피라미드로 정확히 추적하는 반사, 해 그림자 높이맵, 두 단계 조도 탐침 격자
#ifndef CITYGI_H
#define CITYGI_H
#include "citydef.hlsli"
Texture2D<float> tCityMax : register(t32); Texture2D<uint> tCityId : register(t33); StructuredBuffer<float4> tCityBox : register(t34); Texture2D<float> tCitySun : register(t35); Texture2D tCityAlb : register(t36);
struct BldG { float4 a, b, c, d; }; StructuredBuffer<BldG> tBldG : register(t37); // a: 층고 창폭비 창높이비 1층높이, b: 벽색 종류, c: 유리색 난수, d: 깊이 점등률 높이 바닥y
Texture3D tGI0[4] : register(t40); Texture3D tGI1[4] : register(t44);
#define CTX 2.75
#define GI0_N 96
#define GI1_N 128
#define GI_L 10
#define GI0_S 5.0
#define GI1_S 22.0
static const float GI_H[10] = { 1.2, 4, 8, 14, 22, 34, 52, 80, 130, 210 };
float giLayer(float h) { int k = 0; [unroll] for (int i = 1; i < 9; i++) k += h > GI_H[i]; return clamp(k + (h - GI_H[k]) / (GI_H[k + 1] - GI_H[k]), 0, 9); }
struct SHL { float3 c, x, y, z; float w; }; // c 평균 복사휘도, xyz 방향 1차 모멘트
SHL giFetch0(float3 q) { SHL s; float4 a = tGI0[0].SampleLevel(sWrap, q, 0); s.c = a.rgb; s.w = a.a; s.x = tGI0[1].SampleLevel(sWrap, q, 0).rgb; s.y = tGI0[2].SampleLevel(sWrap, q, 0).rgb; s.z = tGI0[3].SampleLevel(sWrap, q, 0).rgb; return s; }
SHL giFetch1(float3 q) { SHL s; float4 a = tGI1[0].SampleLevel(sClamp, q, 0); s.c = a.rgb; s.w = a.a; s.x = tGI1[1].SampleLevel(sClamp, q, 0).rgb; s.y = tGI1[2].SampleLevel(sClamp, q, 0).rgb; s.z = tGI1[3].SampleLevel(sClamp, q, 0).rgb; return s; }
SHL giSky() { SHL s; float3 u = shIrr(float3(0, 1, 0)), d = shIrr(float3(0, -1, 0)); s.c = (u + d) / (2 * PI); s.x = 0; s.y = (u - d) / (4 * PI); s.z = 0; s.w = 1; s.x = (shIrr(float3(1, 0, 0)) - shIrr(float3(-1, 0, 0))) / (4 * PI); s.z = (shIrr(float3(0, 0, 1)) - shIrr(float3(0, 0, -1))) / (4 * PI); return s; }
float giGround(float2 xz) { return tCityH.SampleLevel(sClamp, (xz - CMAP_ORG) / CMAP_SIZE, 0).y; }
SHL giFar(float3 p) { // 도시 전체 격자(22m)
    float2 u = (p.xz - CMAP_ORG) / CMAP_SIZE; float l = (giLayer(p.y - giGround(p.xz)) + .5) / GI_L; SHL s = giFetch1(float3(u, l)); float k = 1 / max(s.w, .04); s.c *= k; s.x *= k; s.y *= k; s.z *= k; return s; }
SHL giSample(float3 p) { // 가까운 격자(5m) + 먼 격자
    float2 u = (p.xz - CMAP_ORG) / CMAP_SIZE; float2 e = min(u, 1 - u); if (min(e.x, e.y) < .001) return giSky(); float l = (giLayer(p.y - giGround(p.xz)) + .5) / GI_L; SHL s = (SHL)0; float k;
    float2 d = abs(p.xz - gCamPos.xz) / (GI0_S * GI0_N * .5); float f = 1 - smoothstep(.72, .88, max(d.x, d.y)); SHL a = (SHL)0; [branch] if (f > 0) { a = giFetch0(float3(p.xz / (GI0_S * GI0_N), l)); f *= saturate(a.w * 4); } [branch] if (f < .999) { s = giFetch1(float3(u, l)); k = 1 / max(s.w, .04); s.c *= k; s.x *= k; s.y *= k; s.z *= k; } [branch] if (f > 0) { k = f / max(a.w, .04); s.c = s.c * (1 - f) + a.c * k; s.x = s.x * (1 - f) + a.x * k; s.y = s.y * (1 - f) + a.y * k; s.z = s.z * (1 - f) + a.z * k; }
    float ed = saturate(min(e.x, e.y) * 24); if (ed < 1) { SHL b = giSky(); s.c = lerp(b.c, s.c, ed); s.x = lerp(b.x, s.x, ed); s.y = lerp(b.y, s.y, ed); s.z = lerp(b.z, s.z, ed); } return s; }
float giE1(float c, float3 r, float3 n) { float l = length(r); if (l < 1e-6 || c < 1e-6) return max(c, 0); float q = .5 * (1 + dot(r, n) / l), k = min(l / c, .95), p = 1 + 2 * k, a = (1 - k) / (1 + k); return c * (a + (1 - a) * (p + 1) * pow(max(q, 1e-4), p)); }
float3 giIrr(SHL s, float3 n) { return PI * float3(giE1(s.c.r, float3(s.x.r, s.y.r, s.z.r), n), giE1(s.c.g, float3(s.x.g, s.y.g, s.z.g), n), giE1(s.c.b, float3(s.x.b, s.y.b, s.z.b), n)); } // 복사조도 (비선형 복원: 음수 없이 방향성이 살아 있다)
float3 giRad(SHL s, float3 d) { return max(s.c * .25, s.c + 1.9 * (s.x * d.x + s.y * d.y + s.z * d.z)); } // 거친 반사용 복사휘도
float citySunVis(float3 p) { float2 u = (p.xz - CMAP_ORG) / CMAP_SIZE; if (any(u < 0) || any(u > 1)) return 1; float s = tCitySun.SampleLevel(sClamp, u, 0); return smoothstep(-1.2, 1.2, p.y - s); }
// 건물 상자 둘(아랫단, 윗단)과 광선의 교점
bool cBox1(float2 o, float2 d, float oy, float dy, float2 h, float y0, float y1, inout float t, inout float3 n) { float3 O = float3(o, oy - (y0 + y1) * .5), D = float3(d, dy), H = float3(h, (y1 - y0) * .5); D = abs(D) < 1e-6 ? 1e-6 : D; float3 iv = 1 / D, a = -O * iv - H * abs(iv), b = -O * iv + H * abs(iv); float tn = max(a.x, max(a.y, a.z)), tf = min(b.x, min(b.y, b.z)); if (tn > tf || tn < 0 || tn >= t) return false; t = tn; n = tn == a.x ? float3(-sign(D.x), 0, 0) : tn == a.y ? float3(0, -sign(D.y), 0) : float3(0, 0, -sign(D.z)); return true; }
bool cBox(float3 o, float3 d, uint id, inout float t, out float3 n, out float2 uv, out float bw) {
    float4 A = tCityBox[id * 3], B = tCityBox[id * 3 + 1], C = tCityBox[id * 3 + 2]; float2 ax = A.zw, az = float2(-ax.y, ax.x), r = o.xz - A.xy; float2 O = float2(dot(r, ax), dot(r, az)), D = float2(dot(d.xz, ax), dot(d.xz, az)); n = 0; uv = 0; bw = 3; bool h = cBox1(O, D, o.y, d.y, B.xy, B.z - 6, B.z + C.z, t, n); float2 H = B.xy; if (C.z < B.w - .1 && cBox1(O, D, o.y, d.y, C.xy, B.z, B.z + B.w, t, n)) { h = true; H = C.xy; } if (!h) return false;
    float2 l = O + D * t; float s, L; if (n.z != 0 || n.x != 0) { if (n.x != 0) { s = H.y - l.y * n.x; L = 2 * H.y; } else { s = H.x + l.x * n.z; L = 2 * H.x; } float nb = max(1, round(L / C.w)); bw = L / nb; uv = float2(s / bw, o.y + d.y * t - B.z); } n = float3(n.x * ax.x + n.z * az.x, n.y, n.x * ax.y + n.z * az.y); n = n.y != 0 ? float3(0, sign(n.y), 0) : n; return true; }
// 돌려주는 값: 거리. id: -2 하늘, -1 땅, 그 외 건물 번호
float cHiz(float3 o, float3 d, float tmax, int steps, out int id, out float3 n, out float2 uv, out float bw) {
    id = -2; n = float3(0, 1, 0); uv = 0; bw = 3; float2 q0 = (o.xz - CMAP_ORG) / CTX, dq = d.xz / CTX; dq = abs(dq) < 1e-6 ? 1e-6 : dq; float2 iv = 1 / dq, st = dq > 0 ? 1 : 0; int lv = 1; float t = 0;
    [loop] for (int i = 0; i < steps; i++) { float2 q = q0 + dq * (t + .01); float sz = (float)(1u << lv); float2 c = floor(q / sz); if (any(q < 0) || any(q >= 1024)) return -1; float2 e = ((c + st) * sz - q0) * iv; float te = max(min(e.x, e.y), t + .01); float ya = o.y + d.y * t, yb = o.y + d.y * te, lo = min(ya, yb); float h = tCityMax.Load(int3(c, lv));
        if (lo > h) { t = te; lv = min(lv + 1, 6); if (t > tmax || (d.y > 0 && yb > 300)) return -1; } else if (lv > 0) lv--; else { uint k = tCityId.Load(int3(c, 0)); if (k != 65535) { float th = 1e9; if (cBox(o, d, k, th, n, uv, bw) && th < te + 3) { id = (int)k; return th; } } float g = tCityH.Load(int3(c, 0)).y; if (lo < g) { id = -1; n = float3(0, 1, 0); return d.y < -1e-4 ? clamp((g - o.y) / d.y, t, te) : t; } t = te; } }
    return -1; }
float3 kelvinG(float h) { return h < .45 ? float3(1, .74, .44) : h < .80 ? float3(1, .88, .70) : h < .95 ? float3(.80, .92, 1.05) : float3(.55, .75, 1.2); }
// 추적이 맞은 곳의 빛. E: 그곳의 간접 조도, lod 0 이면 창 하나하나, 1 이면 평균
float3 cityHitRad(float3 p, float3 d, int id, float3 n, float2 uv, float bw, float3 E, float lod) {
    float nl = saturate(dot(n, gSunDir.xyz)); float3 S = nl > 0 ? gSunCol.rgb * nl * citySunVis(p + n * 2.6 + float3(0, .5, 0)) : 0; float nt = gWeather.z, lampK = gWorld.y;
    if (id < 0) { float4 a = tCityAlb.SampleLevel(sClamp, (p.xz - CMAP_ORG) / CMAP_SIZE, 0); float3 al = a.rgb * a.rgb; return al / PI * (S + E + float3(1, .72, .42) * 6.5 * a.a * lampK); }
    if (n.y > .5) return .17 / PI * (S + E);
    BldG B = tBldG[id]; int st = (int)B.b.a; float3 wall = B.b.rgb * (st == 0 ? .5 : .86); float gh = B.a.w, flh = B.a.x; bool shop = uv.y < gh; float cov = shop ? .62 : B.a.y * B.a.z * .92, win = cov; float hr = .5, on = shop ? .86 : B.d.y; float2 cid = floor(float2(uv.x, (uv.y - gh) / flh)); 
    if (lod < 1) { float2 f = shop ? float2(frac(uv.x), uv.y / gh) : float2(frac(uv.x), frac((uv.y - gh) / flh)); float2 g = shop ? float2(.92, .68) : B.a.yz; float2 lo = float2((1 - g.x) * .5, shop ? .1 : (1 - g.y) * .55), hi = lo + g; float in_ = all(f > lo) && all(f < hi) ? 1 : 0; win = lerp(in_, cov, lod); float ry = shop ? 0 : 1 + cid.y; float rx = floor(cid.x / (st == 0 ? 3 : 1)); hr = hash21(float2(rx, ry) + B.c.a * 331); float lp = shop ? .86 : B.d.y; on = lerp(hr < lp * lerp(.45, 1, nt) ? 1 : 0, on, lod); }
    float3 c = wall / PI * (S + E + (uv.y < 11 ? float3(1, .72, .42) * 2.2 * (1 - uv.y / 11) * lampK : 0)); float3 lc = shop ? float3(1, .90, .74) : kelvinG(hr); float3 gl = st == 0 || st == 6 ? B.c.rgb : .05; float fr = .05 + .5 * pow(1 - saturate(dot(-d, n)), 4); float3 R = reflect(d, n); float3 sky = tEnv.SampleLevel(sClamp, float3(R.x, abs(R.y) + .08, R.z), 2.5).rgb; float up = saturate(.35 + R.y * 1.6) * saturate(.35 + p.y * .006); float3 refl = sky * up * lerp(fr, .5, st == 0 ? .7 : st == 6 ? .35 : 0) * (st == 0 || st == 6 ? .5 + gl : 1) + E / PI * .10 * gl; float3 lit = on * lc * lerp(.03, shop ? .55 : .26, nt); return lerp(c, refl + lit, win); }
#endif
