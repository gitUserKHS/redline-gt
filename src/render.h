// 렌더러: 디퍼드 파이프라인 전체와 장면 그리기
#pragma once
#include "assets.h"
#include "vehicle.h"

struct FrameCB {
    Mat4 view, proj, viewProj, viewProjNJ, prevVPNJ, invViewProj, casc[4];
    Vec4 camPos, sunDir, sunCol, cascSplit, cascTexel, screen, jitter, weather, fog, wind, player, sh[9], misc, trackInfo, world; // world: x 도시, y 거리 조명 세기, z 도시 블룸
};
struct ObjectCB { Mat4 w, pw; Vec4 tint, param; };
struct LightS { Vec4 posR, col, dir, ex; }; // dir.w=바깥 cos ; ex: 안쪽 cos, 스폿 여부, 최소 거칠기
struct ParticleV { Vec4 a, b, c, d; }; using RibbonV = ParticleV; // 띠: 네 꼭짓점(왼0 오0 왼1 오1), a.w b.w 앞뒤 길이 좌표, c.w 종류, d.w 묶은 색

struct EnvPreset {
    const char* name; const char* desc; float sunElev, sunAzim, haze; Vec3 E; float sunScale; float cover, dens, cirrus, seed;
    float fogD, fogH; float wet, rain, night; float wind; float evMin, evMax, key; float warm; float stars; float disc;
};
extern const std::vector<EnvPreset>& envPresets();

struct Camera { Vec3 pos{ 0,2,0 }, fwd{ 0,0,1 }, up{ 0,1,0 }; float fov = 60 * DEG; float zn = 0.10f; };
struct CarLook { Vec3 paint{ .45f,.01f,.012f }, paint2{ .8f,.8f,.8f }; float metal = .55f, rough = .38f; int pattern = 0, number = 0; Vec3 rim{ .30f,.30f,.32f }; Vec3 caliper{ .62f,.035f,.02f }; };
struct CarDraw {
    int spec = 0; Mat4 body, bodyPrev; Mat4 wheel[4], wheelPrev[4]; Mat4 hub[4], hubPrev[4]; CarLook look; float dirt = 0; float head = 0, brake = 0, reverse = 0; bool visible = true, inCube = true; int lod = 0; bool interiorCam = false; float dash = 0; // 계기판 표시값
};
enum { CV_SEDAN, CV_TAXI, CV_HATCH, CV_SUV, CV_VAN, CV_BUS, CV_TRUCK, CV_N };
struct CivGeom { float zf, zr, tr, R, wide; }; extern const CivGeom CIVG[CV_N]; // 일반 차량의 바퀴 위치
struct CivDraw { int type = 0; Mat4 w, pw; Vec3 tint; float lamp = 0, steer = 0, spin = 0, spinP = 0; }; // lamp: 전조등 0~15 + 16*제동등 0~15 + 256*방향등(1 왼 2 오 3 비상)
struct DynInst { int grp = 0; Mat4 w, pw; Vec4 tint; };      // 부서진 시설물: groups[grp] 의 메시를 다른 자세로
struct FrameInput {
    std::vector<CivDraw> civ; std::vector<DynInst> dyn; std::vector<RibbonV> ribbon;
    Camera cam; bool cut = false; float time = 0, dt = 1 / 60.f; std::vector<CarDraw> cars; std::vector<LightS> lights; std::vector<ParticleV> particles; int player = 0; Vec3 camVel;
    float motionBlur = 0.5f; float dofFocus = 0, dofStrength = 0; float fade = 1; float saturation = 1.26f; float lensRain = 0; float vignette = .32f; float chroma = .0011f; float overexpose = 1; int startLights = 0; float cubeOff = 0; float lineAssist = 0; // 0 끔, 아니면 플레이어 속도(m/s)
};
struct CarModel { Mesh hi, lo, wheelHi, wheelLo, hub; bool ok = false; };
struct CivModel { Mesh lod[4]; std::vector<Material*> mat[4]; };

struct StaticChunk { Mesh mesh; std::vector<Material*> mats; float maxDist = 1e9f; bool shadow = true; float shadowDist = 1e9f; };
struct RoadChunk { Buf vb, ib; u32 n = 0; int kind = 0; Vec3 c; float r = 0; }; // kind 0 도로 1 연석 2 갓길
struct InstGroup { Mesh* mesh = nullptr; std::vector<Material*> mats; std::vector<Mat4> w; std::vector<Vec4> tint; std::vector<float> rad; std::vector<Vec3> ctr; float maxDist = 1e9f, minDist = 0; float shadowDist = 1e9f; bool cube = true; Vec3 gc; float gr = 0; /* 묶음 전체의 경계구. 0 이면 검사 안 함 */ };
struct TCell { Vec3 c; float r; std::vector<u32> id; };
struct WorldRes { const Track* trk = nullptr; std::vector<std::unique_ptr<StaticChunk>> chunks; std::vector<RoadChunk> roads; std::vector<InstGroup> groups; Tex nearHT, farHT, splatT, zoneT; Buf impSB; u32 impCount = 0; std::vector<std::vector<Vec2>> qmm; std::vector<TCell> tcells; std::vector<TreeInst> treesCpu; int startLightGroup[5] = { -1,-1,-1,-1,-1 }, mastGroup = -1; };
struct CityRes { Buf cb, blk, bld, node, box; Tex h, vis, hmax, id, alb; Tex* sign = nullptr; };

struct GfxSettings { float renderScale = 1.0f; int quality = 2; bool vsync = true; bool ssr = true, taa = true, grass = true; };

struct Renderer {
    GfxSettings set; int rw = 0, rh = 0; EnvPreset env; int envIndex = -1; Vec3 sunDir, sunCol; Vec4 sh[9]; u32 frame = 0; float cpuMs = 0; u32 drawCalls = 0, tris = 0;
    const Track* trk = nullptr; int world = 0; WorldRes stash; CityRes city; float lampOn = 0, treeZoom = 1; bool fadeDraw = false; void useWorld(int w); // 0 서킷 1 도시
    std::vector<std::unique_ptr<StaticChunk>> chunks; std::vector<RoadChunk> roads; std::vector<InstGroup> groups; std::vector<std::unique_ptr<Mesh>> meshes; std::vector<CarModel> carModels; CivModel civ[CV_N]; Mesh civWheel; std::vector<Material*> civWheelM; void loadCivs(); Mesh trees[6]; Material* treeMats[6][2] = {}; int treeCard[6] = {}, treeN[6] = {}; u32 treeTr[6][7] = {}; static constexpr float TREE_CUT[7] = { 1, .72f, .52f, .37f, .27f, .19f, .13f }; Buf cardSB; int startLightGroup[5] = { -1,-1,-1,-1,-1 }, mastGroup = -1;

    void precompile(const std::function<void(int, int)>& p);
    void init(); void resize(int w, int h); void setTrack(const Track& t); void setEnv(int i); void setEnvDirect(const EnvPreset& e); void flowEnv(const EnvPreset& e, float dt); void loadCars(); void bakeImpostors();
    void draw(FrameInput& in); // 백버퍼에 최종 화면까지
    void addSkid(Vec3 a0, Vec3 a1, Vec3 b0, Vec3 b1, float d0, float d1, float al0, float al1); void clearSkids();
    Vec3 sunAt() const { return sunDir; } const std::vector<TreeInst>& treeList() const { return treesCpu; }
private:
    struct Frustum { Vec4 p[6]; int n = 5; bool sphere(Vec3 c, float r) const { for (int i = 0; i < n; i++) if (p[i].x * c.x + p[i].y * c.y + p[i].z * c.z + p[i].w < -r) return false; return true; } };
    static Frustum frustum(const Mat4& vp, bool ortho);
    FrameCB fcb{}; Buf cbFrame, cbObj, cbMat, cbPass, cbPost, cbSky, cbPatch, cbImp, cbGrass; Buf instVB; u32 instPos = 0; static constexpr u32 INST_MAX = 60000; Buf partVB, lightSB; Buf skidVB; u32 skidPos = 0, skidCount = 0; std::vector<Vertex> skidPend; static constexpr u32 SKID_MAX = 6 * 26000;
    // 렌더 타깃
    Tex g0, g1, g2, gmv, gem, depth, hdr, hdr2, hist[2], ao[2], ssrT, ssrH[2], halfZ, froxT[2], froxI, tileM, neighM, bloom, lumT, expT, shadowT; int histI = 0, froxH = 0, ssrI = 0; bool histOK = false; Tex cubeRaw, cubeDyn, cubeDepth; int cubeFace = 0; bool cubeInit = false;
    struct Flow { int st = 0, tile = 0; float since = 0, blend = 0; Vec4 sh0[9], sh1[9]; EnvPreset e; Vec3 sd; } flow; void skyParams(const EnvPreset& e, Vec3 sd); void applyEnv(const EnvPreset& e); Buf ribVB; Tex skyB, envB; // 하늘을 여러 프레임에 나눠 다시 그리고 이어 붙인다
    Tex skyHi, envT, transT, msT, noise3A, noise3B; Buf shBuf, shRead; Tex nearHT, farHT, splatT, zoneT; Tex layC, layN, layR, wallC, wallN, wallR; Tex* roomsT = nullptr, * grimeT = nullptr; Tex impC, impN; Buf impSB; u32 impCount = 0; Vec4 impSize[6]; Buf patchIB; Buf grassSB, grassArgs; ComPtr<ID3D11UnorderedAccessView> grassUAV; Tex black, black3, white; Tex* noiseT = nullptr, * smokeT = nullptr, * digitsT = nullptr;
    // 도시 간접광 (shaders/gi.hlsl)
    static constexpr int GI0_N = 96, GI1_N = 128, GI_L = 10; Tex citySun, giT[2][4]; Buf giP[2], cbGi; int giAt[2] = {}, sunRow = 0, giFull = 2; CS cSunMap, cProbe[2]; void cityGI(const FrameInput& in);
    // 셰이더
    VS vMesh, vInst, vFol, vImp, vTer, vRoad, vWater, vGrass, vGlass, vPart, vRain, vSkid, vRib; PS pGhost, pOpq, pOpqI, pAlp, pAlpI, pFol, pTrunk, pOpqIF, pAlpIF, pShA, pShAI, pShF, pImp, pImpS, pCube, pCubeI, pCubeA, pCubeAI, pCubeF, pCubeImp, pBake, pTer, pRoad, pKerb, pApron, pWater, pGrass, pCTer, pCRoad, pCKerb, pCApron, pCWater, pGlass, pPart, pRain, pSkid, pRib, pCity[3][2];
    PS pTAA, pLum, pDown, pUp, pTile, pNeigh, pMB, pDof, pTone, pCopy, pSkyBG; CS cHalf, cAO, cAOB, cSSR, cSSRT, cFI, cFG, cLight, cTrans, cMulti, cN1, cN2, cSky, cPre, cSH, cExp, cGrass;
    // 지형 쿼드트리
    std::vector<std::vector<Vec2>> qmm; struct PatchS { float x, z, size; int lvl; float ymin, ymax; }; std::vector<PatchS> patches; void buildPatchBounds(); void selectPatches(Vec3 cam);
    // 나무 격자
    std::vector<TCell> tcells; std::vector<TreeInst> treesCpu;
    Mat4 prevVPNJ; Vec2 prevJit; Mat4 casc[4]; float cascR[4] = {}; Vec3 cascC[4];
    enum Pass { P_GBUF, P_SHADOW, P_CUBE };
    void bindCommon(); void setFrame(const FrameCB& f); void setObj(const ObjectCB& o); void setMat(Material* m, Pass ps, bool inst, bool foliage); void bindMesh(const Mesh& m); u32 pushInst(const std::vector<Instance>& v); void drawInstanced(const Mesh& m, const SubMesh& s, u32 start, u32 n);
    void drawStatic(const Frustum& f, Vec3 cam, Pass ps, int cascade); void drawGroups(const Frustum& f, Vec3 cam, Pass ps, int cascade); void drawTrees(const Frustum& f, Vec3 cam, Pass ps, int cascade); void drawImpostors(Pass ps, float a, float b, bool light); void drawTerrain(const Frustum& f, Pass ps); void drawRoads(const Frustum& f, Pass ps); void drawCars(const Frustum& f, const FrameInput& in, Vec3 cam, Pass ps, int cascade); void drawCivs(const Frustum& f, const FrameInput& in, Vec3 cam, Pass ps, int cascade); void drawGrass(const Frustum& f); void drawGlass(const Frustum& f, const FrameInput& in);
    void shadows(const FrameInput& in, const Mat4& vp); void cube(FrameInput& in); void post(const FrameInput& in);
    void srv(int slot, const Tex& t) { ID3D11ShaderResourceView* s = t.srv.Get(); G.ctx->PSSetShaderResources(slot, 1, &s); } void csrv(int slot, const Tex& t) { ID3D11ShaderResourceView* s = t.srv.Get(); G.ctx->CSSetShaderResources(slot, 1, &s); } void cuav(int slot, const Tex& t, int mip = 0) { ID3D11UnorderedAccessView* u = t.uav[mip].Get(); G.ctx->CSSetUnorderedAccessViews(slot, 1, &u, nullptr); } void cuavNull(int slot) { ID3D11UnorderedAccessView* u = nullptr; G.ctx->CSSetUnorderedAccessViews(slot, 1, &u, nullptr); } void csrvNull(int slot) { ID3D11ShaderResourceView* u = nullptr; G.ctx->CSSetShaderResources(slot, 1, &u); }
};
extern Renderer R;
