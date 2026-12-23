// 메시, 텍스처(BC7/BC5 자체 인코더 + 디스크 캐시), 재질 라이브러리
#pragma once
#include "gfx.h"
struct SubMesh { std::string name, mat; u32 start = 0, count = 0; Vec3 c; float r = 0; };
struct Mesh { Buf vb, ib; std::vector<SubMesh> subs; std::unordered_map<std::string, Mat4> nodes; Vec3 bmin, bmax, c; float r = 0; u32 tris = 0; std::vector<Vertex> cpuV; std::vector<u32> cpuI; };
struct MeshBuilder { // CPU 에서 메시를 조립 (수치 외적이 법선 방향이면 앞면)
    std::vector<Vec3> p, n; std::vector<Vec2> uv; std::vector<Vec4> c; std::vector<u32> idx; std::vector<SubMesh> subs;
    u32 v(Vec3 P, Vec3 N, Vec2 U, Vec4 C = { 1,1,1,1 }) { p.push_back(P); n.push_back(N); uv.push_back(U); c.push_back(C); return (u32)p.size() - 1; }
    void tri(u32 a, u32 b, u32 d); void quad(u32 a, u32 b, u32 d, u32 e) { tri(a, b, d); tri(a, d, e); }
    void begin(const char* name, const char* mat) { subs.push_back({ name, mat, (u32)idx.size(), 0, {}, 0 }); } void end() { subs.back().count = (u32)idx.size() - subs.back().start; }
    void box(Vec3 c, Vec3 h, const Mat4& m = Mat4(), Vec4 col = { 1,1,1,1 }); void cyl(Vec3 a, Vec3 b, float r0, float r1, int seg, Vec4 col = { 1,1,1,1 }, bool caps = true);
    Mesh build(bool keepCpu = false);
};
bool loadMesh(const std::string& name, Mesh& out, bool keepCpu = false); // assets/mesh/<name>.rmsh

struct TexData { int w = 0, h = 0; std::vector<u8> px; }; // RGBA8
bool loadImage(const std::wstring& path, TexData& out);
enum class TexKind { ColorSRGB, Linear, NormalBC5, TwoBC5, Raw };
Tex loadTexture(const std::string& name, TexKind k); // assets/tex/<name>.rtx (없으면 assets_src/tex/<name>.png 을 압축)
Tex loadTextureArray(const std::vector<std::string>& names, TexKind k);

enum MatFlag : u32 { MF_ALBEDO = 1, MF_NORMAL = 2, MF_ROUGH = 4, MF_WORLDUV = 8, MF_VCAO = 16, MF_PAINT = 32, MF_TINT = 64, MF_WET = 128, MF_FENCE = 256, MF_NOISE = 512, MF_VCCOL = 1024, MF_CARDIRT = 2048, MF_ADROW = 4096, MF_BRUSHED = 8192, MF_SCREEN = 16384, MF_PLATE = 32768, MF_SIGNAL = 65536, MF_BONUS = 131072, MF_LAMPH = 262144, MF_LAMPT = 524288, MF_CIVPLATE = 1048576 };
enum MatType : u8 { MT_OPAQUE, MT_ALPHA, MT_FOLIAGE, MT_GLASS };
struct MaterialCB { Vec4 base, base2, pbr, emis, uv; u32 flags[4]; };
struct Material { std::string name; MaterialCB cb; Tex* alb = nullptr, * nrm = nullptr, * rgh = nullptr; MatType type = MT_OPAQUE; bool twoSided = false, shadow = true; u8 sh = 0; /* 1 차도 2 보도 3 건물 (city.hlsl) */ Buf buf; bool dirty = true; };
struct MatLib { std::unordered_map<std::string, std::unique_ptr<Material>> m; std::unordered_map<std::string, std::unique_ptr<Tex>> t; void init(); Material* get(const std::string& n); Tex* tex(const std::string& n, TexKind k); Material* clone(const std::string& src, const std::string& dst); };
extern MatLib Mats;
