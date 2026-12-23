// 도시 간접광: 해 그림자 높이맵과 조도 탐침 격자를 몇 프레임에 나눠 갱신한다
#include "common.hlsli"
#include "citygi.hlsli"
struct Probe { float4 c, x, y, z, k; }; // k: 칸 번호 xy, 누적 수
cbuffer GiCB : register(b1) { int4 gA; int4 gB; float4 gC; }; // gA: 시작 칸 xy, 단계, 광선 수 ; gB: 타일 시작, -, 전체 갱신, 프레임 ; gC: 최소 혼합률
RWTexture2D<float> oSun : register(u0); RWTexture3D<float4> oGI[4] : register(u1); RWStructuredBuffer<Probe> oPr : register(u5); 
#ifdef GIFAR
#define oFar oPr
#else
RWStructuredBuffer<Probe> oFar : register(u6);
#endif
[numthreads(8, 8, 1)] void CSSunMap(uint3 id : SV_DispatchThreadID) { // 이 자리에서 해가 보이기 시작하는 높이
    int2 px = int2(id.x, id.y + gB.x); float3 L = gSunDir.xyz; float g = tCityH.Load(int3(px, 0)).y; if (L.y < .02) { oSun[px] = 1e4; return; } float hl = max(length(L.xz), 1e-3); float2 dv = L.xz / hl; float tn = L.y / hl; float2 p = px + .5; float s = g; float t = 1.0; [loop] for (int i = 0; i < 64; i++) { float2 q = p + dv * t; if (any(q < 0) || any(q >= 1024)) break; float h = tCityH.Load(int3(q, 0)).x; s = max(s, h - t * CTX * tn); if (290 - t * CTX * tn < s) break; t += max(.8, t * .055); } oSun[px] = s; }
float3 fib(int i, int n) { float z = 1 - (2 * i + 1.0) / n, r = sqrt(saturate(1 - z * z)), a = i * 2.39996323; return float3(r * cos(a), r * sin(a), z); }
[numthreads(4, 4, 1)] void CSProbe(uint3 gid : SV_GroupID, uint3 tid : SV_GroupThreadID) {
    bool nearL = gA.z == 0; int N = nearL ? GI0_N : GI1_N; float S = nearL ? GI0_S : GI1_S; int T = N / 4; int k = (int)gid.x + gB.x; int per = T * T * GI_L; k %= per; int lay = k % GI_L; k /= GI_L; int2 i2 = int2(k % T, k / T) * 4 + int2(tid.xy); int2 cell = i2; float2 xz; if (nearL) { cell = gA.xy + (((i2 - gA.xy) % N) + N) % N; xz = (cell + .5) * S; } else xz = CMAP_ORG + (i2 + .5) * S; uint3 o = uint3(i2, lay); uint bi = (lay * N + i2.y) * N + i2.x;
    float2 u = (xz - CMAP_ORG) / CMAP_SIZE; float2 hh = tCityH.SampleLevel(sPoint, u, 0); float3 P = float3(xz.x, hh.y + GI_H[lay], xz.y); bool in_ = P.y < hh.x - .2 && hh.x > hh.y + 2; if (in_ && any(u < 0)) in_ = false; if (in_) { oGI[0][o] = 0; oGI[1][o] = 0; oGI[2][o] = 0; oGI[3][o] = 0; Probe z = (Probe)0; oPr[bi] = z; return; }
    Probe pr = oPr[bi]; if (any(pr.k.xy != (float2)cell) || gB.z > 1) pr.k = 0; int R = gA.w; float3 rr = hash33(float3(bi % 977, bi / 977, gB.w % 1024) + .5); float3x3 M = onb(normalize(float3(rr.x * 2 - 1, rr.y * 2 - 1, rr.z * 2 - 1) + 1e-3)); float3 c = 0, x = 0, y = 0, z = 0; float sk = saturate(.25 + 1);
    [loop] for (int i = 0; i < R; i++) { float3 d = mul(fib(i, R), M); int id; float3 n; float2 uv; float bw; float t = cHiz(P, d, 1400, 34, id, n, uv, bw); float3 L; if (id == -2) { L = tEnv.SampleLevel(sClamp, float3(d.x, max(d.y, .02), d.z), 4).rgb; L = lerp(L, lum(L), .22); }
        else { float3 h = P + d * t; float3 q = h + n * 6; float2 uq = (q.xz - CMAP_ORG) / GI1_S; int2 ci = clamp((int2)uq, 0, GI1_N - 1); float gy = tCityH.SampleLevel(sPoint, (q.xz - CMAP_ORG) / CMAP_SIZE, 0).y; int li = (int)(giLayer(q.y - gy) + .5); Probe f = oFar[(li * GI1_N + ci.y) * GI1_N + ci.x]; float3 E = 0; if (f.k.z > 0) { SHL s; s.c = f.c.rgb; s.x = f.x.rgb; s.y = f.y.rgb; s.z = f.z.rgb; s.w = 1; E = giIrr(s, n); } else E = shIrr(n) * .3; L = cityHitRad(h, d, id, n, uv, bw, E, 1); if (gFog.x > .0008) { float3 sky = gSH[0].rgb / PI; L = lerp(sky, L, exp(-t * gFog.x)); } }
        L = min(L, 60); c += L; x += L * d.x; y += L * d.y; z += L * d.z; }
    float iv = 1.0 / R; c *= iv; x *= iv; y *= iv; z *= iv; float n1 = min(pr.k.z + 1, 200); float a = max(1 / n1, gC.x); pr.c = lerp(pr.c, float4(c, 1), a); pr.x = lerp(pr.x, float4(x, 0), a); pr.y = lerp(pr.y, float4(y, 0), a); pr.z = lerp(pr.z, float4(z, 0), a); pr.k = float4(cell, n1, 0); oPr[bi] = pr; oGI[0][o] = float4(pr.c.rgb, 1); oGI[1][o] = pr.x; oGI[2][o] = pr.y; oGI[3][o] = pr.z;
}
