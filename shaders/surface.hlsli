// 픽셀 셰이더가 채운 Surf 를 G-버퍼 또는 (큐브맵용) 단순 조명 색으로 내보낸다
#include "common.hlsli"
#ifdef CUBEPASS
#include "citygi.hlsli"
struct PSOut { float4 c : SV_Target0; };
#else
struct PSOut { float4 g0 : SV_Target0; float4 g1 : SV_Target1; float4 g2 : SV_Target2; float2 mv : SV_Target3; float4 em : SV_Target4; };
#endif
PSOut emit(Surf s, float3 wp, float4 cur, float4 prv, float2 px) {
    PSOut o;
#ifdef CUBEPASS
    float3 v = normalize(gCamPos.xyz - wp); float nl = saturate(dot(s.n, gSunDir.xyz)); float3 sp = mul(float4(wp + s.gn * .15, 1), gCascade[2]).xyz; float2 uv = sp.xy * float2(.5, -.5) + .5; float sh = all(uv > 0) && all(uv < 1) ? tShadow.SampleCmpLevelZero(sShadow, float3(uv, 2), sp.z - .0003) : 1;
    bool city = gWorld.x > .5; SHL gi = (SHL)0; if (city) { gi = giSample(wp + s.n * 1.6); if (!(all(uv > 0) && all(uv < 1))) sh = citySunVis(wp + s.gn * 3); } float3 dif = s.albedo * (1 - s.metal); float3 c = dif / PI * (gSunCol.rgb * nl * sh + (city ? giIrr(gi, s.n) : shIrr(s.n)) * s.ao); float3 f0 = lerp(.04, s.albedo, s.metal); float3 r = reflect(-v, s.n); c += envBRDF(f0, s.rough, saturate(dot(s.n, v))) * (city ? lerp(tEnv.SampleLevel(sClamp, r, s.rough * 6).rgb * saturate(r.y * 3), giRad(gi, r), lerp(.35, 1, saturate(s.rough * 2))) : tEnv.SampleLevel(sClamp, r, s.rough * 6).rgb * (r.y > 0 ? 1 : .35)) * s.ao; if (s.model == SM_FOLIAGE) c += dif / PI * gSunCol.rgb * saturate(-dot(s.n, gSunDir.xyz)) * sh * .5; c += s.emissive; float4 f = fogEval(wp); o.c = float4(min(c * f.a + f.rgb, 4000), 1);
#else
    o.g0 = float4(s.albedo, s.ao); o.g1 = float4(octEnc(s.n), octEnc(s.gn)); o.g2 = float4(s.rough, s.metal, (s.model + .5) / 8.0, s.param);
    float2 a = cur.xy / cur.w, b = prv.xy / prv.w; o.mv = (a - b) * float2(.5, -.5); o.em = float4(s.emissive, 1);
#endif
    return o;
}
float3 unpackN(float2 t, float k) { float2 n = (t * 2 - 1) * k; return float3(n, sqrt(saturate(1 - dot(n, n)))); }
void wetten(inout Surf s, float wet, float puddle) { // 젖은 표면: 알베도 감소, 거칠기 감소, 고인 물은 평평한 법선
    float por = saturate((s.rough - .3) * 1.5) * (1 - s.metal); s.albedo *= lerp(1, .42, por * wet); s.rough = lerp(s.rough, .22, wet * .72); s.rough = lerp(s.rough, .035, puddle); s.n = normalize(lerp(s.n, s.gn, max(puddle * .985, wet * .35))); s.ao = lerp(s.ao, 1, puddle);
}
float3 rainRipple(float2 p, float t) { // 빗방울 동심원 법선 교란
    float2 g = 0; [unroll] for (int k = 0; k < 2; k++) { float2 q = p * (k ? 5.3 : 3.7) + k * 7.1; float2 i = floor(q), f = frac(q) - .5; float2 h = hash22(i + k * 31); float ph = frac(t * (1.1 + h.x * .6) + h.y); float2 c = f - (h - .5) * .55; float r = length(c); float w = sin((r - ph * .42) * 72) * exp(-sq((r - ph * .42) * 17)) * (1 - ph); g += c / max(r, 1e-3) * w; } return float3(g.x, 0, g.y);
}
