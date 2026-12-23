// 게임 본체: 레이스 진행, 카메라, 효과, 메뉴, HUD, 저장
#pragma once
#include "scene.h"
#include "ai.h"
#include "input.h"
#include "ui.h"
#include "audio.h"

// 화면에 그리는 데 필요한 차량 상태 (보간, 리플레이, 고스트가 모두 이 형식을 쓴다)
struct Vis { Vec3 pos; Quat rot; Vec3 vel; float wa[4] = {}, wy[4] = {}, om[4] = {}, skid[4] = {}; float steer = 0, rpm = 900, thr = 0, brk = 0, boost = 0, dirt = 0; u8 surf[4] = {}; i8 gear = 1; u8 fl = 0; }; // fl: 1 변속중 2 컷 4 벽긁힘 8 충돌 16 접지없음 32 저단 변속중
Vis visOf(const Car& c); Vis visLerp(const Vis& a, const Vis& b, float t); void visDraw(const Vis& v, int spec, CarDraw& d);

struct Sim { // 되감기에서 복원되는 상태
    Car car; AIDriver ai; int cross = 0; float prog = 0; double lapT0 = 0, last = 0, best = 0; bool lapValid = true, done = false; double finT = 0; int pos = 1; float wrong = 0; float lastS = 0; int sector = 0; double secT[3] = {};
};
struct Racer : Sim {
    bool human = false; CarLook look; std::string name; int spec = 0; float skill = .92f; int id = 0; Vis a, b, v; // 이전/현재 물리, 이번 프레임 보간
    Vec3 sk[4][2]; bool skOn[4] = {}; float skD[4] = {}, skA[4] = {}, emit[4] = {}; float flame = 0; i8 pGear = 1; float sparkT = 0; float gapT = 0; Mat4 pBody, pWheel[4], pHub[4]; bool pOk = false; float hitCool = 0;
};
struct Settings {
    int quality = 2, scale = 100, vsync = 1, full = 1, blur = 50, shake = 60; int abs = 1, tcs = 1, stm = 1, autoGear = 1, steerHelp = 70, lineAssist = 1, padShift = 0, rumble = 100, steerSens = 50, dead = 8; int master = 90, eng = 85, fx = 90, mus = 55; int mph = 0; int cam = 0; int traffic = 2, gps = 1;
};
struct Record { double t = 0; std::string car; };
struct Season { bool active = false; int round = 0, diff = 1; int pts[12] = {}, wins[12] = {}; int order[12] = {}; };
struct SaveData {
    Settings set; int spec = 0; CarLook look[3]; int palette[3] = { 0,8,5 }, pal2[3] = { 7,1,7 }, rimC[3] = { 0,3,0 }; int env = 0, laps = 1, rivals = 2, diff = 1, gridPos = 2; Record best[5][3]; int races = 0, wins = 0, podiums = 0; float km = 0; int seasons = 0; Season season;
    int xp = 0, credits = 0, star[40] = {}, evBest[40] = {}, boards = 0, bestChain = 0, hour = 1650, px = 0, py = 0, pz = 0, pyaw = 0; int up[3][4] = {}; // 오픈월드: 경험치, 크레딧, 별, 기록, 위치, 성능 단계(엔진 타이어 경량화 제동)
};
struct PaintDef { const char* name; Vec3 c; float metal, rough; };
extern const std::vector<PaintDef>& paints(); extern const Vec3 g_rims[6]; extern const char* g_rimNames[6]; extern const char* g_patNames[6]; extern const char* g_diffNames[4]; extern const int g_lapOpt[5]; extern const int g_rivOpt[4];

enum class Phase { None, Attract, Show, Intro, Count, Run, Over };
enum class Mode { Race, Trial, Season, Roam, Event };
enum class Scr { Title, Main, Setup, Garage, SeasonHub, SeasonNew, Records, Settings, Controls, Play, Pause, Results, Replay, Photo, Map, EventCard, Tune };
struct Particle { Vec3 p, v; float size, grow, t, life, rot, rv, alpha; Vec3 col; int type; float seed, soft, emis, grav, drag; };
struct Banner { std::string a, b; Col c; float t = 0, dur = 2.2f; };

struct Game {
    Track* t = nullptr; SaveData sv; Scr scr = Scr::Title, ret = Scr::Main; Phase ph = Phase::None; Mode mode = Mode::Race; bool quit = false; int envNow = -1; float scrT = 0; float uiT = 0; std::vector<Scr> stack;
    std::vector<Racer> rs; double raceT = 0; float phT = 0; int laps = 3; float acc = 0; double worldT = 0; float lights = 0; float goHold = .6f; int me = 0; std::vector<Banner> banners; float slowmo = 1; bool paused = false; float finishT = 0;
    // 되감기 / 리플레이 / 고스트
    struct Snap { double t; std::vector<Sim> s; std::vector<float> trace; size_t rep; }; std::vector<Snap> snaps; float snapT = 0; bool rewinding = false; float rewF = 0; int rewinds = 0; std::vector<std::vector<Vis>> rep; std::vector<double> repT; float repAcc = 0; double repPos = 0; float repSpeed = 1; int repCam = 0, repCar = 0; std::vector<int> repOrder; bool repUi = true;
    std::vector<float> trace, bestTrace; float delta = 0; bool hasDelta = false; struct Ghost { std::vector<Vis> f; std::vector<float> t; float lap = 0; CarLook look; int spec = 0; bool ok = false; } ghost, rec; float ghostAcc = 0; Racer ghostR; bool ghostShow = false;
    // 카메라
    Camera cam; bool camCut = true; float camYaw = 0, camDist = 5, camPitch = 0, lookYaw = 0, shakeA = 0, shakeT = 0, fovV = 60; Vec3 camVel, camPrev, camLag; int camMode = 0; float tvS = -1; Vec3 tvPos; int tvIdx = -1; float tvT = 0, tvFov = 30, heliA = 0; std::vector<Vec3> tvSpots; float orbit = .6f, orbitP = .12f, orbitD = 7.2f; Vec3 phPos; float phYaw = 0, phPit = 0, phFov = 50, phFocus = 6, phDof = 1; bool interior = false; float dofF = 0, dofS = 0;
    std::vector<Particle> parts; std::vector<ParticleV> pv; Rng rng{ 77 }; float fade = 0, fadeTo = 1, fadeSp = 2.5f; std::function<void()> afterFade; bool softFade = false; /* 값만 바꾸는 암전: 메뉴 입력을 막지 않는다 */ int selMem[24] = {}, tabMem = 0; Scr menuScr = Scr::Title; float nudge = 0; bool dragging = false; float speedFx = 0; FrameInput fi; bool hud = true; float hitFlash = 0; bool reqShot = false; float dtR = 1 / 60.f; bool demo = false; float demoIntro = .3f; float simDt = 0;
    // 메뉴
    struct Item { std::string label, val, desc; int kind = 0; float f = 0; bool tog = false; std::function<void(int)> fn; std::function<void(float)> set; bool sw = false; Vec3 col; bool on = true; }; std::vector<Item> items; int sel = 0; float selY = 0; int tab = 0; struct Hot { float x, y, w, h; int i; float sx, sw, al, ar; }; /* 줄, 막대 구간, 좌우 화살표 위치 */ std::vector<Hot> hots; float selAnim = 0; int lastSel = -1; std::vector<Vec2> mapPts; ComPtr<ID2D1PathGeometry> mapGeo; Vec2 mapC; float mapS = 1;
    struct Res { int id; std::string name; int spec; double total, best; bool me, done; int pts; }; std::vector<Res> results; bool newRec = false;

    // 변속/카메라 버튼: 설정에 따라 B·X 와 RB·LB 가 서로 바뀐다
    Btn bUp() const { return sv.set.padShift ? B_RB : B_B; } Btn bDn() const { return sv.set.padShift ? B_LB : B_X; } Btn bCam() const { return sv.set.padShift ? B_B : B_RB; } Btn bBack() const { return sv.set.padShift ? B_X : B_LB; }
    float shiftKick = 0, denyT = 0, revHint = 0, revCool = 0; void onShift(Racer& r, int from);
    float stickForAI(const Car& c, float steer) const;
    void requestShift(Racer& r, int dir); // 수동 변속 요청
    float stickCurve(float x) const; // 스틱 기울기 -> 조향 비율
    std::string demoTag; // 검증 대본의 현재 단계 이름
    void init(Track* tr); void frame(float dt); void render(); // game.cpp
    void go(Scr s, bool push = true); void goBack(); void fadeOut(std::function<void()> f, float sp = 3.2f, bool soft = false);
    void setEnv(int e); void applySettings(bool resize); void load(); void save(); CarLook myLook(int spec) const;
    void startAttract(bool cityBg = false); void startShow(); void startRace(Mode m); void restart(); void exitRace(); void finishRace(); void beginReplay(); void endReplay(); void startSeason(); void seasonPoints();
    void step(float dt); void lapLogic(Racer& r, int i, float dt); void playerInput(Racer& r, float dt); void ranks(); void record(float dt); void takeSnap(); void doRewind(float dt); void banner(const std::string& a, const std::string& b = "", Col c = WHITE, float dur = 2.2f); void saveGhost(); void loadGhost();
    // 오픈월드 (world.cpp, worldhud.cpp)
    void worldInit(); void useWorld(int w, Track* tk); void buildMap(); void startRoam(bool fromEvent = false); void startEvent(int i); void leaveWorld(); void savePos(); int trafficCount() const; void skyNow(); void worldSky(float dt); void updateNav(bool force); void setWay(Vec3 p, int ev); void addXp(int n, bool show); int totalStars() const; void skillStep(float dt); void skillCrash(float hit); void challenge(float dt); void roamFrame(float dt); void unstick(); void fastTravel(Vec3 q); void eventResult(); bool city() const { return t && t->city; }
    void worldStep(float dt); void worldBuild(float dt); void drawRoam(float dt); void drawMini(float cx, float cy, float rad); void drawBigMap(float dt); void mapInput(float dt); void drawEventCard(float dt); void drawSkill(); void worldIcons(); bool evHit() const { return In.hit[B_UP] || (In.hit[B_X] && (sv.set.autoGear || bDn() != B_X)) || In.keyHit[VK_RETURN]; } /* 이벤트 참가: 십자키 위가 언제나 되고, X 는 기어로 쓰지 않을 때만 */ void smash(const char* n, int pts); const CarSpec* mySpec(); Track* circ = nullptr; bool roamRet = false; static int tuneCost(int lv); bool cityAttract = false;
    void updateCam(float dt); void camChase(const Racer& r, float dt, int md); void camTV(const Racer& r, float dt, bool heli); void camOrbit(const Racer& r, float dt, float side); void buildTV();
    void effects(float dt); void addPart(const Particle& p); void buildFrame(float dt); void sound(float dt); // fx.cpp
    void drawHud(float dt); void drawMap(float x, float y, float s, bool cars); void drawTacho(float x, float y, const Racer& r); void prompts(std::vector<std::pair<int, std::string>> v, float y = 1036); void drawBanners(float dt); // hud.cpp
    void menu(float dt); void buildItems(); void drawMenu(float dt); void drawItems(float x, float y, float w, float rowH, float size); // menu.cpp
    const Racer& focus() const { return rs[scr == Scr::Replay ? repCar : me]; } bool playing() const { return ph == Phase::Run || ph == Phase::Count || ph == Phase::Intro; }
};
extern Game Gm;
std::string fmtTime(double t, int dec = 3); std::string fmt(const char* f, ...);
