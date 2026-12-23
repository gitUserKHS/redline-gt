#include "ai.h"
CarInput AIDriver::drive(const Car& c, const Track& t, const std::vector<Car>& all, int self, float dt, bool) {
    CarInput in; float v = c.speed(); const TrackPos& tp = c.tp; noiseT += dt; Vec3 fw = c.fwd();
    // 앞차 확인: 추월선 선택과 추돌 방지
    float best = 60; const Car* ahead = nullptr; float dodge = 0; for (int i = 0; i < (int)all.size(); i++) { if (i == self) continue; const Car& o = all[i]; float ds = t.delta(o.tp.s, tp.s); float dl = o.tp.lat - tp.lat; float ov = o.speed();
        if (ds > 0.5f && ds < best && std::fabs(dl) < 3.4f) { best = ds; ahead = &o; }
        if (std::fabs(ds) < 5.6f && std::fabs(dl) < 3.6f) { float push = (3.6f - std::fabs(dl)); dodge += (dl > 0 ? -1.f : 1.f) * push * 0.75f; } (void)ov; }
    TrackSample here = t.at(tp.s); float lineHere = here.line; float gap = ahead ? best - 4.6f : 100.f; float closing = ahead ? v - ahead->speed() : 0;
    if (ahead && gap < 9 + closing * 1.6f && closing > -2.5f) { TrackSample f = t.at(tp.s + 40); float room = f.hw - 1.3f; float side = (ahead->tp.lat > 0) ? -1.f : 1.f; if (std::fabs(ahead->tp.lat) < 1.2f) side = f.lineK > 0 ? 1.f : -1.f; float want = clampv(ahead->tp.lat + side * 3.1f, -room, room); offTarget = want - f.line; }
    else offTarget *= std::exp(-0.5f * dt); offset += clampv(offTarget - offset, -3.2f * dt, 3.2f * dt); offset *= std::exp(-0.05f * dt);
    float look = 5.5f + v * 0.36f; TrackSample a = t.at(tp.s + look); float wob = 0.22f * std::sin(noiseT * 0.7f + seed) * (1.2f - skill) * 4; float lat = clampv(a.line + offset + dodge * 0.6f + wob, -(a.hw - 1.05f), a.hw - 1.05f); Vec3 tgt = a.p + a.r * lat; Vec3 d = tgt - c.pos; d.y = 0; float dist = length(d); d = d / std::max(dist, .1f);
    float cs = fw.x * d.x + fw.z * d.z, sn = fw.z * d.x - fw.x * d.z; float alpha = std::atan2(sn, cs); float delta = std::atan(2 * c.spec->wheelbase * std::sin(alpha) / std::max(4.f, dist)); // pure pursuit
    float mx = c.maxSteer(v); float yr = dot(c.w, c.up()); float under = 1.35f + v * 0.011f; float lineOff = (t.at(tp.s + 2).line + offset) - tp.lat;
    in.steer = clampv((delta * under + clampv(lineOff * 0.006f, -.03f, .03f) - (yr - v * 2 * std::sin(alpha) / std::max(4.f, dist)) * 0.055f) / mx, -1.f, 1.f);
    // 목표 속도: 앞쪽 구간을 살펴 제동이 필요한 최소 속도
    float grip = std::sqrt(c.spec->mu * c.gripScale * c.wetGrip / 1.48f) * skill * rubber; float lineDev = std::fabs(tp.lat - lineHere); float vt = 1e9f; for (float q = 0; q < 1; q += 1) vt = t.at(tp.s + 3 + v * 0.10f).speed * grip; { float dec = 12.8f * c.spec->mu * c.gripScale * c.wetGrip / 1.48f; for (float q = 8; q < 170; q += 9) { float vs = t.at(tp.s + q).speed * grip; vt = std::min(vt, std::sqrt(vs * vs + 2 * dec * std::max(0.f, q - 4 - v * 0.05f))); } }
    if (lineDev > 2.5f && here.k != 0) vt *= 1 - 0.018f * std::min(4.f, lineDev - 2.5f) * smoothstepf(0.004f, 0.012f, std::fabs(here.k)); if (ahead && gap < 3.5f && std::fabs(ahead->tp.lat - tp.lat) < 1.9f) vt = std::min(vt, ahead->speed() + gap * 1.0f - 0.5f);
    float e = vt - v; if (e > 0) { in.throttle = saturate(e * 0.55f + 0.25f); in.brake = 0; } else { in.brake = saturate(-e * 0.28f - 0.06f); in.throttle = e > -0.8f ? 0.25f : 0; }
    float lg = std::fabs(c.lateralG) / (c.spec->mu * 1.1f); if (v > 12) in.throttle *= 1 - 0.55f * smoothstepf(0.75f, 1.05f, lg) * (1 - 0.6f * c.spec->driveF); float beta = v > 6 ? std::fabs(std::atan2(dot(c.vel, c.right()), std::max(1.f, dot(c.vel, fw)))) : 0; if (beta > 0.16f) in.throttle *= 0.4f;
    // 끼었을 때 후진
    if (v < 1.5f && launchDelay <= 0) stuck += dt; else stuck = std::max(0.f, stuck - dt * 2); if (stuck > 2.2f) { reverseT = 1.6f; stuck = 0; } if (reverseT > 0) { reverseT -= dt; in.throttle = 0; in.brake = 1; in.steer = -in.steer; } else if (cs < 0 && v < 14) { in.steer = sn > 0 ? 1.f : -1.f; in.throttle = 0.6f; in.brake = 0; }
    if (launchDelay > 0) { launchDelay -= dt; in.throttle = 0; in.brake = 1; } return in;
}
