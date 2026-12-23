// 공통 상수, 샘플러, BRDF, 그림자, 안개
#ifndef COMMON_H
#define COMMON_H
#define PI 3.14159265
cbuffer Frame : register(b0) {
    float4x4 gView, gProj, gViewProj, gViewProjNJ, gPrevVPNJ, gInvViewProj, gCascade[4];
    float4 gCamPos;    // xyz, w=시간
    float4 gSunDir;    // xyz=태양을 향하는 방향, w=태양 원반 세기
    float4 gSunCol;    // 지표 직사 조도
    float4 gCascSplit; float4 gCascTexel;  // 각 단계의 끝 거리 / 텍셀 월드 크기
    float4 gScreen;    // w,h,1/w,1/h (내부 해상도)
    float4 gJitter;    // 현재 xy, 이전 zw (NDC)
    float4 gWeather;   // 젖음, 비, 밤, 프레임번호
    float4 gFog;       // 밀도, 높이감쇠, 기준높이, 에어로졸 비등방성
    float4 gWind;      // xy 방향, z 세기, w dt
    float4 gPlayer;    // 플레이어 차 위치, w=동적 큐브맵 사용
    float4 gSH[9];
    float4 gMisc;      // x 노출, y 이전 노출, z 근평면, w 렌더 목적(0 화면 1 큐브 2 임포스터)
    float4 gTrackInfo; // x 길이, y 그리드 밝기, z 출발등 상태, w 조명탑 점등
    float4 gWorld;     // x 도시 월드, y 거리 조명 세기, z 지난 하늘이 남은 정도
};
SamplerState sAniso : register(s0); SamplerState sClamp : register(s1); SamplerState sPoint : register(s2); SamplerComparisonState sShadow : register(s3); SamplerState sWrap : register(s4);
Texture2DArray<float> tShadow : register(t16); TextureCube tEnv : register(t17); TextureCube tDynEnv : register(t18); Texture2D tNoise : register(t19); Texture2D<float> tNearH : register(t20); Texture2D<float> tFarH : register(t21); Texture2D tSplat : register(t22); Texture2D<float> tZone : register(t23); Texture3D tFroxel : register(t24); TextureCube tSkyHi : register(t25); TextureCube tSkyOld : register(t29);

float sq(float x) { return x * x; } float lum(float3 c) { return dot(c, float3(.2126, .7152, .0722)); }
float ign(float2 p, float f) { p += 5.588238 * fmod(f, 64); return frac(52.9829189 * frac(dot(p, float2(.06711056, .00583715)))); }
float hash11(float p) { p = frac(p * .1031); p *= p + 33.33; p *= p + p; return frac(p); }
float hash21(float2 p) { float3 q = frac(p.xyx * .1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
float2 hash22(float2 p) { float3 q = frac(p.xyx * float3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return frac((q.xx + q.yz) * q.zy); }
float3 hash33(float3 p) { p = frac(p * float3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return frac((p.xxy + p.yxx) * p.zyx); }
float vnoise(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(hash21(i), hash21(i + float2(1, 0)), f.x), lerp(hash21(i + float2(0, 1)), hash21(i + 1), f.x), f.y); }
float fbm(float2 p) { float s = 0, a = .5; [unroll] for (int i = 0; i < 4; i++) { s += a * vnoise(p); p = mul(p, float2x2(1.6, 1.2, -1.2, 1.6)); a *= .5; } return s; }
float2 octEnc(float3 n) { n /= abs(n.x) + abs(n.y) + abs(n.z); float2 o = n.xy; if (n.z < 0) o = (1 - abs(n.yx)) * (n.xy >= 0 ? 1.0 : -1.0); return o; }
float3 octDec(float2 f) { float3 n = float3(f, 1 - abs(f.x) - abs(f.y)); float t = saturate(-n.z); n.xy += n.xy >= 0 ? -t : t; return normalize(n); }
float linZ(float d) { return gMisc.z / max(d, 1e-7); }
float3 worldFromDepth(float2 uv, float d) { float4 h = mul(float4(uv.x * 2 - 1, 1 - uv.y * 2, max(d, 1e-7), 1), gInvViewProj); return h.xyz / h.w; }
float3x3 onb(float3 n) { float s = n.z >= 0 ? 1.0 : -1.0, a = -1 / (s + n.z), b = n.x * n.y * a; return float3x3(float3(1 + s * n.x * n.x * a, s * b, -s * n.x), float3(b, s + n.y * n.y * a, -n.y), n); }

// --- BRDF ---
float D_GGX(float nh, float a) { float a2 = a * a, d = (nh * a2 - nh) * nh + 1; return a2 / (PI * d * d + 1e-7); }
float V_Smith(float nv, float nl, float a) { float a2 = a * a; float v = nl * sqrt(nv * nv * (1 - a2) + a2), l = nv * sqrt(nl * nl * (1 - a2) + a2); return .5 / max(v + l, 1e-5); }
float3 F_Schlick(float3 f0, float vh) { float f = pow(saturate(1 - vh), 5); return f + f0 * (1 - f); }
float3 envBRDF(float3 f0, float rough, float nv) { float4 c0 = float4(-1, -.0275, -.572, .022), c1 = float4(1, .0425, 1.04, -.04); float4 r = rough * c0 + c1; float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y; float2 ab = float2(-1.04, 1.04) * a + r.zw; return f0 * ab.x + ab.y * saturate(50 * f0.g); }
float3 shIrr(float3 n) { // 복사조도/PI 가 아닌 복사조도
    return max(0, gSH[0].rgb + gSH[1].rgb * n.y + gSH[2].rgb * n.z + gSH[3].rgb * n.x + gSH[4].rgb * (n.x * n.y) + gSH[5].rgb * (n.y * n.z) + gSH[6].rgb * (3 * n.z * n.z - 1) + gSH[7].rgb * (n.x * n.z) + gSH[8].rgb * (n.x * n.x - n.y * n.y));
}
struct Surf { float3 albedo; float ao; float3 n, gn; float rough, metal, param; int model; float3 emissive; float alpha; };
#define SM_DEFAULT 0
#define SM_FOLIAGE 1
#define SM_PAINT 2
#define SM_WATER 3

// --- 태양 그림자: 회전 보겔 디스크 PCF ---
float shadowCascade(int c, float3 wp, float3 gn, float r, float2 rot, int taps) {
    float t = gCascTexel[c]; float3 p = wp + gn * t * 1.6; float3 s = mul(float4(p, 1), gCascade[c]).xyz; float2 uv = s.xy * float2(.5, -.5) + .5; if (any(uv < .002) || any(uv > .998) || s.z > 1) return 1; float a = 0;
    [loop] for (int i = 0; i < taps; i++) { float q = sqrt((i + .5) / taps), th = i * 2.39996; float2 o = float2(cos(th), sin(th)) * q; o = float2(o.x * rot.x - o.y * rot.y, o.x * rot.y + o.y * rot.x); a += tShadow.SampleCmpLevelZero(sShadow, float3(uv + o * r / 2048, c), s.z - .00004 * (c + 1)); } return a / taps;
}
float sunShadow(float3 wp, float3 gn, float viewZ, float2 px, int taps) {
    if (viewZ > gCascSplit.w) return 1; int c = viewZ < gCascSplit.x ? 0 : viewZ < gCascSplit.y ? 1 : viewZ < gCascSplit.z ? 2 : 3; float n = ign(px, gWeather.w); float2 rot; sincos(n * 6.2832, rot.y, rot.x);
    float prev = c ? gCascSplit[c - 1] : 0, w = (viewZ - prev) / (gCascSplit[c] - prev); if (c < 3 && w > .85 && ign(px + 17, gWeather.w) < (w - .85) / .15) c++; // 단계 경계는 디더로 섞는다
    float rad = c == 0 ? 3.2 : c == 1 ? 2.2 : 1.5; float s = shadowCascade(c, wp, gn, rad, rot, taps); return c == 3 ? lerp(s, 1, saturate(w * 4 - 3)) : s;
}
float cloudShadow(float3 wp) { float2 p = wp.xz + gSunDir.xz / max(gSunDir.y, .15) * (900 - wp.y); float n = tNoise.SampleLevel(sWrap, p / 5200 + gCamPos.w * .0004, 2).r; return lerp(1, smoothstep(.36, .60, n) * .75 + .25, saturate(gFog.w)); }

// --- 거리 안개 / 대기 원근 ---
float3 skyAmbientDir(float3 d) { return tEnv.SampleLevel(sClamp, float3(d.x, max(d.y, .03), d.z), 4.5).rgb; }
#define FROXEL_FAR 400.0
#define FROXEL_NEAR 0.5
float4 fogEvalFrom(float3 wp, float start) { // rgb 산란광, a 투과율. start 미터 이후 구간만
    float3 v = wp - gCamPos.xyz; float d = length(v); v /= d; float len = max(0, d - start); if (len <= 0) return float4(0, 0, 0, 1); float h0 = gCamPos.y + v.y * start - gFog.z, k = gFog.y; float dy = v.y * len; float od = gFog.x * exp(-k * max(h0, -20)) * len * (abs(k * dy) > 1e-3 ? (1 - exp(-k * dy)) / (k * dy) : 1);
    float3 ray = float3(.55, 1.05, 2.1) * len * 1.15e-5 * exp(-max(h0, 0) * 1.2e-4); float3 T = exp(-min(od + ray, 20)); float3 amb = skyAmbientDir(v); float g = .70, m = dot(v, gSunDir.xyz); float ph = (1 - g * g) / (4 * PI * pow(1 + g * g - 2 * g * m, 1.5)); float3 ins = amb * .95 + gSunCol.rgb * ph * .06; return float4(ins * (1 - T), dot(T, .3333));
}
float4 fogEval(float3 wp) { return fogEvalFrom(wp, 0); }
float3 applyFog(float3 c, float3 wp, float2 uv, float viewZ) {
    float4 f = fogEvalFrom(wp, gMisc.w < .5 ? FROXEL_FAR : 0); c = c * f.a + f.rgb;
    if (gMisc.w < .5) { float w = saturate(log2(max(viewZ, FROXEL_NEAR) / FROXEL_NEAR) / log2(FROXEL_FAR / FROXEL_NEAR)); float4 fr = tFroxel.SampleLevel(sClamp, float3(uv, w), 0); c = c * fr.a + fr.rgb; } return c;
}
#endif
