// 오픈월드: 자유 주행, 이벤트, 길안내, 스킬 점수, 성장, 시간과 날씨의 흐름
#pragma once
#include "city.h"
enum EvKind : u8 { EV_CIRCUIT, EV_SPRINT, EV_HILL, EV_TRAP, EV_ZONE, EV_DRIFT };
struct EvDef {
    EvKind k; const char* name; const char* desc; std::vector<CNode> nodes; int laps = 1; float corner = 26; float hour = -1; // hour<0: 지금 시간 그대로
    int where = 0; int line = 0; float s0 = 0, s1 = 0; float star[3] = {}; // 단속/구간/드리프트: where 0 세로줄 U, 1 가로줄 V, 2 고가도로, 3 산길 ; s0~s1
    bool race() const { return k <= EV_HILL; }
};
const std::vector<EvDef>& events();
struct SkillPop { std::string n; int pts = 0; float t = 0; int cnt = 1; };
struct World {
    bool in = false; Track roam; std::unique_ptr<Track> route; int cur = -1, nearEv = -1, lastEv = -1; std::vector<Vec3> evPos; std::vector<float> evYaw; // 지금 도시에 있는가 ; 진행 중인 이벤트
    // 길안내
    bool hasWay = false; Vec3 way; int wayEv = -1; std::vector<Vec3> nav; float navT = 0, navLen = 0; int navI = 0;
    // 스킬
    std::vector<SkillPop> pops; float chain = 0, mult = 1, chainT = 0, driftA = 0, driftT = 0, airT = 0, bestChain = 0, bankT = 0, lostT = 0; int banked = 0, chainN = 0; float speedT = 0, nearCool = 0; std::vector<std::pair<int, float>> nearSeen;
    // 구간 도전
    int zone = -1; float zoneT = 0, zoneD = 0, zoneS = 0, zoneDir = 1; bool trapArm[40] = {}; Vec3 prevP; struct Card { std::string a, b; int stars = 0; float t = 0, v = 0; int ev = -1; bool best = false; int xp = 0; } card;
    // 성장
    int xpGain = 0; float xpShow = 0, xpT = 0; int lvlShow = 0; float lvlT = 0; int rwXp = 0, rwCr = 0, rwPos = 0, rwStar = 0;
    // 하늘
    float hour = 15.5f, wetness = 0, rain = 0, cover = .42f, wT = 0; int wx = 0, wxNext = 0; float flow = 1; bool skyDirty = true; // wx: 0 맑음 1 흐림 2 비
    // 지도 화면
    Vec2 mc; float mz = 1; int mapSel = -1; float street = 0; std::string streetName, streetPrev; float streetT = 0; float stuckT = 0; Vec3 lastPos;
};
extern World W;
Vec3 evPoint(int i); int xpFor(int lvl); int levelOf(int xp, int* rest = nullptr, int* need = nullptr); const char* streetOf(Vec3 p); const char* districtOf(Vec3 p);
