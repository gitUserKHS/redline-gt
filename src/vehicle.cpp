#include "vehicle.h"
#include "city.h"
// 물리 좌표: 차체 원점은 무게중심. 차체 메시 원점(지면 중앙)은 원점에서 cgH 만큼 아래.

const std::vector<CarSpec>& carSpecs() {
    static std::vector<CarSpec> v = [] {
        std::vector<CarSpec> r(3);
        auto& a = r[0]; a.name = "VENTO RS"; a.maker = "HANEUL MOTORS"; a.desc = "프런트 미드십 V8 그랜드 투어러. 다루기 쉽고 코너 탈출이 강합니다."; a.mesh = "car_vento";
        a.stats[0] = .78f; a.stats[1] = .76f; a.stats[2] = .80f; a.stats[3] = .80f;
        auto& b = r[1]; b.name = "TYPHOON GT3"; b.maker = "SEOBU RACING"; b.desc = "대형 윙과 슬릭 타이어를 갖춘 레이스 카. 고속 코너에서 압도적입니다."; b.mesh = "car_typhoon";
        b.mass = 1290; b.power = 430; b.torque = 580; b.mu = 1.62f; b.down = 4.2f; b.cd = 0.55f; b.redline = 8800; b.cgH = 0.40f; b.cgF = 0.45f; b.engineType = 1; b.turbo = 0; b.brake = 25500; b.brakeF = 0.66f; b.final = 4.25f; b.springF = 150000; b.springR = 158000; b.dampB = 8800; b.dampR = 12500; b.wheelW = 0.31f; b.hgt = 1.19f; b.loadSens = .08f;
        b.stats[0] = .70f; b.stats[1] = .80f; b.stats[2] = .96f; b.stats[3] = .95f;
        auto& c = r[2]; c.name = "NOVA V10"; c.maker = "MIRINAE AUTOMOBILI"; c.desc = "미드십 V10 사륜구동 슈퍼카. 직선에서 가장 빠르지만 예민합니다."; c.mesh = "car_nova";
        c.mass = 1450; c.power = 545; c.torque = 690; c.redline = 8900; c.cgF = 0.43f; c.cgH = 0.42f; c.engineType = 2; c.turbo = 0; c.driveF = 0.32f; c.mu = 1.50f; c.down = 3.0f; c.cd = 0.44f; c.final = 4.05f; c.brake = 24000; c.cyl = 10; c.hgt = 1.15f; c.len = 4.52f; c.wid = 2.0f; c.brakeF = 0.64f;
        c.stats[0] = .97f; c.stats[1] = .96f; c.stats[2] = .84f; c.stats[3] = .84f;
        return r; }(); return v;
}

void Car::init(const CarSpec* s) { *this = Car{}; spec = s; rpm = s->idle; }
void Car::place(const Track& t, float d, float lat, float sp) {
    TrackSample a = t.at(d), b = t.at(d + 2.5f), c = t.at(d - 2.5f); Vec3 f = normalize(b.p - c.p); Vec3 r = normalize(a.r + Vec3(0, a.bank, 0)); Vec3 u = normalize(cross(f, r)); r = cross(u, f); rot = quatFromBasis(r, u, f);
    pos = t.point(d, lat) + u * (spec->cgH + 0.005f); vel = f * sp; w = {}; tp = t.locate(pos, -1); rpm = spec->idle; gear = 1; shiftTimer = 0; velPrev = vel; accel = {};
    for (auto& x : wh) { x = Wheel{}; x.omega = sp / spec->wheelR; x.comp = 0.045f; }
    if (sp > 5) { while (gear < spec->ng && sp / spec->wheelR * spec->gears[gear - 1] * spec->final * 9.549f > spec->redline * 0.86f) gear++; rpm = sp / spec->wheelR * spec->gears[gear - 1] * spec->final * 9.549f; }
}
float Car::engTorque(float r) const {
    float x = r / spec->redline; float pk = spec->peakTq / spec->redline; float t = x < pk ? lerpf(0.52f, 1.0f, std::sin(saturate(x / pk) * PI / 2)) : 1.0f - 0.10f * sqr((x - pk) / (1 - pk));
    float pw = spec->power * 1000.f / std::max(1.f, r / 9.549f); t = std::min(t * spec->torque, pw * (1.0f - 0.10f * smoothstepf(0.94f, 1.02f, x))); return r > spec->redline * 1.01f ? 0.f : t;
}
void Car::gearLogic(float dt) {
    const CarSpec& S = *spec; const float RL = S.redline; float dir = dot(vel, fwd()); shiftDenied = false; sinceUp += dt; sinceDn += dt; thrHold = std::max(throttleOut, thrHold - dt * 0.45f);
    // 누른 만큼 기억했다가 차례로 처리한다 (변속 중에 누른 것도 버리지 않는다)
    if (in.shift) { if (shiftReq * in.shift < 0) shiftReq = 0; shiftReq = clampv(shiftReq + in.shift, -4, 4); shiftWait = 0.8f; in.shift = 0; } if (as.autoGear) shiftReq = 0;
    if (shiftTimer > 0) { shiftTimer = std::max(0.f, shiftTimer - dt); if (shiftTimer > 0) return; } blend = std::min(1.f, blend + dt / 0.05f);
    int want = gear; if (as.autoGear) {
        if (gear > 0) {
            float r0 = rpmAt(gear), dn = gear > 1 ? rpmAt(gear - 1) : 1e9f; bool spin = wh[2].slipX > 0.25f || wh[3].slipX > 0.25f, corner = std::fabs(lateralG) > 0.55f * S.mu, lift = throttleOut < 0.12f;
            // 고단: 스로틀을 잠깐 놓거나 코너를 도는 동안, 방금 내린 직후에는 올리지 않는다
            bool can = gear < S.ng && !spin && brakeOut < 0.05f && sinceUp > 0.3f; float up = lerpf(0.68f, 0.985f, saturate(thrHold * 1.15f)) * RL;
            redT = r0 > 0.975f * RL || rpm > 0.985f * RL ? redT + dt : 0; if (redT > .45f && gear < S.ng && brakeOut < .05f && sinceUp > .5f && dir > S.wheelR * 0.5f * wh[2].omega) { want = gear + 1; redT = 0; } // 벽에 긁히거나 헛돌아도 한계 회전에 머물지 않는다
            else if (can && (r0 > 0.985f * RL || (r0 > up && sinceDn > 1.3f && !corner && (!lift || thrHold < 0.25f)))) want = gear + 1;
            else if (gear > 1) { float lim = 0.50f; if (brakeOut > 0.12f) lim = lerpf(0.66f, 0.88f, saturate(brakeOut * 1.3f)); else if (throttleOut > 0.6f && sinceUp > 0.8f) lim = lerpf(0.55f, 0.80f, (throttleOut - 0.6f) / 0.4f); if (dn < lim * RL) want = gear - 1; } }
        if (dir < 1.0f && in.brake > 0.3f && in.throttle < 0.1f && gear > 0) want = -1; // 정지 후 브레이크 = 후진
        if (gear < 0 && in.throttle > 0.1f && dir > -1.5f) want = 1; if (gear == 0) want = 1;
    } else {
        if (gear > 1 && std::fabs(dir) < 2.5f && wh[2].omega * S.wheelR < 6) { want = 1; shiftReq = 0; } // 거의 멈추면 1단으로
        if (shiftReq) { int d = shiftReq > 0 ? 1 : -1; bool ok = true, no = false; if (d > 0) { if (gear >= S.ng) no = true; else want = gear < 0 ? 1 : gear + 1; if (gear < 0 && dir < -3) ok = false; } else if (gear < 0) no = true; else if (gear == 1) { want = -1; ok = dir < 3; } else { want = gear - 1; ok = rpmAt(want) < RL * 1.02f; }
            // 회전수가 너무 높으면 거절하지 않고, 감속해서 가능해지는 순간에 내린다
            if (!no && !ok) { shiftWait -= dt; want = gear; if (shiftWait <= 0 || (throttleOut > 0.5f && brakeOut < 0.1f)) no = true; } if (no) { want = gear; shiftReq = 0; shiftDenied = true; } else if (ok) { shiftReq -= d; shiftWait = 0.8f; } }
    }
    want = clampv(want, -1, S.ng); if (want == 0) want = 1; if (want != gear) { downShift = want < gear; (downShift ? sinceDn : sinceUp) = 0; shiftTimer = std::abs(want) == 1 && std::abs(gear) == 1 ? 0.15f : S.shiftT * (downShift ? 1.1f : 0.8f); gear = want; blend = 0; }
}
Mat4 Car::wheelMat(int i, bool spin) const { // 바퀴 메시: 원점=허브, +X=바깥(오른쪽 기준). 왼쪽 바퀴는 Y축 180도 회전.
    bool left = (i & 1) == 0, front = i < 2; float x = (front ? spec->trackF : spec->trackR) * 0.5f * (left ? -1 : 1), z = front ? spec->wheelbase * (1 - spec->cgF) : -spec->wheelbase * spec->cgF;
    float camber = (front ? 1.6f : 1.2f) * DEG * (left ? 1 : -1); float an = spin ? wh[i].angle : 0; Mat4 m = left ? rotX(-an) * rotY(PI) : rotX(an); return m * rotZ(-camber) * rotY(wh[i].steer) * translation({ x, wh[i].y, z }) * mat();
}

float Car::maxSteer(float v) const { float geo = std::atan(spec->wheelbase * spec->mu * 10.5f / std::max(25.f, v * v)); return std::min(0.62f, geo * 0.92f + spec->slipA * 1.15f); }
// 원하는 접지력 비율(0..1) -> 타이어 슬립각/최대 슬립각. 타이어 곡선의 역함수라서 스틱 기울기와 도는 힘이 비례한다.
static float slipFor(float f) { float x = std::tan(std::asin(saturate(f) * 0.9925f) / 1.42f), q = x; for (int i = 0; i < 3; i++) q = x - 0.14f * (q - std::atan(q)); return q / 1.55f; }
float Car::steerAngle(float s) const {
    const CarSpec& S = *spec; float v = length(vel), fw = dot(vel, fwd()), lt = dot(vel, right()), yr = dot(w, up()); float f = std::fabs(s), sg = signf(s); if (fw < 0) return s * 0.50f;
    float al = S.slipA * slipFor(f); float gr = gripScale * wetGrip, ay = f * S.mu * gr * 0.93f * (9.81f + S.down * v * v / S.mass); // 이 입력으로 낼 횡가속도
    float ss = std::min(0.50f, std::atan(S.wheelbase * ay / std::max(16.f, v * v))) - S.slipA * slipFor(f * 0.93f); // 정상 선회 때 앞바퀴가 실제로 나아가는 방향
    float now = std::atan2(lt + yr * S.wheelbase * (1 - S.cgF), std::max(fw, 3.f)); float help = as.steerHelp * smoothstepf(5, 12, v); float d = sg * (al + ss) + (now - sg * ss) * help + betaD * 0.055f * help; // 벗어난 만큼 자동으로 되받아친다
    return lerpf(s * 0.60f, d, smoothstepf(4, 11, v));
}
void Car::step(const Track& t, float dt) {
    hitImpulse = 0; hitKind = 0; wallScrape *= 0.8f; gearLogic(dt); Vec3 v0 = vel;
    // 조향: 속도에 따라 최대 조향각을 접지 한계 근처로 제한하고, 미끄러질 때는 진행 방향으로 자동 카운터
    float v = length(vel), fw = dot(vel, fwd()), lt = dot(vel, right()); float beta = v > 4 && fw > 0 ? std::atan2(lt, fw) : 0; betaD += (clampv((beta - betaP) / dt, -4.f, 4.f) - betaD) * damp(30, dt); betaP = beta; if (v < 6) betaD = 0;
    float help = as.steerHelp * smoothstepf(5, 14, v), target; steerF += (in.steer - steerF) * damp(lerpf(38, 13.5f, saturate(v / 62)), dt);
    if (in.human) target = steerAngle(steerF); else target = in.steer * maxSteer(v) + beta * help * lerpf(0.6f, 1.f, smoothstepf(0.01f, 0.06f, std::fabs(beta))) + betaD * 0.03f * help;
    target = clampv(target, -0.65f, 0.65f); float rate = lerpf(5.2f, 3.4f, saturate(v / 70)); steerAng += clampv(target - steerAng, -rate * dt, rate * dt);
    // 후진 중에는 가속/브레이크 역할이 바뀐다
    float th = in.throttle, br = in.brake; if (gear < 0) { th = as.autoGear ? in.brake : in.throttle; br = as.autoGear ? in.throttle : in.brake; }
    throttleOut += clampv(th - throttleOut, -14 * dt, 9 * dt); brakeOut += clampv(br - brakeOut, -16 * dt, 11 * dt);
    float spool = saturate(throttleOut * rpm / spec->redline * 1.4f); boost += (spool - boost) * damp(spool > boost ? 2.2f : 5.f, dt);
    absOn = tcsOn = false; const int N = 8; for (int i = 0; i < N; i++) sub(t, dt / N);
    if (!flat) { tp = t.locate(pos, tp.i); walls(t); }
    Vec3 a = (vel - v0) / dt; accel = lerp(accel, a, 0.25f); longG = dot(accel, fwd()) / 9.81f; lateralG = dot(accel, right()) / 9.81f;
    if (!std::isfinite(pos.x + vel.x + w.x + rot.w)) { place(t, tp.s, 0, 0); }
}

void Car::sub(const Track& t, float dt) {
    const CarSpec& S = *spec; const float g = 9.81f; Vec3 F(0, -S.mass * g, 0), T(0, 0, 0); Vec3 X = right(), Y = up(), Z = fwd();
    float zF = S.wheelbase * (1 - S.cgF), zR = -S.wheelbase * S.cgF; float v = length(vel);
    // 공기역학
    F += vel * (-S.cd * (1 - 0.35f * draft) * v); float df = S.down * v * v * std::max(0.f, Y.y); F += Y * (-df); T += cross(Z * lerpf(zR, zF, S.aeroF) * 0.6f, Y * (-df * 0.25f));
    // 구동계
    float ratio = gear > 0 ? S.gears[gear - 1] * S.final : -3.0f * S.final; float drvW = lerpf(0.5f * (wh[2].omega + wh[3].omega), 0.5f * (wh[0].omega + wh[1].omega), S.driveF); float wheelRpm = std::fabs(drvW * ratio) * 9.549f;
    float eng = 0; bool shifting = shiftTimer > 0; float target = wheelRpm; float launch = S.idle + throttleOut * 4200.f; clutch = smoothstepf(0, launch, wheelRpm); if (shifting) clutch = 0; float th = throttleOut;
    if (rpm > S.redline) { cut = true; } else if (rpm < S.redline * 0.985f) cut = false; if (cut || shifting) th = 0;
    if (as.tcs && gear != 0) { float sl = std::max(wh[2].slipX, wh[3].slipX); if (S.driveF > 0) sl = std::max(sl, std::max(wh[0].slipX, wh[1].slipX)); float lim = S.slipX * 1.1f; if (sl > lim) { float c = saturate(1 - (sl - lim) * 6); if (c < 0.97f) tcsOn = true; th *= std::max(0.08f, c); } }
    if (wheelRpm < launch) { float tr = std::max(wheelRpm, S.idle + th * (launch - S.idle)); rpm += (tr - rpm) * damp(9, dt); eng = th * engTorque(std::max(rpm, 1800.f)) * 0.92f; }
    else { rpm += (target - rpm) * damp(shifting ? (downShift ? 38.f : 26.f) : 45.f, dt); eng = th * engTorque(rpm); } if (!shifting && wheelRpm > S.idle * 1.2f) eng -= (1 - th) * (22 + 60.f * rpm / S.redline) * (gear > 0 ? 1.f : 0.f);
    float drv = eng * ratio * 0.93f * blend; if (shifting) drv = 0; if (gear < 0) drv = -std::fabs(eng) * 11.f * (dot(vel, Z) < -14 ? 0.f : 1.f);
    float tq[4]; { float r = drv * (1 - S.driveF), f = drv * S.driveF; float lockR = (wh[2].omega - wh[3].omega) * (380.f + 0.22f * std::fabs(r)), lockF = (wh[0].omega - wh[1].omega) * 160.f; lockR = clampv(lockR, -2600.f, 2600.f); lockF = clampv(lockF, -900.f, 900.f); tq[0] = f * .5f - lockF * .5f; tq[1] = f * .5f + lockF * .5f; tq[2] = r * .5f - lockR * .5f; tq[3] = r * .5f + lockR * .5f; }
    // 서스펜션
    float rest = S.wheelR; for (int i = 0; i < 4; i++) {
        Wheel& W = wh[i]; bool front = i < 2, left = (i & 1) == 0; float hx = (front ? S.trackF : S.trackR) * .5f * (left ? -1 : 1), hz = front ? zF : zR; Vec3 hub = pos + X * hx + Z * hz + Y * (rest - S.cgH); // 정지 시 허브 위치
        Vec3 n; Surface sf; Vec3 probe = hub - Y * rest; float gy = 0; if (flat) { n = { 0,1,0 }; sf = SURF_ROAD; } else gy = t.ground(probe, tp.i, n, sf); W.surf = sf; float pen = (gy - probe.y) * std::max(0.2f, n.y) / std::max(0.3f, dot(n, Y)); float c0 = W.comp; float sag = 0.045f; float comp = pen + sag; // 정지 하중에서 comp≈sag 가 되도록 스프링 자유장을 정한다
        float topOut = -0.045f; W.contact = comp > topOut; comp = std::max(comp, topOut); W.compV = clampv((comp - c0) / dt, -6.f, 6.f); W.comp = comp; W.hit = { probe.x, gy, probe.z }; W.nrm = n; W.steer = front ? steerAng * (1 + (left ? -0.06f : 0.06f) * -signf(steerAng) * std::fabs(steerAng)) : 0.f;
        W.y = (rest - S.cgH) + clampv(comp - sag, -0.10f, 0.12f);
    }
    float zz[4]; for (int i = 0; i < 4; i++) {
        Wheel& W = wh[i]; bool front = i < 2; if (!W.contact) { W.load = 0; continue; } float stat = S.mass * g * (front ? S.cgF : 1 - S.cgF) * .5f; float k = front ? S.springF : S.springR; float base = stat - k * 0.045f; // comp=0.045 에서 정하중
        float f = base + k * W.comp + W.compV * (W.compV > 0 ? S.dampB : S.dampR); float bump = W.comp - S.travel; if (bump > 0) f += bump * 420000.f + W.compV * 4000.f; float arb = (front ? S.arbF : S.arbR) * (W.comp - wh[i ^ 1].comp); f += arb; W.load = clampv(f, 0.f, 42000.f);
    } (void)zz;
    // 타이어
    float brk = brakeOut * S.brake; for (int i = 0; i < 4; i++) {
        Wheel& W = wh[i]; bool front = i < 2, left = (i & 1) == 0; float I = 1.35f; float bt = brk * (front ? S.brakeF : 1 - S.brakeF) * .5f * S.wheelR * 1.0f; if (in.handbrake && !front) bt += 4200;
        if (!W.contact || W.load < 1) { W.fx = W.fy = 0; W.slipX = W.slipY = W.slip = 0; W.skid *= 0.9f; W.omega += tq[i] / I * dt; float db = bt / I * dt; W.omega = std::fabs(W.omega) < db ? 0 : W.omega - signf(W.omega) * db; W.angle += W.omega * dt; continue; }
        Vec3 n = W.nrm; Vec3 wd = rotate(axisAngle(Y, W.steer), Z); Vec3 fd = normalize(wd - n * dot(wd, n)); Vec3 sd = cross(n, fd); float hx = (front ? S.trackF : S.trackR) * .5f * (left ? -1 : 1), hz = front ? zF : zR; Vec3 arm = X * hx + Z * hz - Y * (S.cgH - 0.02f); Vec3 pv = vel + cross(w, arm); float vx = dot(pv, fd), vy = dot(pv, sd);
        float mu = S.mu * gripScale; switch (W.surf) { case SURF_KERB: mu *= 0.94f; break; case SURF_GRASS: mu *= 0.50f; break; case SURF_GRAVEL: mu *= 0.56f; break; case SURF_PAVED: mu *= 0.97f; break; case SURF_DIRT: mu *= 0.60f; break; default: break; } if (W.surf <= SURF_KERB || W.surf == SURF_PAVED) mu *= wetGrip; if (!front) mu *= S.muR;
        float Fz = W.load, F0 = S.mass * g * .25f; mu *= 1 - S.loadSens * (Fz / F0 - 1) * .5f; mu = std::max(mu, 0.25f);
        float den = std::max(std::fabs(vx), 2.5f); float a = -std::atan2(vy, den); float px = S.slipX, py = S.slipA; if (W.surf >= SURF_GRASS && W.surf != SURF_PAVED) { px *= 1.8f; py *= 1.6f; }
        // ABS: 슬립이 최대 접지 근처를 넘으면 제동 토크를 줄인다
        float sxNow = (W.omega * S.wheelR - vx) / den; float al = px * 0.95f * std::sqrt(1 - 0.62f * std::min(1.f, sqr(a / py))); if (as.abs && bt > 0 && std::fabs(vx) > 3 && sxNow < -al && !(in.handbrake && !front)) { bt *= std::max(0.05f, 1 + (sxNow + al) * 14); absOn = true; } // 꺾는 중에는 더 일찍 풀어 조향력을 남긴다
        auto tyre = [&](float om, float& fx, float& fy) { float sx = (om * S.wheelR - vx) / den; float nx = sx / px, ny = a / py; float r = std::sqrt(nx * nx + ny * ny); float B = 1.55f, C = 1.42f; float m = r < 1e-5f ? 0 : std::sin(C * std::atan(B * r - (-0.35f) * (B * r - std::atan(B * r)) * 0.4f)); float k = r < 1e-5f ? B * C : m / r; fx = mu * Fz * k * nx; fy = mu * Fz * 1.0f * k * ny; W.slipX = sx; W.slipY = a; W.slip = r; };
        float fx, fy; tyre(W.omega, fx, fy); // 바퀴 각속도는 강성 때문에 준암시적으로 적분
        float dOm = 0.5f; float fx2, fy2; float s0 = W.slipX, s1 = W.slipY, s2 = W.slip; tyre(W.omega + dOm, fx2, fy2); W.slipX = s0; W.slipY = s1; W.slip = s2; float J = std::max(0.f, (fx2 - fx) / dOm) * S.wheelR; float acc = (tq[i] - fx * S.wheelR) / I; float om = W.omega + acc * dt / (1 + J * dt / I);
        float db = bt / I * dt / (1 + J * dt / I); if (std::fabs(om) < db) om = 0; else om -= signf(om) * db; W.omega = om; tyre(W.omega, fx, fy);
        // 구름/노면 저항
        float rr = 0.012f; if (W.surf == SURF_GRASS) rr = 0.075f; if (W.surf == SURF_GRAVEL) rr = 0.30f; if (W.surf == SURF_DIRT) rr = 0.06f; fx -= clampv(vx, -1.f, 1.f) * rr * Fz;
        // 저속 정지 마찰
        if (std::fabs(vx) < 1.0f && std::fabs(vy) < 1.0f) { fy = -vy * S.mass * 6.f; fy = clampv(fy, -mu * Fz, mu * Fz); if (bt > 100 || (throttleOut < 0.02f)) fx = clampv(-vx * S.mass * 6.f, -mu * Fz, mu * Fz); }
        W.fx = fx; W.fy = fy; Vec3 f = n * Fz + fd * fx + sd * fy; F += f; Vec3 ap = X * hx + Z * hz - Y * (S.cgH * 0.86f); T += cross(ap, f); W.angle += W.omega * dt; if (W.angle > 1000) W.angle -= 2 * PI * 150; if (W.angle < -1000) W.angle += 2 * PI * 150;
        float slide = std::sqrt(sqr(W.omega * S.wheelR - vx) + vy * vy); float sk = saturate((W.slip - 0.95f) * 1.1f) * saturate(slide / 3.5f) * saturate(Fz / 1500); W.skid += (sk - W.skid) * damp(26, dt);
    }
    // 자세 안정 보조: 과도한 오버스티어에서 요 감쇠
    float fw = dot(vel, Z), lt = dot(vel, X); if (as.stm && v > 8 && fw > 0) { float beta = std::atan2(lt, fw), yr = dot(w, Y); float ex = std::max(0.f, std::fabs(beta) - 0.10f); if (ex > 0 && yr * beta < 0) T += Y * (-yr * S.mass * 1.9f * saturate(ex * 7) * 2.2f); }
    T += w * (-S.mass * 0.18f); // 공력 감쇠
    // 차체 바닥 접촉 (전복/점프 착지)
    for (int c = 0; c < 8; c++) { Vec3 lp((c & 1 ? .5f : -.5f) * S.wid * .92f, (c & 4) ? S.hgt - S.cgH - .1f : 0.09f - S.cgH, (c & 2 ? .5f : -.5f) * S.len * .92f); if (c >= 4) { lp.x *= .7f; lp.z *= .3f; } Vec3 r = X * lp.x + Y * lp.y + Z * lp.z, p = pos + r; if (c >= 4 && Y.y > 0.5f) continue; Vec3 n; Surface sf; float gy = 0; if (flat) { n = { 0,1,0 }; sf = SURF_ROAD; } else gy = t.ground(p, tp.i, n, sf); float d = gy - p.y; if (d > 0) { Vec3 pv = vel + cross(w, r); float vn = dot(pv, n); float fn = std::max(0.f, d * 260000.f - vn * 14000.f); fn = std::min(fn, 90000.f); Vec3 vt = pv - n * vn; float vl = length(vt); Vec3 f = n * fn - vt * (vl > 0.1f ? fn * 0.35f / vl : 0.f); F += f; T += cross(r, f); } }
    // 적분
    vel += F * (dt / S.mass); Quat iq = conj(rot); Vec3 lt3 = rotate(iq, T), lw = rotate(iq, w); float L = S.len * .86f, W2 = S.wid * .8f, H = S.hgt * .75f, m12 = S.mass / 12; Vec3 In(m12 * (L * L + H * H) * 1.0f, m12 * (L * L + W2 * W2) * 1.02f, m12 * (W2 * W2 + H * H) * 1.2f); Vec3 Iw = In * lw; Vec3 gy = cross(lw, Iw); lw += Vec3((lt3.x - gy.x) / In.x, (lt3.y - gy.y) / In.y, (lt3.z - gy.z) / In.z) * dt; w = rotate(rot, lw); float wl = length(w); if (wl > 9) w = w * (9 / wl);
    pos += vel * dt; Quat dq = { w.x * dt * .5f, w.y * dt * .5f, w.z * dt * .5f, 0 }; Quat q2 = dq * rot; rot = normalize(Quat{ rot.x + q2.x, rot.y + q2.y, rot.z + q2.z, rot.w + q2.w });
    if (throttleOut < 0.01f && v < 0.25f && gear != 0) { vel.x *= 1 - 6 * dt; vel.z *= 1 - 6 * dt; w = w * (1 - 4 * dt); }
}

static void impulse(Car& c, Vec3 r, Vec3 j) { c.vel += j / c.spec->mass; float iy = c.spec->mass / 12 * (sqr(c.spec->len) + sqr(c.spec->wid)); Vec3 t = cross(r, j); c.w += Vec3(t.x * .15f, t.y, t.z * .15f) / iy; }
void Car::cityWalls(const Track& t) { // 도시: 근처 벽 선분과 나무 기둥
    const City& C = *t.city; const CarSpec& S = *spec; float hx = S.wid * .5f, hz = S.len * .5f; Vec3 X = right(), Z = fwd(); X.y = Z.y = 0; X = normalize(X); Z = normalize(Z); Vec3 push; float worst = 0; float iy = S.mass / 12 * (S.len * S.len + S.wid * S.wid);
    auto hit = [&](Vec3 r, Vec3 n, float pen, float rest, float fr, int kind) { Vec3 pv = vel + cross(w, r); pv.y = 0; float vn = dot(pv, n); if (vn < 0) { float rn = cross(r, n).y; float k = 1 / S.mass + rn * rn / iy; float j = -(1 + rest) * vn / k; Vec3 vt = pv - n * vn; vt.y = 0; float vl = length(vt); Vec3 J = n * j; if (vl > .1f) J += vt * (-std::min(j * fr, S.mass * vl * .5f) / vl); impulse(*this, r, J); if (-vn > hitImpulse) { hitImpulse = -vn; hitPoint = pos + r; hitKind = kind; } wallScrape = std::max(wallScrape, saturate(vl / 20)); } if (pen > worst) { worst = pen; push = n; } };
    auto wall = [&](const Vec3& a, const Vec3& b, float y0, float y1, u8 k) { if (pos.y - .25f > y1 || pos.y + .7f < y0) return; Vec3 d = b - a; d.y = 0; float L = length(d); if (L < .05f) return; d = d / L; Vec3 q = pos - a; float al = q.x * d.x + q.z * d.z; if (al < -4 || al > L + 4) return; Vec3 n(d.z, 0, -d.x); float sd = q.x * n.x + q.z * n.z; if (std::fabs(sd) > 4) return; if (sd < 0) { n = -n; sd = -sd; }
        for (int c = 0; c < 4; c++) { Vec3 r = X * ((c & 1) ? hx : -hx) + Z * ((c & 2) ? hz : -hz); Vec3 p = q + r; float dd = p.x * n.x + p.z * n.z - .10f, e = p.x * d.x + p.z * d.z; if (dd < 0 && e > -.02f && e < L + .02f) hit(r, n, -dd, k == 2 ? .10f : .20f, .14f, 1); }
        if (k == 3) for (int c = 0; c < 2; c++) { Vec3 v = (c ? b : a) - pos; float lx = v.x * X.x + v.z * X.z, lz = v.x * Z.x + v.z * Z.z; float px = hx - std::fabs(lx), pz = hz - std::fabs(lz); if (px > 0 && pz > 0) { if (px < pz) hit(X * lx + Z * lz, X * (lx > 0 ? -1.f : 1.f), px, .15f, .15f, 1); else hit(X * lx + Z * lz, Z * (lz > 0 ? -1.f : 1.f), pz, .15f, .15f, 1); } } };
    int cx = clampv((int)((pos.x + 1920) / City::CELL), 1, City::GN - 2), cz = clampv((int)((pos.z - City::CZ + 1920) / City::CELL), 1, City::GN - 2); for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { int c = (cz + j) * City::GN + cx + i; for (int k : C.gw[c]) { auto& q = C.walls[k]; wall(q.a, q.b, q.y0, q.y1, q.kind); }
        for (int k : C.gp[c]) { auto& p = C.props[k]; if (p.kind != PK_TREE) continue; Vec3 v = p.p - pos; if (std::fabs(v.y) > 3) continue; float lx = v.x * X.x + v.z * X.z, lz = v.x * Z.x + v.z * Z.z; float ex = clampv(lx, -hx, hx), ez = clampv(lz, -hz, hz); float ox = lx - ex, oz = lz - ez, d2 = ox * ox + oz * oz; if (d2 > p.r * p.r) continue; Vec3 n; float pen; if (d2 > 1e-6f) { float dd = std::sqrt(d2); n = X * (-ox / dd) + Z * (-oz / dd); pen = p.r - dd; } else { bool sx = hx - std::fabs(lx) < hz - std::fabs(lz); n = sx ? X * (lx > 0 ? -1.f : 1.f) : Z * (lz > 0 ? -1.f : 1.f); pen = sx ? hx - std::fabs(lx) : hz - std::fabs(lz); } hit(X * ex + Z * ez, n, pen, .10f, .10f, 1); } }
    for (auto& g : t.gates) if (std::fabs(g.a.x - pos.x) < 60 && std::fabs(g.a.z - pos.z) < 60) wall(g.a, g.b, std::min(g.a.y, g.b.y) - 1, std::max(g.a.y, g.b.y) + 1.1f, 2);
    if (worst > 0) pos += push * worst;
}
void Car::walls(const Track& t) { if (t.city) { cityWalls(t); return; } // 방호벽: 네 모서리의 횡위치로 판정
    const CarSpec& S = *spec; float hx = S.wid * .5f, hz = S.len * .5f; Vec3 X = right(), Z = fwd(); float worst = 0; TrackPos wp; int side = 0; Vec3 wr;
    for (int c = 0; c < 4; c++) { Vec3 r = X * ((c & 1) ? hx : -hx) + Z * ((c & 2) ? hz : -hz); Vec3 p = pos + r; TrackPos q = t.locate(p, tp.i); TrackSample a = t.at(q.s); float lim = q.lat < 0 ? a.barL : a.barR; if ((q.lat < 0 ? a.wallL : a.wallR) == 2) lim -= 1.0f; float pen = std::fabs(q.lat) - lim;
        if (pen > 0) { // 벽 법선(트랙 안쪽), 벽 자체의 기울기도 반영
            TrackSample b = t.at(q.s + 2); float l2 = q.lat < 0 ? b.barL : b.barR; Vec3 w0 = a.p + a.r * (signf(q.lat) * lim), w1 = b.p + b.r * (signf(q.lat) * l2); Vec3 wt = w1 - w0; wt.y = 0; wt = normalize(wt); Vec3 n = Vec3(wt.z, 0, -wt.x) * -signf(q.lat); bool tyre = (q.lat < 0 ? a.wallL : a.wallR) == 2;
            Vec3 pv = vel + cross(w, r); float vn = dot(pv, n); if (vn < 0) { float rn = cross(r, n).y; float iy = S.mass / 12 * (S.len * S.len + S.wid * S.wid); float k = 1 / S.mass + rn * rn / iy; float j = -(1 + (tyre ? 0.05f : 0.22f)) * vn / k; Vec3 vt = pv - n * vn; vt.y = 0; float vl = length(vt); Vec3 J = n * j; if (vl > .1f) J += vt * (-std::min(j * (tyre ? 0.45f : 0.16f), S.mass * vl * .5f) / vl); impulse(*this, r, J); if (-vn > hitImpulse) { hitImpulse = -vn; hitPoint = p; hitKind = tyre ? 2 : 1; } wallScrape = std::max(wallScrape, saturate(vl / 20)); }
            if (pen > worst) { worst = pen; wr = n; side = 1; } } }
    if (side) { pos += wr * worst; }
}
void collideCars(Car& a, Car& b) { // 평면 OBB SAT + 충격량
    Vec3 d = b.pos - a.pos; if (std::fabs(d.y) > 1.6f || d.x * d.x + d.z * d.z > 30) return; Vec3 ax[4] = { a.right(), a.fwd(), b.right(), b.fwd() }; float ea[2] = { a.spec->wid * .48f, a.spec->len * .49f }, eb[2] = { b.spec->wid * .48f, b.spec->len * .49f }; float best = 1e9f; Vec3 n;
    for (int i = 0; i < 4; i++) { Vec3 x = ax[i]; x.y = 0; x = normalize(x); float pa = ea[0] * std::fabs(dot(ax[0], x)) + ea[1] * std::fabs(dot(ax[1], x)), pb = eb[0] * std::fabs(dot(ax[2], x)) + eb[1] * std::fabs(dot(ax[3], x)); float dd = dot(d, x), o = pa + pb - std::fabs(dd); if (o <= 0) return; if (o < best) { best = o; n = x * (dd < 0 ? -1.f : 1.f); } }
    // 접촉점: 상대 상자 안에 들어온 모서리들의 평균
    Vec3 cp; int cnt = 0; for (int k = 0; k < 2; k++) { const Car& p = k ? b : a; const Car& q = k ? a : b; for (int c = 0; c < 4; c++) { Vec3 w = p.pos + p.right() * ((c & 1 ? 1 : -1) * p.spec->wid * .48f) + p.fwd() * ((c & 2 ? 1 : -1) * p.spec->len * .49f); Vec3 l = w - q.pos; if (std::fabs(dot(l, q.right())) < q.spec->wid * .5f + .02f && std::fabs(dot(l, q.fwd())) < q.spec->len * .5f + .02f) { cp += w; cnt++; } } } if (cnt) cp = cp / (float)cnt; else cp = (a.pos + b.pos) * .5f;
    Vec3 ra = cp - a.pos, rb = cp - b.pos; ra.y = rb.y = 0; Vec3 rv = (b.vel + cross(b.w, rb)) - (a.vel + cross(a.w, ra)); float vn = dot(rv, n); float ma = 1 / a.spec->mass, mb = 1 / b.spec->mass; Vec3 cor = n * (best * .5f); a.pos -= cor; b.pos += cor;
    if (vn < 0) { float ia = a.spec->mass / 12 * (sqr(a.spec->len) + sqr(a.spec->wid)), ib = b.spec->mass / 12 * (sqr(b.spec->len) + sqr(b.spec->wid)); float ka = cross(ra, n).y, kb = cross(rb, n).y; float j = -1.15f * vn / (ma + mb + ka * ka / ia + kb * kb / ib); Vec3 vt = rv - n * vn; vt.y = 0; float vl = length(vt); Vec3 J = n * j; if (vl > .1f) J += vt * (-j * .22f / vl); impulse(a, ra, -J); impulse(b, rb, J); if (-vn > a.hitImpulse) { a.hitImpulse = -vn; a.hitPoint = cp; a.hitKind = 3; } if (-vn > b.hitImpulse) { b.hitImpulse = -vn; b.hitPoint = cp; b.hitKind = 3; } }
}
