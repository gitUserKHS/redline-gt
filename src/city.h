// 오픈월드 도시: 휘어진 격자 도로망, 블록, 건물, 거리 시설, 고가도로, 산길, 충돌, 경주 코스
// (u,v) 는 도시 좌표. 부드러운 변환으로 월드 (x,z) 로 옮겨 길이 자연스럽게 휜다. 도로와 보도의 높이는 모두 H(u,v) 하나에서 나온다.
#pragma once
#include "track.h"

struct CLine { float p, hw; int kind; };                       // kind 0 이면도로(2차로) 1 일반(4차로) 2 대로(6차로) 3 고가 아래 대로
struct CBlock { float u0, u1, v0, v1, r; int type; int i0, i1, j0, j1; u32 seed; float dt; };
enum BlockType { BT_CITY, BT_APT, BT_PARK, BT_PLAZA, BT_STRIP, BT_RIVER, BT_BRIDGE, BT_PARKING };
enum BldStyle { BS_GLASS, BS_STONE, BS_BRICK, BS_APT, BS_SHOP, BS_DECO, BS_PANEL };
struct CBld { Vec3 c, ax, az; float hx, hz, h, y0; int style; u32 seed; int block; int face; float dt; int shape; float bay, floor, ground; Vec3 wall, glass; float ww, wh, recess, lit; }; // face: 거리를 보는 면 비트
struct CWall { Vec3 a, b; float y0, y1; u8 kind; };            // 수직 벽 선분. kind 1 콘크리트/건물, 2 난간
enum PropKind { PK_LAMP, PK_TREE, PK_SIGNAL, PK_BENCH, PK_BIN, PK_HYDRANT, PK_BOLLARD, PK_BUS, PK_PLANTER, PK_SIGN, PK_CONE, PK_BARRIER, PK_BOARD, PK_KIOSK, PK_N };
struct CProp { Vec3 p; float yaw; u8 kind, tint; float s; float r; bool broken = false; int grp = -1, idx = -1; u8 sub = 0; u16 node = 0; };
struct CParked { Vec3 p; float yaw; u8 model, col; };
struct CNode { int i, j; };

struct City {
    static constexpr float CZ = -1500.f, SEA = 3.2f; static constexpr float RIV0 = -262.f, RIV1 = -38.f; // 강의 남북 가장자리(v)
    static constexpr float DECKW = 8.7f, DECKH = 9.2f, DU0 = -1195.f, DU1 = 1195.f, DRAMP = 235.f; static constexpr int NI = 19, NJ = 17, JR = 6, JD = 11; // JR: 강, JD: 고가도로가 놓인 가로줄
    CLine U[NI], V[NJ]; bool su[NI][NJ] = {}, sv[NI][NJ] = {};   // su[i][j]: 세로줄 i 의 j~j+1 구간, sv[i][j]: 가로줄 j 의 i~i+1 구간
    std::vector<CBlock> blocks; std::vector<CBld> blds; std::vector<CWall> walls; std::vector<CProp> props; std::vector<CParked> parked;
    Track base;                                                // 지형 높이맵을 가진 바탕
    std::vector<Vec3> hill; std::vector<float> hillS; float hillLen = 0; // 북쪽 산길 중심선
    // 좌표 변환
    static Vec2 warp(float u, float v); static void jac(float u, float v, Vec2& du, Vec2& dv); static Vec2 unwarp(float x, float z);
    static float H(float u, float v); static float deckH(float u);
    Vec3 pt(float u, float v, float up = 0) const { Vec2 p = warp(u, v); return { p.x, H(u, v) + up, p.y }; }
    bool inside(float u, float v, float m = 0) const { return u > U[0].p - U[0].hw - 5 - m && u < U[NI - 1].p + U[NI - 1].hw + 5 + m && v > V[0].p - V[0].hw - 5 - m && v < V[NJ - 1].p + V[NJ - 1].hw + 5 + m; }
    int nearU(float u) const { int b = 0; for (int i = 1; i < NI; i++) if (std::fabs(u - U[i].p) < std::fabs(u - U[b].p)) b = i; return b; }
    int nearV(float v) const { int b = 0; for (int i = 1; i < NJ; i++) if (std::fabs(v - V[i].p) < std::fabs(v - V[b].p)) b = i; return b; }
    int arms(int i, int j) const { return (i > 0 && sv[i - 1][j] ? 1 : 0) | (i < NI - 1 && sv[i][j] ? 2 : 0) | (j > 0 && su[i][j - 1] ? 4 : 0) | (j < NJ - 1 && su[i][j] ? 8 : 0); } // 서 동 남 북
    int blockAt(float u, float v) const; float blockSdf(const CBlock& b, float u, float v) const; // 안쪽이 음수
    float ground(Vec3 p, Vec3& n, Surface& s) const; float floorY(Vec3 p) const { Vec3 n; Surface s; return ground(p, n, s); }
    float hillAt(float x, float z, float& lat, float& s) const;  // 산길까지 거리 정보와 높이
    void build(const std::function<void(float, const char*)>& pr);
    // 충돌 격자
    static constexpr float CELL = 24; static constexpr int GN = 160; std::vector<std::vector<int>> gw, gp; int cell(float x, float z) const { int a = clampv((int)((x + 1920) / CELL), 0, GN - 1), b = clampv((int)((z - CZ + 1920) / CELL), 0, GN - 1); return b * GN + a; }
    void addWall(Vec3 a, Vec3 b, float y0, float y1, u8 k); void addProp(CProp p); void grid();
    // 경주 코스: 교차점 목록으로 닫힌/열린 길을 만든다
    void makeRoute(Track& t, const std::vector<CNode>& n, bool loop, float corner) const;
    float ray(Vec3 a, Vec3 b) const;                           // 벽에 막히는 비율(0~1)
    std::vector<Vec3> path(Vec3 from, Vec3 to) const;          // 길안내: 교차점 그래프 최단 경로
    float lampOff(int line, bool isU) const { return std::fmod(line * 13.7f + (isU ? 5.f : 0.f), 17.f); }
private:
    std::vector<int> bmap; void layout(); void buildings(); void furniture(); void terrain(); void hillRoad(); Rng rg{ 20261223 };
};
extern City Ct;

