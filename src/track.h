// 서킷과 지형: 중심선, 경사, 연석, 방호벽, 레이싱 라인, 높이맵, 표면 재질, 배치물
#pragma once
#include "core.h"

enum Surface : u8 { SURF_ROAD, SURF_KERB, SURF_GRASS, SURF_GRAVEL, SURF_PAVED, SURF_DIRT };

struct TrackSample {
    Vec3 p, t, r;                 // 중심점, 접선(수평), 오른쪽(수평)
    float hw = 7, bank = 0, k = 0; // 반폭, 횡경사(기울기), 곡률(+면 우회전)
    float barL = 14, barR = 14;   // 중심에서 방호벽까지 거리
    float kerbL = 0, kerbR = 0;   // 연석 존재 정도
    float gravL = 0, gravR = 0;   // 자갈 함정 정도
    float line = 0, speed = 50;   // 레이싱 라인 횡위치, 권장 속도(m/s, 기준 그립)
    float lineK = 0;
    u8 wallL = 0, wallR = 0;      // 0: 가드레일, 1: 콘크리트+철망, 2: 타이어벽
};
struct TrackPos { int i = 0; float f = 0, s = 0, lat = 0; };
struct TreeInst { Vec3 p; float scale, rot; u8 type; u8 tint; };
struct PropInst { std::string name; Mat4 w; };

struct City; struct Gate { Vec3 a, b; };
struct Track {
    const City* city = nullptr; const Track* base = nullptr; bool roam = false; float endS = 0; std::vector<Gate> gates; // 도시 코스: 지면/벽은 city 가, 지형은 base 가 맡는다. endS>0 이면 편도 코스의 결승 위치
    float surfaceY(Vec3 p) const;                            // 카메라 등이 쓰는 바닥 높이
    void routeLine() { buildRacingLine(); }
    static constexpr int NS = 2048; static constexpr float ORG_X = -624, ORG_Z = -884;          // 1m 근거리 맵
    static constexpr int FS = 2048; static constexpr float FCELL = 6.0f, FORG = -6144.0f;       // 6m 원거리 맵
    static constexpr float FCX = 400, FCZ = 140; static constexpr float LAKE_Y = 3.2f;
    std::vector<TrackSample> s; float length = 0; int n = 0; float ds = 1;
    std::vector<float> nearH, farH; std::vector<u8> splat, zone;   // splat: RGBA8 (자갈, 포장, 숲바닥, 흙)
    std::vector<u16> nearestIdx;                             // 4m 격자, 가장 가까운 샘플(없으면 65535)
    std::vector<TreeInst> trees; std::vector<PropInst> props;

    void build(const std::function<void(float, const char*)>& progress);
    TrackSample at(float dist) const;                        // 보간된 샘플
    TrackPos locate(Vec3 p, int hint) const;                 // hint<0 이면 전역 탐색
    float roadY(const TrackSample& a, float lat) const;      // 연석 제외 노면/갓길 높이
    float kerbH(const TrackSample& a, float lat, float dist) const;
    // 물리용 지면 질의
    float ground(Vec3 p, int hint, Vec3& nrm, Surface& surf) const;
    float heightNear(float x, float z) const; float heightFar(float x, float z) const; float height(float x, float z) const;
    u32 splatAt(float x, float z) const;
    Vec3 point(float dist, float lat, float up = 0) const; float wrap(float d) const { d = std::fmod(d, length); return d < 0 ? d + length : d; }
    float delta(float a, float b) const { float d = std::fmod(a - b, length); if (d > length / 2) d -= length; if (d < -length / 2) d += length; return d; }
    int idx(int i) const { i %= n; return i < 0 ? i + n : i; }
private:
    void buildLine(); void buildSpline(); void buildRacingLine(); void buildFar(); void buildNear(); void place();
};
