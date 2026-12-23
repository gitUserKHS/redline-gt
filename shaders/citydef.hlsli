// 도시 공통: 좌표 변환, 도로 표, 가로등 배치, 높이맵 추적. src/city.cpp 와 같은 식을 쓴다
#ifndef CITYDEF_H
#define CITYDEF_H
cbuffer City : register(b5) { float4 cU[20]; float4 cV[20]; }; // x 위치, y 반폭, z 종류, w 가로등 어긋남
StructuredBuffer<uint> tNode : register(t28); Texture2D<float2> tCityH : register(t26); Texture2DArray<float> tCityVis : register(t27);
#define NI 19
#define NJ 17
#define CK .00359
#define CZ -1500.0
static const float2 CMAP_ORG = float2(-1408, -2908); static const float CMAP_SIZE = 2816;
float2 cWarp(float2 q) { return float2(q.x + 44 * sin(q.y * CK + .7) + 10 * sin(q.y * .0083 + 1.9 + q.x * .0011), CZ + q.y + 40 * sin(q.x * CK + 2.1) + 9 * sin(q.x * .0079 + .4 + q.y * .0012)); }
void cJac(float2 q, out float2 du, out float2 dv) { float a = 10 * cos(q.y * .0083 + 1.9 + q.x * .0011), b = 9 * cos(q.x * .0079 + .4 + q.y * .0012); du = float2(1 + a * .0011, 40 * CK * cos(q.x * CK + 2.1) + b * .0079); dv = float2(44 * CK * cos(q.y * CK + .7) + a * .0083, 1 + b * .0012); }
float2 cUnwarp(float2 p) { float2 q = float2(p.x, p.y - CZ); [unroll] for (int k = 0; k < 3; k++) { float2 e = p - cWarp(q), a, b; cJac(q, a, b); float d = a.x * b.y - b.x * a.y; q += float2(e.x * b.y - e.y * b.x, e.y * a.x - e.x * a.y) / d; } return q; }
int cNearU(float u) { int b = 0; float bd = 1e9; [loop] for (int i = 0; i < NI; i++) { float d = abs(u - cU[i].x); if (d < bd) { bd = d; b = i; } } return b; }
int cNearV(float v) { int b = 0; float bd = 1e9; [loop] for (int i = 0; i < NJ; i++) { float d = abs(v - cV[i].x); if (d < bd) { bd = d; b = i; } } return b; }
uint cArms(int i, int j) { return tNode[i * NJ + j]; } // 비트: 1 서 2 동 4 남 8 북
bool inCity(float2 q) { return q.x > -1268 && q.x < 1268 && q.y > -1118 && q.y < 1168; }
// 높이맵 광선 추적: 건물에 맞은 거리(-1 이면 하늘)
float cTrace(float3 o, float3 d, float tmax, int steps, float j) { float t = 2.0 + 2.0 * j; [loop] for (int i = 0; i < steps; i++) { float3 p = o + d * t; if (p.y > 290 || t > tmax) return -1; float2 uv = (p.xz - CMAP_ORG) / CMAP_SIZE; if (any(uv < 0) || any(uv > 1)) return -1; if (p.y < tCityH.SampleLevel(sPoint, uv, 0).x) return t; t += max(2.6, t * .13); } return -1; }
float cVis(float3 p) { float2 uv = (p.xz - CMAP_ORG) / CMAP_SIZE; float2 e = min(uv, 1 - uv); float w = saturate(min(e.x, e.y) * 30); if (w <= 0) return 1; float g = tCityH.SampleLevel(sClamp, uv, 0).y; float h = max(0, p.y - g); float s = h < 12 ? (h - 1.5) / 10.5 : h < 35 ? 1 + (h - 12) / 23 : h < 90 ? 2 + (h - 35) / 55 : 3 + (h - 90) / 90; s = clamp(s, 0, 4); int a = min((int)s, 3); float va = tCityVis.SampleLevel(sClamp, float3(uv, a), 0), vb = a == 3 ? 1 : tCityVis.SampleLevel(sClamp, float3(uv, a + 1), 0); return lerp(1, lerp(va, vb, s - a), w); }
#endif
