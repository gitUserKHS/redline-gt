// 차량 동역학: 6자유도 강체 + 4륜 독립 서스펜션 + 복합 슬립 타이어 + 구동계
#pragma once
#include "track.h"

struct CarSpec {
    const char* name = ""; const char* maker = ""; const char* desc = ""; const char* mesh = "";
    float mass = 1380, wheelbase = 2.70f, trackF = 1.66f, trackR = 1.64f, cgH = 0.44f, cgF = 0.47f; // cgF: 앞축 하중 비율
    float wheelR = 0.345f, wheelW = 0.28f; float len = 4.55f, wid = 1.96f, hgt = 1.22f;
    float power = 455, torque = 640; float idle = 900, redline = 8200, peakTq = 5000; // kW, Nm, rpm
    float gears[8] = { 2.90f, 2.02f, 1.575f, 1.295f, 1.10f, 0.95f, 0.825f, 0 }; int ng = 7; float final = 3.9f; float shiftT = 0.09f;
    float driveF = 0.0f;                          // 앞바퀴 토크 비율
    float mu = 1.48f, muR = 1.06f; float slipA = 0.135f, slipX = 0.10f; float loadSens = 0.10f; // 최대 접지 슬립각(rad)/슬립비
    float cd = 0.42f, down = 2.7f, aeroF = 0.45f; // 0.5*rho*CdA, 0.5*rho*ClA
    float brake = 23000, brakeF = 0.67f; float springF = 118000, springR = 126000, dampB = 7200, dampR = 10500, arbF = 42000, arbR = 26000; float travel = 0.11f;
    int cyl = 8; int engineType = 0; float turbo = 0.35f; // 소리 합성용: 0 크로스플레인 V8, 1 플랫플레인 V8, 2 V10, 3 직렬 6
    float stats[4] = { 0.8f,0.8f,0.8f,0.8f }; // 메뉴 막대: 최고속, 가속, 핸들링, 제동
};
extern const std::vector<CarSpec>& carSpecs();

struct CarInput { float steer = 0, throttle = 0, brake = 0; bool handbrake = false; int shift = 0; bool human = false; }; // human: steer 가 바퀴 각이 아니라 '앞타이어 접지력을 얼마나 쓸지'(-1..1)
struct Assists { bool abs = true, tcs = true, stm = true, autoGear = true; float steerHelp = 0.7f; };

struct Wheel {
    float omega = 0, angle = 0, steer = 0; float comp = 0, compV = 0, load = 0; bool contact = false; // comp: 서스펜션 압축(m)
    float slipX = 0, slipY = 0, slip = 0; float fx = 0, fy = 0; Surface surf = SURF_ROAD; Vec3 hit, nrm; float skid = 0; float y = 0; float temp = 80;
};

struct Car {
    const CarSpec* spec = nullptr; Vec3 pos; Quat rot; Vec3 vel, w; // w: 월드 각속도
    Wheel wh[4]; // FL FR RL RR
    CarInput in; Assists as; float rpm = 900, throttleOut = 0, brakeOut = 0, steerAng = 0; int gear = 1; float shiftTimer = 0, clutch = 1; bool cut = false; float boost = 0;
    TrackPos tp; float hitImpulse = 0; Vec3 hitPoint; int hitKind = 0; Vec3 accel; Vec3 velPrev; float gripScale = 1; float lateralG = 0, longG = 0; float draft = 0; bool absOn = false, tcsOn = false; float dirt = 0; float airTime = 0; float wetGrip = 1; float wallScrape = 0; float revHold = 0; bool flat = false; // flat: 측정용 평지
    int shiftReq = 0; float shiftWait = 0; bool shiftDenied = false, downShift = false; float redT = 0, thrHold = 0, sinceUp = 9, sinceDn = 9, blend = 1; // 변속: 대기 중인 요청, 거절 알림, 동력 복귀
    float steerF = 0, betaP = 0, betaD = 0; // 조향: 걸러진 입력, 미끄럼각과 그 변화율
    float speed() const { return length(vel); } Vec3 fwd() const { return rotate(rot, { 0,0,1 }); } Vec3 right() const { return rotate(rot, { 1,0,0 }); } Vec3 up() const { return rotate(rot, { 0,1,0 }); }
    float rpmAt(int g) const { return g > 0 ? dot(vel, fwd()) / spec->wheelR * spec->gears[g - 1] * spec->final * 9.549f : 0; }
    float steerAngle(float s) const; // 사람 입력 s(-1..1) -> 지금 필요한 앞바퀴 각
    float maxSteer(float v) const; // 이 속도에서 스틱을 끝까지 기울였을 때의 앞바퀴 각
    void init(const CarSpec* s); void place(const Track& t, float dist, float lat, float speed = 0); void step(const Track& t, float dt); // dt = 렌더 프레임이 아닌 물리 프레임(1/120)
    Mat4 mat() const { return fromQuat(rot, pos); }
    Mat4 wheelMat(int i, bool spin = true) const; float slipMax() const { float m = 0; for (auto& x : wh) m = std::max(m, x.skid); return m; }
private:
    void sub(const Track& t, float dt); void gearLogic(float dt); void walls(const Track& t); void cityWalls(const Track& t); float engTorque(float rpm) const;
};
void collideCars(Car& a, Car& b);
