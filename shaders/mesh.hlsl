// 범용 메시: 차량, 시설물, 식생, 인스턴싱, 그림자, 임포스터 베이크
#include "surface.hlsli"
cbuffer Object : register(b1) { float4x4 oWorld, oPrev; float4 oTint; float4 oParam; }; // oParam: x 손상/흙, y 페인트 무늬, z 번호, w 발광 배율
cbuffer Material : register(b2) {
    float4 mBase; float4 mBase2;   // rgb, a
    float4 mPBR;                   // 거칠기, 금속, 클리어코트, 투과
    float4 mEmis;                  // rgb, a=배율 소스(0 항상 1 oParam.w)
    float4 mUV;                    // 배율 xy, 노멀 세기, 알파 컷
    uint4 mFlags;                  // x 비트플래그, y 모델, z 광고 행, w -
};
#define MF_ALBEDO 1
#define MF_NORMAL 2
#define MF_ROUGH 4
#define MF_WORLDUV 8
#define MF_VCAO 16
#define MF_PAINT 32
#define MF_TINT 64
#define MF_WET 128
#define MF_FENCE 256
#define MF_NOISE 512
#define MF_VCCOL 1024
#define MF_SCREEN 16384
#define MF_PLATE 32768
#define MF_CARDIRT 2048
#define MF_ADROW 4096
#define MF_BRUSHED 8192
#define MF_SIGNAL 65536
#define MF_BONUS 131072
#define MF_LAMPH 262144
#define MF_LAMPT 524288
#define MF_CIVPLATE 1048576
Texture2D tAlb : register(t0); Texture2D tNrm : register(t1); Texture2D tRgh : register(t2); Texture2D tDigits : register(t3); Texture2DArray tImpC : register(t4); Texture2DArray tImpN : register(t5);
struct VIn { float3 p : POSITION; float4 n : NORMAL; float4 t : TANGENT; float2 uv : TEXCOORD; float4 c : COLOR;
#ifdef INSTANCED
    float4 i0 : INST0; float4 i1 : INST1; float4 i2 : INST2; float4 j0 : INST3; float4 j1 : INST4; float4 j2 : INST5; float4 it : INST6; float4 ex : INST7;
#endif
};
float3 leafTint(float hue, float t) { return lerp(float3(.74, .80, .80), float3(1.12, 1.02, .80), hue) * lerp(float3(.62, .66, .66), float3(.98, .92, .78), t); } // 카드마다, 나무마다 조금씩 다른 잎색
struct V2P { float4 pos : SV_Position; float3 wp : TEXCOORD0; float3 n : TEXCOORD1; float4 t : TEXCOORD2; float2 uv : TEXCOORD3; float4 c : COLOR0; float4 cur : TEXCOORD4; float4 prv : TEXCOORD5; float3 op : TEXCOORD6; float4 tint : COLOR1; float3 on : TEXCOORD7; nointerpolation float2 fade : TEXCOORD8; };
#ifdef FOLIAGE
StructuredBuffer<float4> tCards : register(t7); // 잎 카드 중심, w: 순서 0..1
#endif
float3 windOff(float3 wp, float w, float hue) { float t = gCamPos.w; float g = tNoise.SampleLevel(sWrap, wp.xz * .004 - gWind.xy * t * .035, 0).r; float a = (g * 1.4 - .3) * gWind.z; float3 o = float3(gWind.x, 0, gWind.y) * a * .35; o += float3(sin(t * 2.1 + wp.x * .8 + hue * 9), .5 * sin(t * 2.7 + wp.z * .9 + hue * 5), cos(t * 1.8 + wp.y * .7)) * .035 * (gWind.z + .3); return o * w; }
V2P VSMain(VIn v, uint vid : SV_VertexID) {
    V2P o; float3 wp, pp, n, t;
#ifdef FOLIAGE // tint: x 남길 잎의 비율, y 임포스터로 넘어가는 정도, z 카드 표 시작, w 색조
    { float f = v.it.x; if (v.uv.x >= 8) { float q = floor(v.uv.x * .5); v.uv.x -= q * 2; float4 cc = tCards[(uint)(v.it.z + q - 3.5)]; float k = saturate((f * 1.15 - cc.w) / .15); v.p = cc.xyz + (v.p - cc.xyz) * (k * min(1.9, pow(f, -.42))); v.c.a = 1; } else { v.p -= v.n.xyz * (v.c.b * .25 * .97 * (1 - saturate((f * 1.15 - v.c.a) / .15))); v.c.b = .5; v.c.a = 0; } }
#endif
#ifdef INSTANCED
    float4 p = float4(v.p, 1); wp = float3(dot(p, v.i0), dot(p, v.i1), dot(p, v.i2)); pp = float3(dot(p, v.j0), dot(p, v.j1), dot(p, v.j2)); n = float3(dot(v.n.xyz, v.i0.xyz), dot(v.n.xyz, v.i1.xyz), dot(v.n.xyz, v.i2.xyz)); t = float3(dot(v.t.xyz, v.i0.xyz), dot(v.t.xyz, v.i1.xyz), dot(v.t.xyz, v.i2.xyz)); o.tint = v.it; o.fade = v.ex.xy;
#else
    wp = mul(float4(v.p, 1), oWorld).xyz; pp = mul(float4(v.p, 1), oPrev).xyz; n = mul(v.n.xyz, (float3x3)oWorld); t = mul(v.t.xyz, (float3x3)oWorld); o.tint = oTint; o.fade = float2(0, 1);
#endif
#ifdef FOLIAGE
    if (gMisc.w < 1.5) { float3 w = windOff(wp, v.c.g, v.c.b); wp += w; pp += w; }
#endif
    o.wp = wp; o.n = n; o.t = float4(t, v.t.w < 0 ? -1 : 1); o.uv = v.uv; o.c = v.c; o.pos = mul(float4(wp, 1), gViewProj); o.cur = mul(float4(wp, 1), gViewProjNJ); o.prv = mul(float4(pp, 1), gPrevVPNJ); o.op = v.p; o.on = v.n.xyz; return o;
}
float fenceAlpha(float2 uv, float w) { float2 q = uv * float2(1, 1); float2 r = float2(q.x + q.y, q.x - q.y) * 9.5; float2 f = abs(frac(r) - .5); float2 fw = fwidth(r); float th = .038; float2 a = saturate((f - (.5 - th)) / max(fw, 1e-3) + .5); float cov = saturate(max(a.x, a.y)); float avg = 2 * th * 2; return lerp(cov, avg, saturate(max(fw.x, fw.y) * 1.6 - .3)); }
#ifdef SHADOW
void PSShadow(V2P i) {
#ifdef ALPHATEST
    float a = (mFlags.x & MF_FENCE) ? fenceAlpha(i.uv, 0) * .6 : tAlb.Sample(sWrap, i.uv * mUV.xy).a; // 그림자에는 비등방 필터가 필요 없다 clip(a - max(.30, mUV.w * .8));
#endif
}
#else
// 도장 무늬(오브젝트 공간): 1 센터 듀얼 스트라이프, 2 하부 투톤, 3 사선 스우시, 4 뒤쪽 색 분할, 5 체커 페이드
float paintMask(float3 p, float3 n, float id) {
    if (id < .5) return 0; float aa = .0025; if (id < 1.5) { float x = abs(p.x); return smoothstep(.10, .10 + aa, x) * (1 - smoothstep(.30, .30 + aa, x)) * step(.35, n.y + saturate(abs(n.z) - .55)); }
    if (id < 2.5) return 1 - smoothstep(0, aa, p.y - (.50 + .055 * p.z + .02 * sin(p.z * 2))); if (id < 3.5) { float d = p.y - .30 - .34 * (p.z + .3) - .35 * sq(max(0, p.z)); float a = smoothstep(0, aa, d + .20) * (1 - smoothstep(0, aa, d)); float b = smoothstep(0, aa, d + .30) * (1 - smoothstep(0, aa, d + .24)); return saturate(a + b); }
    if (id < 4.5) return smoothstep(0, aa, -(p.z + .35 + (p.y - .5) * .75)); float2 q = float2(p.z * 1.0 + p.y * .4, p.y) * 9; float f = saturate((-p.z + .2) * .8); return step(hash21(floor(q)), f) * step(.02, f);
}
#if !defined(INSTANCED) && !defined(SHADOW)
// 계기판: 회전수 막대, 속도, 기어. oParam.w = 속도*10 + 기어 + 회전수 비율(소수부)
float digit(float n, float2 q) { return all(q > 0) && all(q < 1) ? tDigits.SampleLevel(sClamp, float2((n + clamp(q.x, .02, .98)) / 10, q.y), 0).r : 0; }
float3 dash(float3 p, float3 n) {
    if (n.z > -.5) return 0; float v = oParam.w, sp = floor(v / 10), gr = floor(v - sp * 10), rp = frac(v); float3 bg = float3(.010, .018, .030);
    if (p.x > -.2) { float2 q = float2(p.x / .24 + .5, frac(p.y * 10)); float3 c = bg * 1.5; float g = step(.93, frac(q.x * 6)) * .4 + step(.9, q.y) * .3; float cur = .5 + .22 * sin(q.x * 9 + 1) + .1 * sin(q.x * 23); c += float3(.05, .35, .6) * g * .15 + float3(.9, .08, .06) * smoothstep(.06, .0, abs(q.y - cur)); return c * 1.6; }
    float2 q = float2((p.x + .36) / .22 + .5, 0); float yc = asfloat(mFlags.w); q.y = .5 - (p.y - yc) / .07; float3 c = bg; float on = step(q.x, .04 + .92 * rp) * step(.04, q.x) * step(q.x, .96) * step(.08, q.y) * step(q.y, .24) * step(.12, frac(q.x * 30)); float gh = step(.04, q.x) * step(q.x, .96) * step(.08, q.y) * step(q.y, .24) * .06; float3 rc = q.x > .86 ? float3(1, .06, .04) : q.x > .68 ? float3(1, .62, .06) : float3(.10, .9, .35); c += rc * max(on, gh) * 1.1;
    float2 dq = (q - float2(.42, .32)) / float2(.17, .62); c += digit(gr, dq) * float3(1, 1, 1);
    float3 d = float3(floor(sp / 100), floor(fmod(sp, 100) / 10), fmod(sp, 10)); [unroll] for (int k = 0; k < 3; k++) { if (k == 0 && sp < 100) continue; if (k == 1 && sp < 10) continue; float2 e = (q - float2(.68 + k * .09, .44)) / float2(.085, .36); c += digit(d[k], e) * float3(.75, .88, 1) * .9; }
    c += float3(.1, .35, .8) * step(.06, q.x) * step(q.x, .30) * step(.46, q.y) * step(q.y, .52); c += float3(.3, .32, .36) * step(.06, q.x) * step(q.x, .22) * step(.62, q.y) * step(q.y, .68) + float3(.3, .32, .36) * step(.06, q.x) * step(q.x, .26) * step(.78, q.y) * step(q.y, .84); return c * 1.6;
}
#endif
PSOut PSMain(V2P i, bool ff : SV_IsFrontFace) {
    Surf s; uint F = mFlags.x; float2 uv = i.uv * mUV.xy; if (F & MF_WORLDUV) { float3 an = abs(normalize(i.n)); uv = (an.y > max(an.x, an.z) ? i.wp.xz : an.x > an.z ? float2(i.wp.z, -i.wp.y) : float2(i.wp.x, -i.wp.y)) * mUV.xy; } if (F & MF_ADROW) uv.y = (mFlags.z + saturate(i.uv.y)) / 8.0;
    float4 b = mBase; float a = 1; if (F & MF_ALBEDO) { float4 t = tAlb.Sample(sAniso, uv); b.rgb *= t.rgb; a = t.a; } if (F & MF_TINT) b.rgb = lerp(b.rgb, b.rgb * i.tint.rgb, i.c.a > .5 ? 1 : 0); if (F & MF_VCCOL) b.rgb *= i.c.rgb;
#ifdef ALPHATEST
    float dist = length(i.wp - gCamPos.xyz); if (F & MF_FENCE) { a = fenceAlpha(i.uv, 0); clip(a - (.02 + .96 * ign(i.pos.xy, gWeather.w))); }
    else { float cut = mUV.w; float2 dx = ddx(uv * 1024), dy = ddy(uv * 1024); float m = max(0, .5 * log2(max(dot(dx, dx), dot(dy, dy)))); 
#ifdef FOLIAGE // 작게 보일 때도 잎 사이가 비치도록: 한두 단계 선명한 알파를 쓰고, 문턱을 넓게 흔들어 TAA 가 이어 붙이게 한다
        if (m > .5) { float af = tAlb.SampleBias(sAniso, uv, -1.6).a; float w = saturate(m * .4); a = lerp(a, af * (1 + .10 * m), w); clip(a - lerp(cut, .10 + .80 * ign(i.pos.xy, gWeather.w), w)); } else clip(a - cut * lerp(.75, 1.25, ign(i.pos.xy, gWeather.w)));
#else
        a *= 1 + m * .22; clip(a - cut * lerp(.75, 1.25, ign(i.pos.xy, gWeather.w)));
#endif
 }
#endif
    float3 gn = normalize(i.n); float3 n = gn; s.rough = mPBR.x; s.metal = mPBR.y; s.ao = 1; s.param = 0; s.model = (int)mFlags.y; s.emissive = mEmis.rgb * (mEmis.a > .5 ? i.tint.a : 1); s.alpha = 1;
#ifdef FOLIAGE
    float3 V = normalize(gCamPos.xyz - i.wp); // 카드 앞뒷면에 상관없이 수관 바깥쪽 법선을 유지
#else
    if (!ff) { n = -n; gn = -gn; }
#endif
    if (F & MF_NORMAL) { float3 T = normalize(i.t.xyz - gn * dot(i.t.xyz, gn) + 1e-6), B = cross(gn, T) * i.t.w; if (F & MF_WORLDUV) { float3 an = abs(gn); if (an.y > max(an.x, an.z)) { T = float3(1, 0, 0); B = float3(0, 0, 1); } else if (an.x > an.z) { T = float3(0, 0, 1); B = float3(0, -1, 0); } else { T = float3(1, 0, 0); B = float3(0, -1, 0); } T = normalize(T - gn * dot(T, gn)); B = normalize(B - gn * dot(B, gn)); } float3 m = unpackN(tNrm.Sample(sAniso, uv).xy, mUV.z); n = normalize(T * m.x + B * m.y + n * m.z); }
    if (F & MF_ROUGH) { float2 r = tRgh.Sample(sAniso, uv).xy; s.rough = saturate(s.rough * r.x * 1.15); s.ao = r.y; } if (F & MF_VCAO) s.ao *= i.c.r;
    if (F & MF_SIGNAL) { int id = i.c.g < .3 ? 0 : i.c.r > .5 ? 1 : 2; bool on = abs(i.tint.a - id) < .5; s.emissive = i.c.rgb * i.c.rgb * (on ? lerp(9, 5, gWeather.z) : .015); }
    if (F & MF_BONUS) { float2 q = float2(i.op.x / 2.6 + .5, (i.op.y - .75) / 1.5); float e = min(min(q.x, 1 - q.x) * 2.6, min(q.y, 1 - q.y) * 1.5); float st = step(.5, frac(q.x * 5 - q.y * 1.6 + gCamPos.w * .6)); float ch = step(abs(abs(frac(q.x * 3) - .5) * 1.0 + abs(q.y - .5) * .9 - .42), .09); s.emissive = (step(e, .07) * float3(.05, .9, 1.4) + ch * float3(1.3, .5, .05) * (.35 + .65 * st)) * lerp(1.6, 1.1, gWeather.z); }
    if (F & (MF_LAMPH | MF_LAMPT)) { float L = floor(i.tint.a + .5), ind = floor(L / 256); L -= ind * 256; float tl = floor(L / 16), hd = L - tl * 16; s.emissive = mEmis.rgb * ((F & MF_LAMPH) ? hd / 15 * (hd < 3 ? .5 : 1) : tl / 15); if (ind > .5 && (ind > 2.5 || (ind < 1.5) == (i.op.x < 0)) && abs(i.op.x) > .60) s.emissive = lerp(s.emissive, float3(17, 6.2, .35) * ((F & MF_LAMPT) && mEmis.r < 5 ? .3 : 1), .9); }
#ifdef INSTANCED
    if (F & MF_CIVPLATE) { float2 q = i.uv; float2 e = abs(q - .5) * float2(.52, .112); float h = hash21(floor(i.tint.rg * 4096)); float id = floor(h * 8999) + 1000, hd = floor(frac(h * 37.7) * 89) + 10; float ink = smoothstep(.0014, .0, abs(max(e.x - .245, e.y - .046)) - .0008); float2 dq; float dg; if (q.x < .32) { float2 r = (q - float2(.10, .17)) / float2(.19, .66); dg = r.x < .5 ? floor(hd / 10) : fmod(hd, 10); dq = float2(frac(r.x * 2), r.y); if (r.x < 0 || r.x > 1) dq = -1; } else { float2 r = (q - float2(.45, .14)) / float2(.46, .72); float k = floor(r.x * 4); dg = fmod(floor(id / pow(10, 3 - k)), 10); dq = float2(frac(r.x * 4), r.y); if (r.x < 0 || r.x > 1) dq = -1; } if (all(dq > 0) && all(dq < 1)) ink = max(ink, tDigits.SampleLevel(sClamp, float2((dg + clamp(dq.x, .04, .96)) / 10, dq.y), clamp(log2(fwidth(q.x) * 900), 0, 5)).r); ink = max(ink, step(length((q - float2(.385, .5)) * float2(4.6, 1)), .10)); b.rgb = lerp(b.rgb, .015, ink * step(abs(i.on.z), 2) * step(.5, abs(i.on.z))); }
#endif
    if (F & MF_BRUSHED) { float k = tNoise.Sample(sAniso, i.uv * float2(.5, 14)).b; s.rough *= .8 + .5 * k; }
    if (F & MF_NOISE) { float3 an = abs(gn); float2 q = an.y > .6 ? i.wp.xz : float2(i.wp.x + i.wp.z, i.wp.y); float4 k = tNoise.Sample(sAniso, q * .23); float st = tNoise.Sample(sAniso, float2(q.x * 1.3, q.y * .10)).g; b.rgb *= .80 + .34 * k.g + .12 * (k.b - .5); s.rough = saturate(s.rough * (.78 + .5 * k.r)); float gr = saturate((st - .52) * 2.4) * (1 - an.y); b.rgb = lerp(b.rgb, b.rgb * float3(.50, .42, .34), gr * .55); s.metal *= 1 - gr * .5; }
    if (F & MF_PAINT) {
#ifndef INSTANCED
        float pm = paintMask(i.op, i.on, oParam.y); b.rgb = lerp(mBase.rgb, mBase2.rgb, pm); s.rough = lerp(mPBR.x, .42, pm * .4); s.metal = lerp(mPBR.y, min(mPBR.y, .1), pm);
        if (oParam.z > .5) { // 문짝/보닛 번호판
            float num = floor(oParam.z); float3 p = i.op; if (frac(oParam.z) > .25) p.z -= .41; float2 q; bool on = false; if (abs(i.on.x) > .55 && p.z > -.55 && p.z < .35 && p.y > .36 && p.y < .82) { q = float2((p.x > 0 ? -1 : 1) * -(p.z + .10) / .50 + .5, (.79 - p.y) / .40); q.x = .5 + (p.x > 0 ? 1 : -1) * (p.z + .10) / .50; on = true; }
            if (on && all(q > 0) && all(q < 1)) { float2 bx = abs(q - .5) - float2(.46, .44); float plate = 1 - smoothstep(0, .02, length(max(bx, 0)) - .04); b.rgb = lerp(b.rgb, .85, plate); s.metal = lerp(s.metal, 0, plate); float d1 = floor(num / 10), d2 = num - d1 * 10; float2 c = q; c.x = (c.x - .10) / .80; float dg = c.x < .5 ? d1 : d2; float2 dq = float2(frac(c.x * 2), (c.y - .08) / .84); if (c.x > 0 && c.x < 1 && dq.y > 0 && dq.y < 1) { float t = tDigits.SampleLevel(sClamp, float2((dg + clamp(dq.x, .02, .98)) / 10, dq.y), 1).r; b.rgb = lerp(b.rgb, .015, t * plate); } } }
#endif
        s.param = mPBR.z;
        { // 패널 틈: uv.x = 틈 중심까지의 거리(m). 멀어지면 폭 대신 짙기를 줄여 끊기지 않게 한다. 가장자리는 둥글게 말려 들어간다
            float gd = abs(i.uv.x); float2 dg = float2(ddx(gd), ddy(gd)); if (gd < .044) { float px = max(length(dg), 1e-5), hw = .0021; float cov = saturate((max(hw, px * .55) - gd) / px + .5) * min(1, hw * 2.1 / px); float3 r1 = cross(ddy(i.wp), gn), r2 = cross(gn, ddx(i.wp)); float dt = dot(ddx(i.wp), r1); float3 g = (r1 * dg.x + r2 * dg.y) / (abs(dt) < 1e-12 ? 1e-12 : dt); float bv = saturate(1 - (gd - hw) / .0045) * saturate(1.3 - px / .004); n = normalize(n - g * bv * .55); gn = normalize(gn - g * bv * .55); s.ao *= lerp(1, .55, saturate(1 - gd / .012) * saturate(1.5 - px / .006)); b.rgb = lerp(b.rgb, .006, cov); s.metal *= 1 - cov; s.rough = lerp(s.rough, .9, cov); s.param *= 1 - cov; s.ao *= 1 - .7 * cov; } }
        if (s.metal > .3) { float3 q = i.op * 900; float fw = max(length(ddx(q)), length(ddy(q))); float k = saturate(1.6 - fw); if (k > 0) { float3 h = float3(hash21(floor(q.xy) + floor(q.z) * 17.3), hash21(floor(q.yz) + floor(q.x) * 9.1), hash21(floor(q.zx) + floor(q.y) * 5.7)) - .5; n = normalize(n + h * .16 * k); } } // 금속 알갱이
        if (!ff) { b.rgb = .020; s.metal = 0; s.rough = .85; s.param = 0; s.model = 0; } }
#ifndef INSTANCED
    if (F & MF_SCREEN) s.emissive = dash(i.op, i.on);
    if ((F & MF_PLATE) && i.on.z < -.5) { // 번호판: 앞 두 자리 · 네 자리
        float2 q = float2(i.op.x / .47 + .5, .5 - (i.op.y - asfloat(mFlags.w)) / .10); float2 e = abs(q - .5) * float2(.47, .10); float bd = smoothstep(.0012, .0, abs(max(e.x - .228, e.y - .044)) - .0008); float id = fmod(1373 + oParam.z * 617, 9000) + 1000, hd = fmod(oParam.z * 7 + 12, 90) + 10; float ink = bd; float2 h = float2(.085, .66);
        ink = max(ink, digit(floor(hd / 10), (q - float2(.13, .17)) / h)); ink = max(ink, digit(fmod(hd, 10), (q - float2(.22, .17)) / h)); float dv = 1000; [unroll] for (int k = 0; k < 4; k++) { ink = max(ink, digit(fmod(floor(id / dv), 10), (q - float2(.45 + k * .105, .14)) / float2(.10, .72))); dv /= 10; }
        ink = max(ink, step(length((q - float2(.375, .5)) * float2(4.7, 1)), .10)); b.rgb = lerp(b.rgb, q.x < .075 ? float3(.02, .06, .30) : float3(.012, .014, .02), q.x < .075 && e.x < .226 && e.y < .042 ? 1 : ink); }
#endif
    if (F & MF_CARDIRT) { float dn = tNoise.Sample(sAniso, i.op.zy * .9 + i.op.x * .4).g; float d = saturate(oParam.x * 1.5 * smoothstep(.75, .12, i.op.y + .25 * dn) * (dn * 1.6)); b.rgb = lerp(b.rgb, float3(.11, .085, .06), d * .85); s.rough = lerp(s.rough, .9, d); s.metal *= 1 - d; s.param *= 1 - d; }
    s.albedo = saturate(b.rgb); s.n = n; s.gn = gn;
#ifdef TREEFADE
    if (i.tint.y > 0) clip(ign(i.pos.xy, gWeather.w) - i.tint.y);
#endif
#ifdef LODFADE // 두 단계 모델이 서로 겹치지 않는 점무늬로 섞이며 바뀐다
    { float k = ign(i.pos.xy, gWeather.w); clip(min(k - i.fade.x, i.fade.y - k - 1e-4)); }
#endif
#ifdef GHOST
    clip(ign(i.pos.xy, gWeather.w) - 1 + (1 - lerp(.74, .35, pow(1 - saturate(dot(n, normalize(gCamPos.xyz - i.wp))), 2))) * smoothstep(5.5, 12, length(gCamPos.xyz - i.wp)) - 1e-4); s.albedo = float3(.05, .30, .55); s.metal = 0; s.rough = .5; s.param = 0; s.emissive = float3(.02, .42, .95) * (gWeather.z > .5 ? .25 : 1.4) * (.35 + 1.6 * pow(1 - saturate(dot(n, normalize(gCamPos.xyz - i.wp))), 2));
#endif
#ifdef FOLIAGE
    if (i.tint.y > 0) clip(ign(i.pos.xy, gWeather.w) - i.tint.y); s.albedo *= leafTint(i.c.b, i.tint.a); s.param = mPBR.w; s.ao = i.c.r * s.ao; s.gn = n; if (gWeather.x > 0) { s.rough = lerp(s.rough, .35, gWeather.x * .6); s.albedo *= 1 - .25 * gWeather.x; }
    #ifndef CUBEPASS
    { float3 gc = normalize(cross(ddy(i.wp), ddx(i.wp))); float g = abs(dot(gc, V)); if (gMisc.w < 1.5) clip(g - .12 * ign(i.pos.xy + 9, gWeather.w) - .02); } // 옆에서 본 카드는 지운다
    #endif
#endif
    if ((F & MF_WET) && gWeather.x > 0) wetten(s, gWeather.x * saturate(gn.y * .6 + .5), 0); 
    float2 px = i.pos.xy; float3 dx = ddx(s.n), dy = ddy(s.n); float var = .22 * (dot(dx, dx) + dot(dy, dy)); if (s.model != SM_FOLIAGE) s.rough = sqrt(sqrt(saturate(sq(s.rough * s.rough) + min(2 * var, .12)))); // 스페큘러 안티에일리어싱
    return emit(s, i.wp, i.cur, i.prv, px);
}
#endif
// --- 임포스터: 8방위 카드 ---
struct IV { float4 pos : SV_Position; float2 uv : TEXCOORD0; float3 wp : TEXCOORD1; nointerpolation float2 lay : TEXCOORD2; nointerpolation float4 rot : TEXCOORD3; float4 cur : TEXCOORD4; float4 prv : TEXCOORD5; nointerpolation float2 var : TEXCOORD6; };
struct ImpInst { float3 p; float scale; float yaw; float type; float tint; float pad; }; StructuredBuffer<ImpInst> gImp : register(t6); cbuffer ImpCB : register(b3) { float4 impSize[6]; float4 impFade; float4 impDir; }; // impSize: 폭, 높이 ; impFade: 시작, 끝 ; impDir.w>0 이면 그림자(빛 방향)
IV VSImpostor(uint vid : SV_VertexID, uint iid : SV_InstanceID) {
    ImpInst t = gImp[iid]; IV o; float2 q = float2(vid == 1 || vid == 2 || vid == 4 ? 1 : 0, vid == 2 || vid == 4 || vid == 5 ? 1 : 0); uint ty = (uint)t.type; float2 sz = impSize[ty].xy * t.scale; float3 toC = impDir.w > 0 ? impDir.xyz : gCamPos.xyz - t.p; toC.y = 0; toC = normalize(toC); float3 r = float3(-toC.z, 0, toC.x); float dist = length(gCamPos.xyz - t.p);
    if (dist < impFade.x || dist > impFade.y || impFade.x < 0) { o = (IV)0; o.pos = float4(0, 0, -1, 1); return o; } // 가까운 나무는 메시가 그린다
    float3 wp = t.p + r * (q.x - .5) * sz.x + float3(0, 1, 0) * (q.y * sz.y); if (impDir.w > 0) wp -= toC * sz.x * .42; float ang = atan2(toC.x, toC.z) - t.yaw; float k = frac(ang / (2 * PI) + 2) * 8; o.lay = float2(floor(k), frac(k)); o.uv = float2(q.x, 1 - q.y); o.wp = wp; o.pos = mul(float4(wp, 1), gViewProj); o.cur = mul(float4(wp, 1), gViewProjNJ); o.prv = mul(float4(wp, 1), gPrevVPNJ); float cy = cos(t.yaw), sy = sin(t.yaw); o.rot = float4(cy, sy, t.tint, ty); o.var = float2(dist, impFade.z > impFade.x ? smoothstep(impFade.x, impFade.z, dist) : 1); return o;
}
float2 impSample(IV i, out float4 c, out float4 n) { float l = i.lay.x; if (ign(i.pos.xy, gWeather.w) < smoothstep(.15, .85, i.lay.y)) l = fmod(l + 1, 8); float ly = i.rot.w * 8 + l; c = tImpC.SampleBias(sClamp, float3(i.uv, ly), -1.2); n = tImpN.SampleBias(sClamp, float3(i.uv, ly), -1); return 0; }
void PSImpShadow(IV i) { float4 c, n; impSample(i, c, n); clip(c.a - .4); }
float impShade(float ao) { return lerp(.16, 1, smoothstep(.40, .74, ao)); }
PSOut PSImpostor(IV i) {
    float4 c, n; impSample(i, c, n); clip(c.a - lerp(.12, .80, ign(i.pos.xy + 3, gWeather.w))); if (i.var.y < 1) clip(i.var.y - 1e-3 - ign(i.pos.xy, gWeather.w)); Surf s; s.albedo = c.rgb * leafTint(.5, i.rot.z); s.ao = n.a; float3 m = n.xyz * 2 - 1; m = normalize(m); s.n = float3(m.x * i.rot.x + m.z * i.rot.y, m.y, -m.x * i.rot.y + m.z * i.rot.x); s.gn = s.n; s.rough = .75; s.metal = 0; s.param = .45 * impShade(n.a); /* 메시에서는 그림자맵이 만드는 잎끼리의 그늘 */ s.model = SM_FOLIAGE; s.emissive = 0; s.alpha = 1; return emit(s, i.wp, i.cur, i.prv, i.pos.xy);
}
#ifdef BAKE
struct BakeOut { float4 c : SV_Target0; float4 n : SV_Target1; };
BakeOut PSBake(V2P i) { // 임포스터 굽기: 알베도/알파 + 물체 법선/AO
    float2 uv = i.uv * mUV.xy; float4 t = tAlb.SampleBias(sAniso, uv, -1); if (mUV.w > 0) clip(t.a - .35); BakeOut o; float3 al = mBase.rgb * t.rgb; float ao = i.c.r; if (mUV.w > 0) { al *= leafTint(i.c.b, .5) / leafTint(.5, .5); ao *= tRgh.Sample(sAniso, uv).y; } o.c = float4(al, 1); o.n = float4(normalize(i.n) * .5 + .5, ao); return o;
}
#endif
