// 도시 교통: 차선을 따라 달리는 일반 차량, 주차 차량, 부딪힌 뒤의 강체 물리, 부서지는 거리 시설
#pragma once
#include "city.h"
#include "vehicle.h"
#include "render.h"
struct CivSpec { const char* name; float len, wid, hgt, mass, vk, acc; }; // vk: 제한 속도 배율
extern const CivSpec CIV[CV_N];
struct CLane { bool isU = true; int line = 0, dir = 1, lane = 0; bool deck = false; };
struct CTurn { bool on = false; Vec2 p[9]; float cs[9] = {}; float len = 0; CLane to; float s0 = 0, s1 = 0; };
struct Civ {
    int type = 0; u8 col = 0; Vec3 paint; enum Ph : u8 { Lane, Turn, Dyn } ph = Lane; CLane ln; float s = 0, lat = 0, tp = 0; CTurn tn; int node = -1, act = 0; float v = 0, acc = 0, vk = 1; // act: 0 직진 1 우회전 2 좌회전
    Vec3 pos, vel, w; Quat rot; Vec3 ppos; Quat prot; float spin = 0, pspin = 0, steer = 0; Mat4 drawn; bool hasDrawn = false; // ppos/prot: 지난 물리 단계 (보간용)
    float gap = 1e9f, gapV = 0, wait = 0, rest = 0, hazard = 0, blend = 0, bt = 1.1f, honk = 0, age = 0; Vec3 bpos; Quat brot; int leader = -1; bool brakeOn = false, stopAt = false; float stopD = 1e9f; bool parked = false, asleep = false, alive = true; int nm = 0; float nmD = 99; int hitBy = -1; int parkIdx = -1; u32 seed = 0; float smoke = 0;
    Vec3 fwd() const { return rotate(rot, { 0,0,1 }); }
};
struct Debris { int grp = 0; Vec4 tint; Vec3 pos, vel, w; Quat rot; Vec3 ppos; Quat prot; Mat4 drawn; bool hasDrawn = false; float life = 0, r = .3f, h = 1; bool rest = false; };
struct Obst { Vec3 pos, fwd, vel; float len, wid; };           // 교통이 피해야 하는 경주차
struct TrafficEvent { enum K { Hit, Prop, Horn, Board } k; Vec3 p; float v = 0; int kind = 0; bool player = false; int id = -1; Vec3 dir; };
struct Traffic {
    std::vector<Civ> c; std::vector<Debris> deb; std::vector<TrafficEvent> ev; int want = 70; bool on = false; double t = 0; Vec3 focus, fvel; Vec3 cam, cfwd; float deckBias = .3f; int hits = 0;
    void build(); void reset(Vec3 focus, int count); void clear(); void step(float dt, const std::vector<Obst>& ob); void collide(Car& a, bool player); // step 은 물리 단계마다
    void gather(FrameInput& f, float al, float night); void restore(Vec3 focus);         // 그릴 목록 ; 멀어진 시설을 되돌린다
    bool boardDone[64] = {}; int boards() const; std::vector<int> boardProp;
private:
    std::vector<std::vector<int>> pg; std::vector<u8> pgone; struct Broke { int prop; float rad; Vec3 ctr; }; std::vector<Broke> broke; std::vector<int> pgoneList; Rng g{ 777 }; int tick = 0; std::unordered_map<int, std::pair<int, double>> hold; int nextId = 0;
    float laneLat(const CLane& l) const; int lanes(const CLane& l) const; Vec2 uvOf(const CLane& l, float s, float lat) const; Vec2 pathAt(const Civ& c, float d, Vec2* tan = nullptr) const; void plan(Civ& c); void think(int i, const std::vector<Obst>& ob); void move(Civ& c, float dt); void pose(Civ& c); void dyn(Civ& c, float dt); bool spawn(float dmin, float dmax); void toDyn(Civ& c); float speedOf(const CLane& l) const; bool cross(const CLane& l, int node, bool& sig) const;
};
extern Traffic Tr;
Vec3 civPaint(int type, u8 col);
