#include "city.h"

// 웨이포인트 (x, z, 고도, 코너 반경). 반경 0 은 직선 위의 점.
static const float WP[][4] = {
    {0,40,12,0},{0,440,16,58},{215,452,24,120},{300,610,34,62},{470,625,43,75},{585,800,56,34},{690,560,49,150},{560,400,40,64},{735,275,33,58},
    {640,90,27,110},{805,-110,24,130},{760,-400,20,78},{430,-500,16,260},{215,-462,13.5f,30},{178,-408,13,30},{20,-440,12,60},{0,-300,12,0} };

static inline float vlen(Vec2 a) { return std::sqrt(a.x * a.x + a.y * a.y); }
template <class T> static void gauss(std::vector<T>& v, float sigma) { // 원형 가우시안
    int n = (int)v.size(), r = (int)(sigma * 3) + 1; std::vector<float> w(2 * r + 1); float sum = 0;
    for (int i = -r; i <= r; i++) { w[i + r] = std::exp(-0.5f * sqr(i / sigma)); sum += w[i + r]; } std::vector<T> o(n);
    for (int i = 0; i < n; i++) { T a{}; for (int k = -r; k <= r; k++) { int j = ((i + k) % n + n) % n; a = a + v[j] * (w[k + r] / sum); } o[i] = a; } v = o;
}

void Track::buildSpline() {
    int N = (int)std::size(WP); std::vector<Vec3> c;
    for (int i = 0; i < N; i++) {
        Vec2 p = { WP[i][0], WP[i][1] }; float y = WP[i][2], R = WP[i][3]; if (R == 0) { c.push_back({ p.x, y, p.y }); continue; }
        Vec2 a = Vec2{ WP[(i + N - 1) % N][0], WP[(i + N - 1) % N][1] } - p, b = Vec2{ WP[(i + 1) % N][0], WP[(i + 1) % N][1] } - p; a = a * (1 / vlen(a)); b = b * (1 / vlen(b));
        float ang = std::acos(clampv(dot(a, b), -1.0f, 1.0f)), t = R / std::tan(ang / 2); Vec2 bis = a + b; bis = bis * (1 / vlen(bis)); Vec2 cc = p + bis * (R / std::sin(ang / 2));
        Vec2 p0 = p + a * t, p1 = p + b * t; float a0 = std::atan2(p0.y - cc.y, p0.x - cc.x), da = wrapPi(std::atan2(p1.y - cc.y, p1.x - cc.x) - a0); int m = std::max(4, (int)(std::fabs(da) * R / 2));
        for (int k = 0; k <= m; k++) { float q = a0 + da * k / m; c.push_back({ cc.x + R * std::cos(q), y, cc.y + R * std::sin(q) }); }
    }
    std::vector<float> acc(1, 0.0f); for (size_t i = 0; i < c.size(); i++) { Vec3 d = c[(i + 1) % c.size()] - c[i]; acc.push_back(acc.back() + std::sqrt(d.x * d.x + d.z * d.z)); }
    auto resample = [](const std::vector<Vec3>& src, const std::vector<float>& ac, int cnt) { std::vector<Vec3> o(cnt); size_t j = 0; for (int i = 0; i < cnt; i++) { float t = ac.back() * i / cnt; while (j + 1 < src.size() && ac[j + 1] < t) j++; float f = (t - ac[j]) / std::max(1e-6f, ac[j + 1] - ac[j]); o[i] = lerp(src[j], src[(j + 1) % src.size()], f); } return o; };
    std::vector<Vec3> q = resample(c, acc, (int)acc.back()); std::vector<Vec3> xy = q; std::vector<float> yy(q.size()); gauss(xy, 11); for (size_t i = 0; i < q.size(); i++) yy[i] = q[i].y; gauss(yy, 38); for (size_t i = 0; i < q.size(); i++) xy[i].y = yy[i];
    acc.assign(1, 0.0f); for (size_t i = 0; i < xy.size(); i++) { Vec3 d = xy[(i + 1) % xy.size()] - xy[i]; acc.push_back(acc.back() + std::sqrt(d.x * d.x + d.z * d.z)); }
    length = acc.back(); n = (int)length; ds = length / n; q = resample(xy, acc, n);
    s.resize(n); for (int i = 0; i < n; i++) s[i].p = q[i];
    for (int i = 0; i < n; i++) { Vec3 d = s[idx(i + 1)].p - s[idx(i - 1)].p; d.y = 0; s[i].t = normalize(d); s[i].r = { s[i].t.z, 0, -s[i].t.x }; }
    std::vector<float> k(n); for (int i = 0; i < n; i++) { Vec3 a = s[idx(i - 1)].t, b = s[idx(i + 1)].t; k[i] = (a.z * b.x - a.x * b.z) / (2 * ds); } gauss(k, 4); // +: 우회전
    std::vector<float> bank(n), hw(n), kl(n), kr(n), out(n);
    for (int i = 0; i < n; i++) { s[i].k = k[i]; bank[i] = clampv(-k[i] * 3.4f, -0.075f, 0.075f); hw[i] = 6.6f; }
    // 직선은 넓게, 좁은 코너는 살짝 넓힌다
    for (int i = 0; i < n; i++) { float d = i * ds; bool straight = d < 330 || d > length - 330; hw[i] = straight ? 7.6f : (std::fabs(k[i]) > 1 / 50.f ? 7.4f : 6.5f); } gauss(hw, 30); gauss(bank, 14);
    for (int i = 0; i < n; i++) { s[i].bank = bank[i]; s[i].hw = hw[i]; }
    // 연석: 코너 안쪽(정점)과 바깥쪽(진입/탈출)
    for (int i = 0; i < n; i++) { float c0 = std::fabs(k[i]) > 1 / 210.f ? 1.f : 0.f; float km = 0; for (int j = -46; j <= 46; j += 2) { float q2 = k[idx(i + j)]; if (std::fabs(q2) > std::fabs(km)) km = q2; }
        bool near = std::fabs(km) > 1 / 160.f && std::fabs(k[i]) < 1 / 70.f; kr[i] = (k[i] > 0 ? c0 : 0); kl[i] = (k[i] < 0 ? c0 : 0); if (near) { if (km > 0) kl[i] = 1; else kr[i] = 1; } }
    gauss(kl, 3); gauss(kr, 3); for (int i = 0; i < n; i++) { s[i].kerbL = smoothstepf(0.35f, 0.65f, kl[i]); s[i].kerbR = smoothstepf(0.35f, 0.65f, kr[i]); }
    // 방호벽 거리와 자갈 함정: 코너 바깥쪽에 여유 공간
    std::vector<float> bl(n), br(n), gl(n), gr(n);
    for (int i = 0; i < n; i++) {
        float d = i * ds; float mx = 0, mn = 0; for (int j = -55; j <= 35; j += 5) { float q2 = k[idx(i + j)]; mx = std::max(mx, q2); mn = std::min(mn, q2); }
        float oR = smoothstepf(1 / 150.f, 1 / 55.f, -mn), oL = smoothstepf(1 / 150.f, 1 / 55.f, mx);
        bl[i] = hw[i] + 6 + 15 * oL; br[i] = hw[i] + 6 + 15 * oR; gl[i] = oL > 0.45f ? 1.f : 0.f; gr[i] = oR > 0.45f ? 1.f : 0.f;
        if (d < 230 || d > length - 300) { bl[i] = hw[i] + 5.0f; br[i] = hw[i] + 5.5f; gl[i] = gr[i] = 0; }
    }
    gauss(bl, 14); gauss(br, 14); gauss(gl, 5); gauss(gr, 5);
    for (int i = 0; i < n; i++) { s[i].barL = bl[i]; s[i].barR = br[i]; s[i].gravL = gl[i]; s[i].gravR = gr[i]; float d = i * ds; bool st = d < 200 || d > length - 285; s[i].wallL = st ? 1 : (gl[i] > 0.7f ? 2 : 0); s[i].wallR = st ? 1 : (gr[i] > 0.7f ? 2 : 0); }
}

void Track::buildRacingLine() {
    // 중심선 횡변위를 반복 완화해 곡률 제곱합을 줄인다 (다중 해상도)
    std::vector<float> o(n, 0.0f); auto P = [&](int i, float off) { i = idx(i); return Vec2{ s[i].p.x + s[i].r.x * off, s[i].p.z + s[i].r.z * off }; };
    for (int step : { 24, 12, 6, 3 }) {
        std::vector<int> id; for (int i = 0; i < n - step / 2; i += step) id.push_back(i); int m = (int)id.size();
        for (int it = 0; it < 900; it++) for (int q = 0; q < m; q++) {
            int i = id[q], a = id[(q + m - 1) % m], b = id[(q + 1) % m], a2 = id[(q + m - 2) % m], b2 = id[(q + 2) % m];
            Vec2 p = P(i, 0), A = P(a, o[a]), B = P(b, o[b]), A2 = P(a2, o[a2]), B2 = P(b2, o[b2]);
            Vec2 tgt = (A + B) * (4 / 6.f) - (A2 + B2) * (1 / 6.f); // 4차 차분 = 0 (최소 굽힘 에너지)
            Vec2 r = { s[i].r.x, s[i].r.z }; float want = dot(tgt - p, r); float lim = s[i].hw - 1.15f; o[i] = clampv(lerpf(o[i], want, 0.6f), -lim, lim);
        }
        for (int q = 0; q < m; q++) { int a = id[q], b = q + 1 < m ? id[q + 1] : n; for (int i = a; i < b; i++) o[i] = lerpf(o[a], o[b % n], (float)(i - a) / (b - a)); }
        gauss(o, step * 0.8f);
    }
    std::vector<Vec2> q(n); for (int i = 0; i < n; i++) q[i] = P(i, o[i]); std::vector<float> k(n), dl(n);
    for (int i = 0; i < n; i++) { Vec2 a = q[idx(i - 4)], b = q[i], c = q[idx(i + 4)]; Vec2 u = b - a, v = c - b; float lu = vlen(u), lv = vlen(v); k[i] = -cross(u, v) / (lu * lv * 0.5f * (lu + lv)); dl[i] = vlen(q[idx(i + 1)] - q[i]); }
    gauss(k, 5); for (int i = 0; i < n; i++) { s[i].line = o[i]; s[i].lineK = k[i]; }
    // 속도 프로파일: 코너 한계 -> 뒤로 제동 한계 -> 앞으로 가속 한계
    const float mu = 1.42f, g = 9.81f, m0 = 1320, down = 2.6f, vmax = 92; std::vector<float> v(n);
    for (int i = 0; i < n; i++) { float kk = std::max(1e-5f, std::fabs(k[i])); float den = kk * m0 - mu * down; float bank = -s[i].bank * signf(k[i]); v[i] = den > 0 ? std::min(vmax, std::sqrt((mu + bank) * m0 * g / den)) : vmax; }
    for (int pass = 0; pass < 2; pass++) for (int i = n - 1; i >= 0; i--) { int j = idx(i + 1); float lat = v[j] * v[j] * std::fabs(k[j]); float amax = mu * (g + down * v[j] * v[j] / m0) * 0.94f; float ax = std::sqrt(std::max(4.0f, amax * amax - lat * lat)); float gr = (s[j].p.y - s[i].p.y) / ds; v[i] = std::min(v[i], std::sqrt(v[j] * v[j] + 2 * (ax * 0.86f + g * gr) * dl[i])); }
    for (int pass = 0; pass < 2; pass++) for (int i = 0; i < n; i++) { int j = idx(i + 1); float pw = std::min(0.62f * mu * g, 430000.f / (m0 * std::max(12.f, v[i]))) - 0.42f * v[i] * v[i] / m0; v[j] = std::min(v[j], std::sqrt(std::max(25.f, v[i] * v[i] + 2 * std::max(0.1f, pw) * dl[i]))); }
    for (int i = 0; i < n; i++) s[i].speed = v[i];
}

TrackSample Track::at(float d) const {
    d = wrap(d) / ds; int i = std::min((int)d, n - 1); float f = d - i; const auto& a = s[i]; const auto& b = s[idx(i + 1)]; TrackSample r = a;
    r.p = lerp(a.p, b.p, f); r.t = normalize(lerp(a.t, b.t, f)); r.r = { r.t.z, 0, -r.t.x };
#define L(m) r.m = lerpf(a.m, b.m, f)
    L(hw); L(bank); L(k); L(barL); L(barR); L(kerbL); L(kerbR); L(gravL); L(gravR); L(line); L(speed); L(lineK);
#undef L
    return r;
}
TrackPos Track::locate(Vec3 p, int hint) const {
    if (roam) return {};
    int best = 0; float bd = 1e30f; auto test = [&](int i) { i = idx(i); float dx = p.x - s[i].p.x, dz = p.z - s[i].p.z, d = dx * dx + dz * dz; if (d < bd) { bd = d; best = i; } };
    if (hint < 0) { for (int i = 0; i < n; i += 4) test(i); int c = best; for (int k = -4; k <= 4; k++) test(c + k); }
    else { for (int k = -12; k <= 12; k += 3) test(hint + k); int c = best; for (int k = -3; k <= 3; k++) test(c + k); if (bd > 60 * 60) return locate(p, -1); }
    const auto& a = s[best]; Vec3 d = p - a.p; float along = d.x * a.t.x + d.z * a.t.z; TrackPos r; float sd = best + along / ds; if (sd < 0) sd += n; if (sd >= n) sd -= n; r.i = std::min((int)sd, n - 1); r.f = sd - r.i; r.s = sd * ds;
    const auto& u = s[r.i]; const auto& v = s[idx(r.i + 1)]; Vec3 c = lerp(u.p, v.p, r.f), rt = normalize(lerp(u.r, v.r, r.f)); r.lat = (p.x - c.x) * rt.x + (p.z - c.z) * rt.z; return r;
}
float Track::roadY(const TrackSample& a, float lat) const {
    float al = std::fabs(lat), e = a.hw + 1.5f; float eff = al < e ? al : e + 6.f * (1 - std::exp(-(al - e) / 6.f)); float drop = al > a.hw + 1.2f ? std::min(0.35f, (al - a.hw - 1.2f) * 0.035f) : 0.f;
    return a.p.y + signf(lat) * eff * a.bank - drop;
}
float Track::kerbH(const TrackSample& a, float lat, float d) const {
    float al = std::fabs(lat) - a.hw; float on = lat < 0 ? a.kerbL : a.kerbR; if (al < 0 || al > 1.45f || on < 0.02f) return 0; float t = al / 1.45f; float h = 0.075f * smoothstepf(0, 0.55f, t) * (1 - smoothstepf(0.9f, 1.0f, t) * 0.8f);
    float saw = std::fabs(std::fmod(d, 0.8f) / 0.8f - 0.5f) * 2; return on * (h + 0.012f * saw * smoothstepf(0.1f, 0.4f, t));
}
Vec3 Track::point(float d, float lat, float up) const { TrackSample a = at(d); Vec3 p = a.p + a.r * lat; p.y = roadY(a, lat) + up; return p; }

static float bilin(const std::vector<float>& m, int N, float fx, float fz) { fx = clampv(fx, 0.f, N - 1.001f); fz = clampv(fz, 0.f, N - 1.001f); int x = (int)fx, z = (int)fz; fx -= x; fz -= z; const float* p = &m[(size_t)z * N + x]; return lerpf(lerpf(p[0], p[1], fx), lerpf(p[N], p[N + 1], fx), fz); }
float Track::heightNear(float x, float z) const { if (base) return base->heightNear(x, z); return bilin(nearH, NS, x - ORG_X, z - ORG_Z); }
float Track::heightFar(float x, float z) const { if (base) return base->heightFar(x, z); return bilin(farH, FS, (x - FCX - FORG) / FCELL, (z - FCZ - FORG) / FCELL); }
float Track::height(float x, float z) const { float dx = std::min(x - ORG_X, ORG_X + NS - 1 - x), dz = std::min(z - ORG_Z, ORG_Z + NS - 1 - z); return std::min(dx, dz) > 1 ? heightNear(x, z) : heightFar(x, z); }
u32 Track::splatAt(float x, float z) const { int i = clampv((int)(x - ORG_X + 0.5f), 0, NS - 1), j = clampv((int)(z - ORG_Z + 0.5f), 0, NS - 1); u32 v; memcpy(&v, &splat[((size_t)j * NS + i) * 4], 4); return v; }

float Track::surfaceY(Vec3 p) const { if (city) return city->floorY(p); float y = height(p.x, p.z); TrackPos q = locate(p, -1); if (std::fabs(q.lat) < 30) { TrackSample a = at(q.s); y = std::max(y, roadY(a, clampv(q.lat, -a.hw, a.hw))); } return y; }
float Track::ground(Vec3 p, int hint, Vec3& nrm, Surface& sf) const {
    if (city) return city->ground(p, nrm, sf);
    TrackPos tp = locate(p, hint); TrackSample a = at(tp.s); float al = std::fabs(tp.lat); float e = 0.35f;
    auto hAt = [&](float x, float z) { TrackPos q = locate({ x, 0, z }, tp.i); TrackSample b = at(q.s); float l = std::fabs(q.lat); float w = smoothstepf(b.hw + 1.6f, b.hw + 3.6f, l); float h = 0; if (w < 1) h += (1 - w) * (roadY(b, q.lat) + kerbH(b, q.lat, q.s)); if (w > 0) h += w * heightNear(x, z); return h; };
    float h = hAt(p.x, p.z); float hx = hAt(p.x + e, p.z), hz = hAt(p.x, p.z + e); nrm = normalize(Vec3(-(hx - h) / e, 1, -(hz - h) / e));
    float on = tp.lat < 0 ? a.kerbL : a.kerbR;
    if (al < a.hw + 0.25f) sf = SURF_ROAD; else if (al < a.hw + 1.45f && on > 0.3f) sf = SURF_KERB; else { u32 sp = splatAt(p.x, p.z); int g = sp & 255, pv = (sp >> 8) & 255, dr = sp >> 24; sf = pv > 128 ? SURF_PAVED : g > 128 ? SURF_GRAVEL : dr > 150 ? SURF_DIRT : SURF_GRASS; }
    return h;
}

void erodeTerrain(std::vector<float>& farH) {
    const int FS = Track::FS; const float FCELL = Track::FCELL;
    // 물방울 침식 (경합은 무시해도 무방)
    const int R = 2; std::vector<std::array<float, 3>> br; { float t = 0; for (int y = -R; y <= R; y++) for (int x = -R; x <= R; x++) { float w = std::max(0.f, R + 0.5f - std::sqrt((float)x * x + y * y)); if (w > 0) { br.push_back({ (float)x,(float)y,w }); t += w; } } for (auto& b : br) b[2] /= t; }
    parallelFor(96, [&](int job) { Rng rg(1000 + job); for (int d = 0; d < 7000; d++) {
        float px = rg.range(4, FS - 5), pz = rg.range(4, FS - 5), dx = 0, dz = 0, sp = 1, wt = 1, sed = 0;
        for (int life = 0; life < 48; life++) {
            int x = (int)px, z = (int)pz; float fx = px - x, fz = pz - z; float* p = &farH[(size_t)z * FS + x]; float a = p[0], b = p[1], c = p[FS], e = p[FS + 1]; float gx = (b - a) * (1 - fz) + (e - c) * fz, gz = (c - a) * (1 - fx) + (e - b) * fx; float h = lerpf(lerpf(a, b, fx), lerpf(c, e, fx), fz);
            dx = dx * 0.12f - gx * 0.88f; dz = dz * 0.12f - gz * 0.88f; float l = std::sqrt(dx * dx + dz * dz); if (l < 1e-5f) break; dx /= l; dz /= l; float nx = px + dx, nz = pz + dz; if (nx < 4 || nz < 4 || nx > FS - 5 || nz > FS - 5) break;
            float nh = bilin(farH, FS, nx, nz), dh = nh - h; float cap = std::max(-dh / FCELL * 1.0f, 0.02f) * sp * wt * 5.0f;
            if (sed > cap || dh > 0) { float dep = dh > 0 ? std::min(dh, sed) : (sed - cap) * 0.25f; sed -= dep; p[0] += dep * (1 - fx) * (1 - fz); p[1] += dep * fx * (1 - fz); p[FS] += dep * (1 - fx) * fz; p[FS + 1] += dep * fx * fz; }
            else { float er = std::min((cap - sed) * 0.28f, -dh); for (auto& q : br) farH[(size_t)(z + (int)q[1]) * FS + x + (int)q[0]] -= er * q[2]; sed += er; }
            sp = std::sqrt(std::max(0.05f, sp * sp - dh / FCELL * 3)); sp = std::min(sp, 4.f); wt *= 0.985f; px = nx; pz = nz;
        } } });
}

void Track::buildFar() {
    farH.assign((size_t)FS * FS, 0); std::vector<float> elev; std::vector<Vec3> cs; for (int i = 0; i < n; i += 10) cs.push_back(s[i].p);
    parallelFor(FS, [&](int j) { for (int i = 0; i < FS; i++) {
        float x = FCX + FORG + i * FCELL, z = FCZ + FORG + j * FCELL;
        // 트랙 고도의 역거리 가중 평균 -> 주변 지형의 기본 높이
        float ws = 0, es = 0, dmin = 1e30f; for (auto& c : cs) { float d2 = sqr(x - c.x) + sqr(z - c.z) + 400; float w = 1 / (d2 * d2); ws += w; es += w * c.y; dmin = std::min(dmin, d2); }
        float base = es / ws, dist = std::sqrt(dmin); float dx = x - 400, dz = z - 140; float r = std::sqrt(dx * dx + dz * dz), ang = std::atan2(dz, dx);
        float hills = (fbm2(x * 0.0021f, z * 0.0021f, 5, 11) * 55 + fbm2(x * 0.0009f + 7, z * 0.0009f, 3, 5) * 60 + 16) * smoothstepf(45, 420, dist);
        // 산맥: 중심에서 멀수록 솟고 방위마다 높이가 다르다
        float wx = x + 260 * fbm2(x * 0.0008f, z * 0.0008f, 3, 91), wz = z + 260 * fbm2(x * 0.0008f + 31, z * 0.0008f, 3, 92);
        float ridge = ridged2(wx * 0.00042f, wz * 0.00042f, 8, 77); float dir = 0.62f + 0.38f * std::sin(ang * 2 + 0.9f) + 0.25f * std::sin(ang * 3 - 1.2f);
        float mt = smoothstepf(1000, 3900, r) * (300 + 1250 * dir) * (0.18f + ridge * 1.05f) + smoothstepf(850, 2000, r) * 60;
        float h = base + hills + mt;
        // 서쪽 호수 분지
        float lx = (x + 560) / 420.f, lz = (z - 60) / 900.f; float lk = 1 - smoothstepf(0.55f, 1.35f, std::sqrt(lx * lx + lz * lz) + 0.16f * fbm2(x * 0.004f, z * 0.004f, 3, 8)); lk *= smoothstepf(60, 170, dist); h = lerpf(h, LAKE_Y - 7, lk);
        farH[(size_t)j * FS + i] = h;
    } });
    erodeTerrain(farH);
}

void Track::buildNear() {
    nearH.resize((size_t)NS * NS); splat.assign((size_t)NS * NS * 4, 0); zone.assign((size_t)NS * NS, 255);
    int GN = NS / 4 + 1; std::vector<int> cn((size_t)GN * GN); // 4m 격자 최근접 샘플
    parallelFor(GN, [&](int j) { for (int i = 0; i < GN; i++) { float x = ORG_X + i * 4, z = ORG_Z + j * 4; int b = 0; float bd = 1e30f; for (int k = 0; k < n; k += 5) { float d = sqr(x - s[k].p.x) + sqr(z - s[k].p.z); if (d < bd) { bd = d; b = k; } } cn[(size_t)j * GN + i] = b; } });
    auto cub = [](float a, float b, float c, float d, float t) { return b + 0.5f * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a))); };
    parallelFor(NS, [&](int j) { for (int i = 0; i < NS; i++) {
        float x = ORG_X + i, z = ORG_Z + j; float fx = (x - FCX - FORG) / FCELL, fz = (z - FCZ - FORG) / FCELL; int ix = (int)fx, iz = (int)fz; float ux = fx - ix, uz = fz - iz, rr[4];
        for (int q = 0; q < 4; q++) { const float* p = &farH[(size_t)(iz - 1 + q) * FS + ix - 1]; rr[q] = cub(p[0], p[1], p[2], p[3], ux); } float nat = cub(rr[0], rr[1], rr[2], rr[3], uz);
        nat += fbm2(x * 0.045f, z * 0.045f, 4, 301) * 1.3f + fbm2(x * 0.17f, z * 0.17f, 2, 302) * 0.22f;
        TrackPos tp = locate({ x, 0, z }, cn[(size_t)(j / 4) * GN + i / 4]); const TrackSample& a = s[tp.i]; float al = std::fabs(tp.lat); float bar = tp.lat < 0 ? a.barL : a.barR; bool st = tp.lat < 0 ? a.wallL == 1 : a.wallR == 1;
        zone[(size_t)j * NS + i] = (u8)(saturate((al - a.hw) / 25.f) * 255); float flat = st ? (tp.lat < 0 ? 42.f : 62.f) : bar + 3.5f; // 직선 구간은 관중석/피트를 위해 넓게 고른다
        float w = smoothstepf(flat, flat + (st ? 50.f : 34.f), al); float ry = roadY(a, tp.lat); float h = lerpf(ry, nat, w);
        // 방호벽 안쪽 갓길의 미세 굴곡
        h += (1 - w) * smoothstepf(a.hw + 2.5f, a.hw + 6, al) * (fbm2(x * 0.12f, z * 0.12f, 3, 55) * 0.10f);
        if (al < a.hw + 1.3f) h = ry - 0.16f; // 도로 메시 아래로 숨긴다
        nearH[(size_t)j * NS + i] = h;
        float gv = tp.lat < 0 ? a.gravL : a.gravR; float e0 = a.hw + 4.2f + 0.5f * fbm2(x * 0.1f, z * 0.1f, 2, 9), e1 = bar - 2.6f; float grav = gv > 0.5f ? smoothstepf(e0 - 0.5f, e0 + 0.5f, al) * (1 - smoothstepf(e1 - 0.5f, e1 + 0.5f, al)) : 0; if (al > bar) grav = 0;
        float paved = 0; if (st && tp.lat > 0) paved = smoothstepf(a.barR + 0.6f, a.barR + 1.6f, al) * (1 - smoothstepf(56, 57, al)); if (st && tp.lat < 0) paved = smoothstepf(a.barL + 1.0f, a.barL + 2.0f, al) * (1 - smoothstepf(17.5f, 18.5f, al));
        if (gv > 0.35f && al > a.hw && al < e0 - 0.6f) paved = std::max(paved, smoothstepf(0.35f, 0.65f, gv)); // 연석 바깥 포장 런오프
        float forest = smoothstepf(-0.12f, 0.12f, fbm2(x * 0.006f, z * 0.006f, 4, 40) + 0.10f) * smoothstepf(bar + 7, bar + 20, al); if (st) forest *= smoothstepf(75, 95, al);
        float slope = 0; float dirt = saturate(smoothstepf(0.15f, 0.5f, fbm2(x * 0.03f, z * 0.03f, 4, 66)) * 0.8f); dirt = std::max(dirt, 0.85f * (1 - smoothstepf(0.f, 1.6f, std::fabs(al - bar)))); // 방호벽 밑동의 흙
        (void)slope; u8* sp = &splat[((size_t)j * NS + i) * 4]; sp[0] = (u8)(saturate(grav) * 255); sp[1] = (u8)(saturate(paved) * 255); sp[2] = (u8)(saturate(forest) * 255); sp[3] = (u8)(saturate(dirt) * 255);
    } });
    // 원거리 맵에서 근거리 영역을 근거리 맵으로 덮어 이음매를 없앤다
    parallelFor(FS, [&](int j) { for (int i = 0; i < FS; i++) { float x = FCX + FORG + i * FCELL, z = FCZ + FORG + j * FCELL; float e = std::min(std::min(x - ORG_X, ORG_X + NS - 1 - x), std::min(z - ORG_Z, ORG_Z + NS - 1 - z)); if (e > 0) { float& f = farH[(size_t)j * FS + i]; f = lerpf(f, heightNear(x, z), smoothstepf(0, 60, e)); } } });
    parallelFor(NS, [&](int j) { for (int i = 0; i < NS; i++) { float e = (float)std::min(std::min(i, NS - 1 - i), std::min(j, NS - 1 - j)); if (e < 60) { float& h = nearH[(size_t)j * NS + i]; h = lerpf(heightFar(ORG_X + i, ORG_Z + j), h, smoothstepf(0, 60, e)); } } });
}

void Track::place() {
    // 나무: 지터 격자 + 숲 마스크 + 경사 제한. type 0~1 가문비, 2~3 활엽수, 4~5 관목
    std::vector<std::vector<TreeInst>> rows(260); const float CELL = 5.2f;
    parallelFor(260, [&](int j) { Rng rg(7000 + j); for (int i = 0; i < 390; i++) {
        float x = ORG_X + 14 + i * CELL + rg.range(0, CELL * 0.9f), z = ORG_Z + 14 + j * (NS - 28) / 260.f + rg.range(0, CELL * 1.3f); float rs = rg.f(), rr = rg.f(), rt = rg.f(), rk = rg.f(), rc = rg.f(); if (x > ORG_X + NS - 14 || z > ORG_Z + NS - 14) continue;
        float h = heightNear(x, z); if (h < LAKE_Y + 0.8f) continue; u32 sp = splatAt(x, z); float f = ((sp >> 16) & 255) / 255.f; TrackPos tp = locate({ x,0,z }, -1); const auto& a = s[tp.i]; float al = std::fabs(tp.lat); bool st = tp.lat < 0 ? a.wallL == 1 : a.wallR == 1; float bar = tp.lat < 0 ? a.barL : a.barR; if (al < bar + 5) continue; if (st && al < 72) continue;
        float sl = std::max(std::fabs(heightNear(x + 1.5f, z) - h), std::fabs(heightNear(x, z + 1.5f) - h)) / 1.5f; if (sl > 0.85f) continue; bool edge = f > 0.15f && f < 0.8f;
        if (rk < f * 0.80f) { float mix = fbm2(x * 0.004f, z * 0.004f, 3, 123) + 0.10f; bool leaf = rt * 0.5f - 0.25f + mix < -0.13f || (edge && rt < 0.45f); u8 ty = leaf ? (rs < 0.5f ? 2 : 3) : (rs < 0.55f ? 0 : 1); float sc = leaf ? 0.75f + 0.55f * rr : 0.62f + 0.62f * rr * (edge ? 0.7f : 1.f); rows[j].push_back({ { x, h - 0.12f, z }, sc, rc * 2 * PI, ty, (u8)(rt * 255) }); }
        else if (rk > 1 - 0.028f - (edge ? 0.10f : 0.f) || (rk > 0.5f && rk < 0.504f)) rows[j].push_back({ { x, h - 0.05f, z }, 0.6f + 0.8f * rr, rc * 2 * PI, (u8)(rt < 0.5f ? 4 : 5), (u8)(rs * 255) });
    } });
    trees.clear(); for (auto& r : rows) trees.insert(trees.end(), r.begin(), r.end());
    // 먼 산비탈의 숲 (임포스터 전용)
    std::vector<std::vector<TreeInst>> fr(420); parallelFor(420, [&](int j) { Rng rg(9000 + j); for (int i = 0; i < 420; i++) { float x = FCX - 2940 + i * 14.f + rg.range(0, 13), z = FCZ - 2940 + j * 14.f + rg.range(0, 13); float a = rg.f(), b = rg.f(), c = rg.f(), d = rg.f(); if (x > ORG_X + 10 && x < ORG_X + NS - 10 && z > ORG_Z + 10 && z < ORG_Z + NS - 10) continue; float h = heightFar(x, z); if (h < LAKE_Y + 1 || h > 430 + 90 * a) continue; float sl = (std::fabs(heightFar(x + 6, z) - h) + std::fabs(heightFar(x, z + 6) - h)) / 6; if (sl > 1.15f) continue; float f = fbm2(x * 0.0035f, z * 0.0035f, 4, 40) + 0.22f; if (f < 0 || b > 0.80f) continue; fr[j].push_back({ { x, h - 0.4f, z }, 0.8f + 0.7f * c, d * 6.28f, (u8)(a < 0.45f ? 0 : a < 0.86f ? 1 : 2), (u8)(b * 255) }); } });
    for (auto& r : fr) trees.insert(trees.end(), r.begin(), r.end());

    auto put = [&](const char* nm, float d, float lat, float yaw = 0, float up = 0, float sc = 1) { TrackSample a = at(d); Vec3 p = a.p + a.r * lat; p.y = std::fabs(lat) < a.hw + 1 ? roadY(a, lat) : height(p.x, p.z); p.y += up; props.push_back({ nm, scaling(Vec3(sc)) * rotY(std::atan2(a.t.x, a.t.z) + yaw) * translation(p) }); };
    props.clear(); put("gantry", 0, 0); 
    for (int i = -3; i <= 3; i++) put("grandstand", i * 30.6f - 20, -21.5f, -PI / 2);   // 정면이 트랙을 향한다
    for (int i = 0; i < 9; i++) put("pitbox", -104 + i * 18.f, 36, PI / 2); put("pittower", -128, 36, PI / 2);
    // 코너 관중석
    auto stand = [&](float d, float side) { TrackSample a = at(d); float b = side < 0 ? a.barL : a.barR; put("grandstand", d, side * (b + 9.5f), side < 0 ? -PI / 2 : PI / 2); }; stand(352, -1); stand(1010, 1); stand(1092, -1); stand(2440, -1); stand(3075, 1); stand(3190, -1);
    put("bridge", 1610, 0); put("bridge", 2720, 0);
    // 조명탑: 직선 양쪽과 전 구간
    for (float d = 0; d < length; d += 88) { TrackSample a = at(d); float side = ((int)(d / 88) & 1) ? 1.f : -1.f; bool st = d < 230 || d > length - 300; if (st) { if (side > 0) put("lightmast", d, 27, -PI / 2); else put("lightmast", d, -19.4f, PI / 2); } else put("lightmast", d, side * ((side < 0 ? a.barL : a.barR) + 3.0f), side < 0 ? PI / 2 : -PI / 2); }
    // 감시 초소, 거리 표지판, 광고판, 콘
    for (float d = 260; d < length - 200; d += 262) { TrackSample a = at(d); float sd = a.k > 0 ? -1.f : 1.f; put("marshal", d + 17, sd * ((sd < 0 ? a.barL : a.barR) + 2.6f), sd < 0 ? PI / 2 : -PI / 2); }
    std::vector<int> br; for (int i = 0; i < n; i++) { const auto& a = s[i]; const auto& b = s[idx(i + 1)]; if (b.speed < a.speed - 0.02f && s[idx(i - 12)].speed <= a.speed + 0.01f && a.speed > 42 && (br.empty() || i - br.back() > 90)) br.push_back(i); }
    for (int b : br) { int e = b; while (s[idx(e + 1)].speed < s[idx(e)].speed) e++; float side = s[idx(e + 15)].k > 0 ? -1.f : 1.f; for (int q = 1; q <= 3; q++) { float d = wrap(e * ds + 12 - q * 50); TrackSample a = at(d); put(q == 1 ? "sign50" : q == 2 ? "sign100" : "sign150", d, side * (a.hw + 3.4f), PI); } }
    Rng rg(5); for (float d = 330; d < length - 320; d += 21) { TrackSample a = at(d); for (float side : { -1.f, 1.f }) { float b = side < 0 ? a.barL : a.barR; if (rg.f() < 0.42f) { char nm[16]; sprintf_s(nm, "ad%d", rg.irange(0, 7)); put(nm, d, side * (b + 0.75f), side < 0 ? PI / 2 : -PI / 2); } } }
    for (int i = 0; i < 7; i++) { put("tent", -90 + i * 23.f, 66 + 3.f * (i & 1), PI / 2); if (i & 1) put("truck", -80 + i * 23.f, 77, PI / 2 + 0.05f * i); }
}

void Track::build(const std::function<void(float, const char*)>& pr) {
    double t0 = nowSec(); pr(0.02f, "서킷 중심선을 계산하는 중"); buildSpline(); buildRacingLine();
    double t1 = nowSec(); u32 key = 0; { std::vector<u8> d; std::wstring c = rootDir() + L"cache\\terrain_v8.bin"; std::vector<float> chk; for (int i = 0; i < n; i += 37) { chk.push_back(s[i].p.x); chk.push_back(s[i].p.y); chk.push_back(s[i].barL); chk.push_back(s[i].barR); } for (float f : chk) { u32 u; memcpy(&u, &f, 4); key = (key ^ u) * 16777619u; }
        size_t a = (size_t)FS * FS * 4, b = (size_t)NS * NS * 4; if (readFile(c, d) && d.size() == a + 2 * b + b / 4 + 4 && !memcmp(d.data(), &key, 4)) { farH.resize(a / 4); nearH.resize(b / 4); splat.resize(b); memcpy(farH.data(), d.data() + 4, a); memcpy(nearH.data(), d.data() + 4 + a, b); memcpy(splat.data(), d.data() + 4 + a + b, b); zone.resize(b / 4); memcpy(zone.data(), d.data() + 4 + a + 2 * b, b / 4); }
        else { pr(0.1f, "산과 계곡을 침식시키는 중 (처음 한 번)"); buildFar(); pr(0.4f, "트랙 주변 지형을 다듬는 중"); buildNear(); d.resize(a + 2 * b + b / 4 + 4); memcpy(d.data(), &key, 4); memcpy(d.data() + 4, farH.data(), a); memcpy(d.data() + 4 + a, nearH.data(), b); memcpy(d.data() + 4 + a + b, splat.data(), b); memcpy(d.data() + 4 + a + 2 * b, zone.data(), b / 4); writeFile(c, d.data(), d.size()); } }
    double t2 = nowSec(); pr(0.7f, "숲을 심는 중"); place(); logf("[트랙] 길이 %.0fm, 샘플 %d, 나무 %zu, 시설물 %zu | 라인 %.2fs 지형 %.2fs 배치 %.2fs", length, n, trees.size(), props.size(), t1 - t0, t2 - t1, nowSec() - t2);
    float lap = 0, vm = 0; for (auto& a : s) { lap += ds / a.speed; vm = std::max(vm, a.speed); } logf("[트랙] 이상적 랩타임 %.1f초, 최고 %.0f km/h", lap, vm * 3.6f);
}
