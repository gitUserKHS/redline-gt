// 공통 기반: 수학, 난수, 노이즈, 로그, 병렬 처리
// 좌표계: 왼손 좌표계, X=오른쪽, Y=위, Z=앞. 행 벡터 규약(v * M).
#pragma once
#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#undef near
#undef far
#undef FAR
#undef NEAR
#define FAR
#define NEAR
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <cstring>
#include <string>
#include <vector>
#include <array>
#include <algorithm>
#include <functional>
#include <memory>
#include <thread>
#include <mutex>
#include <atomic>
#include <unordered_map>

using u8 = uint8_t; using u16 = uint16_t; using u32 = uint32_t; using u64 = uint64_t; using i32 = int32_t; using i8 = int8_t; using i16 = int16_t;

constexpr float PI = 3.14159265358979f;
constexpr float DEG = PI / 180.0f;

template <class T> inline T clampv(T v, T a, T b) { return v < a ? a : (v > b ? b : v); }
inline float saturate(float v) { return clampv(v, 0.0f, 1.0f); }
inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
inline float smoothstepf(float a, float b, float x) { float t = saturate((x - a) / (b - a)); return t * t * (3 - 2 * t); }
inline float sqr(float x) { return x * x; }
inline float signf(float x) { return x < 0 ? -1.0f : 1.0f; }
// 프레임 시간에 무관한 지수 감쇠 보간 계수
inline float damp(float rate, float dt) { return 1.0f - std::exp(-rate * dt); }
inline float wrapPi(float a) { while (a > PI) a -= 2 * PI; while (a < -PI) a += 2 * PI; return a; }

struct Vec2 { float x = 0, y = 0; };
inline Vec2 operator+(Vec2 a, Vec2 b) { return { a.x + b.x, a.y + b.y }; }
inline Vec2 operator-(Vec2 a, Vec2 b) { return { a.x - b.x, a.y - b.y }; }
inline Vec2 operator*(Vec2 a, float s) { return { a.x * s, a.y * s }; }
inline float dot(Vec2 a, Vec2 b) { return a.x * b.x + a.y * b.y; }
inline float cross(Vec2 a, Vec2 b) { return a.x * b.y - a.y * b.x; }
inline float length(Vec2 a) { return std::sqrt(dot(a, a)); }

struct Vec3 {
    float x = 0, y = 0, z = 0;
    Vec3() = default;
    constexpr Vec3(float a, float b, float c) : x(a), y(b), z(c) {}
    explicit constexpr Vec3(float s) : x(s), y(s), z(s) {}
    float& operator[](int i) { return (&x)[i]; }
    float operator[](int i) const { return (&x)[i]; }
    Vec3& operator+=(Vec3 b) { x += b.x; y += b.y; z += b.z; return *this; }
    Vec3& operator-=(Vec3 b) { x -= b.x; y -= b.y; z -= b.z; return *this; }
    Vec3& operator*=(float s) { x *= s; y *= s; z *= s; return *this; }
};
inline Vec3 operator+(Vec3 a, Vec3 b) { return { a.x + b.x, a.y + b.y, a.z + b.z }; }
inline Vec3 operator-(Vec3 a, Vec3 b) { return { a.x - b.x, a.y - b.y, a.z - b.z }; }
inline Vec3 operator-(Vec3 a) { return { -a.x, -a.y, -a.z }; }
inline Vec3 operator*(Vec3 a, float s) { return { a.x * s, a.y * s, a.z * s }; }
inline Vec3 operator*(float s, Vec3 a) { return a * s; }
inline Vec3 operator*(Vec3 a, Vec3 b) { return { a.x * b.x, a.y * b.y, a.z * b.z }; }
inline Vec3 operator/(Vec3 a, float s) { return a * (1.0f / s); }
inline float dot(Vec3 a, Vec3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline Vec3 cross(Vec3 a, Vec3 b) { return { a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x }; }
inline float length(Vec3 a) { return std::sqrt(dot(a, a)); }
inline Vec3 normalize(Vec3 a) { float l = length(a); return l > 1e-12f ? a / l : Vec3(0, 1, 0); }
inline Vec3 lerp(Vec3 a, Vec3 b, float t) { return a + (b - a) * t; }
inline Vec3 vmin(Vec3 a, Vec3 b) { return { std::min(a.x, b.x), std::min(a.y, b.y), std::min(a.z, b.z) }; }
inline Vec3 vmax(Vec3 a, Vec3 b) { return { std::max(a.x, b.x), std::max(a.y, b.y), std::max(a.z, b.z) }; }

struct Vec4 {
    float x = 0, y = 0, z = 0, w = 0;
    Vec4() = default;
    constexpr Vec4(float a, float b, float c, float d) : x(a), y(b), z(c), w(d) {}
    constexpr Vec4(Vec3 v, float d) : x(v.x), y(v.y), z(v.z), w(d) {}
    Vec3 xyz() const { return { x, y, z }; }
};
inline Vec4 lerp(Vec4 a, Vec4 b, float t) { return { lerpf(a.x,b.x,t), lerpf(a.y,b.y,t), lerpf(a.z,b.z,t), lerpf(a.w,b.w,t) }; }

struct Quat { float x = 0, y = 0, z = 0, w = 1; };
inline Quat operator*(Quat a, Quat b) { // a 먼저가 아니라 해밀턴 곱: rotate(a*b, v) = rotate(a, rotate(b, v))
    return { a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
             a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
             a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w,
             a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z };
}
inline Quat normalize(Quat q) { float l = std::sqrt(q.x*q.x+q.y*q.y+q.z*q.z+q.w*q.w); if (l < 1e-12f) return {}; l = 1/l; return { q.x*l,q.y*l,q.z*l,q.w*l }; }
inline Quat conj(Quat q) { return { -q.x,-q.y,-q.z,q.w }; }
inline Quat axisAngle(Vec3 ax, float a) { ax = normalize(ax); float s = std::sin(a * 0.5f); return { ax.x*s, ax.y*s, ax.z*s, std::cos(a * 0.5f) }; }
inline Vec3 rotate(Quat q, Vec3 v) { Vec3 u(q.x, q.y, q.z); Vec3 t = cross(u, v) * 2.0f; return v + t * q.w + cross(u, t); }
inline Quat nlerp(Quat a, Quat b, float t) {
    float d = a.x*b.x+a.y*b.y+a.z*b.z+a.w*b.w; float s = d < 0 ? -1.0f : 1.0f;
    return normalize(Quat{ lerpf(a.x,b.x*s,t), lerpf(a.y,b.y*s,t), lerpf(a.z,b.z*s,t), lerpf(a.w,b.w*s,t) });
}

struct Mat4 {
    float m[4][4] = { {1,0,0,0},{0,1,0,0},{0,0,1,0},{0,0,0,1} };
    Vec3 row(int i) const { return { m[i][0], m[i][1], m[i][2] }; }
    void setRow(int i, Vec3 v) { m[i][0] = v.x; m[i][1] = v.y; m[i][2] = v.z; }
    Vec3 pos() const { return row(3); }
};
inline Mat4 operator*(const Mat4& a, const Mat4& b) {
    Mat4 r;
    for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++)
        r.m[i][j] = a.m[i][0]*b.m[0][j] + a.m[i][1]*b.m[1][j] + a.m[i][2]*b.m[2][j] + a.m[i][3]*b.m[3][j];
    return r;
}
inline Vec3 xformPoint(Vec3 p, const Mat4& M) { return { p.x*M.m[0][0]+p.y*M.m[1][0]+p.z*M.m[2][0]+M.m[3][0], p.x*M.m[0][1]+p.y*M.m[1][1]+p.z*M.m[2][1]+M.m[3][1], p.x*M.m[0][2]+p.y*M.m[1][2]+p.z*M.m[2][2]+M.m[3][2] }; }
inline Vec3 xformDir(Vec3 p, const Mat4& M) { return { p.x*M.m[0][0]+p.y*M.m[1][0]+p.z*M.m[2][0], p.x*M.m[0][1]+p.y*M.m[1][1]+p.z*M.m[2][1], p.x*M.m[0][2]+p.y*M.m[1][2]+p.z*M.m[2][2] }; }
inline Vec4 xform4(Vec4 p, const Mat4& M) { Vec4 r; float* o = &r.x; for (int j = 0; j < 4; j++) o[j] = p.x*M.m[0][j]+p.y*M.m[1][j]+p.z*M.m[2][j]+p.w*M.m[3][j]; return r; }
inline Mat4 translation(Vec3 t) { Mat4 r; r.setRow(3, t); return r; }
inline Mat4 scaling(Vec3 s) { Mat4 r; r.m[0][0] = s.x; r.m[1][1] = s.y; r.m[2][2] = s.z; return r; }
inline Mat4 fromQuat(Quat q, Vec3 t = {}) { Mat4 r; r.setRow(0, rotate(q, { 1,0,0 })); r.setRow(1, rotate(q, { 0,1,0 })); r.setRow(2, rotate(q, { 0,0,1 })); r.setRow(3, t); return r; }
inline Mat4 rotX(float a) { return fromQuat(axisAngle({ 1,0,0 }, a)); }
inline Mat4 rotY(float a) { return fromQuat(axisAngle({ 0,1,0 }, a)); }
inline Mat4 rotZ(float a) { return fromQuat(axisAngle({ 0,0,1 }, a)); }
inline Mat4 basis(Vec3 right, Vec3 up, Vec3 fwd, Vec3 pos) { Mat4 r; r.setRow(0, right); r.setRow(1, up); r.setRow(2, fwd); r.setRow(3, pos); return r; }
inline Quat quatFromBasis(Vec3 X, Vec3 Y, Vec3 Z) { // 정규 직교 기저 -> 쿼터니언
    float m00 = X.x, m01 = Y.x, m02 = Z.x, m10 = X.y, m11 = Y.y, m12 = Z.y, m20 = X.z, m21 = Y.z, m22 = Z.z;
    float t = m00 + m11 + m22; Quat q;
    if (t > 0) { float s = std::sqrt(t + 1) * 2; q = { (m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, 0.25f * s }; }
    else if (m00 > m11 && m00 > m22) { float s = std::sqrt(1 + m00 - m11 - m22) * 2; q = { 0.25f*s, (m01+m10)/s, (m02+m20)/s, (m21-m12)/s }; }
    else if (m11 > m22) { float s = std::sqrt(1 + m11 - m00 - m22) * 2; q = { (m01+m10)/s, 0.25f*s, (m12+m21)/s, (m02-m20)/s }; }
    else { float s = std::sqrt(1 + m22 - m00 - m11) * 2; q = { (m02+m20)/s, (m12+m21)/s, 0.25f*s, (m10-m01)/s }; }
    return normalize(q);
}
inline Mat4 lookTo(Vec3 eye, Vec3 dir, Vec3 up) { // 뷰 행렬
    Vec3 z = normalize(dir), x = normalize(cross(up, z)), y = cross(z, x); Mat4 r;
    r.m[0][0]=x.x; r.m[0][1]=y.x; r.m[0][2]=z.x; r.m[1][0]=x.y; r.m[1][1]=y.y; r.m[1][2]=z.y; r.m[2][0]=x.z; r.m[2][1]=y.z; r.m[2][2]=z.z;
    r.m[3][0]=-dot(x,eye); r.m[3][1]=-dot(y,eye); r.m[3][2]=-dot(z,eye); return r;
}
inline Mat4 perspRevZ(float fovY, float aspect, float zn, float jx = 0, float jy = 0) { // 역깊이, 무한 원평면
    float sy = 1.0f / std::tan(fovY * 0.5f); Mat4 r; memset(r.m, 0, sizeof r.m);
    r.m[0][0] = sy / aspect; r.m[1][1] = sy; r.m[2][0] = jx; r.m[2][1] = jy; r.m[2][3] = 1; r.m[3][2] = zn; return r;
}
inline Mat4 orthoLH(float w, float h, float zn, float zf) { Mat4 r; r.m[0][0] = 2/w; r.m[1][1] = 2/h; r.m[2][2] = 1/(zf-zn); r.m[3][2] = -zn/(zf-zn); return r; }
Mat4 inverse(const Mat4& a);

// 난수 / 노이즈 -------------------------------------------------------------
struct Rng {
    u64 s; explicit Rng(u64 seed = 1) : s(seed * 0x9E3779B97F4A7C15ull + 0x1234567) { next(); next(); }
    u32 next() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return (u32)(s >> 32); }
    float f() { return (next() >> 8) * (1.0f / 16777216.0f); }
    float range(float a, float b) { return a + (b - a) * f(); }
    int irange(int a, int b) { return a + (int)(next() % (u32)(b - a + 1)); }
};
inline u32 hash2(int x, int y, u32 seed = 0) { u32 h = (u32)x * 374761393u + (u32)y * 668265263u + seed * 2246822519u; h = (h ^ (h >> 13)) * 1274126177u; return h ^ (h >> 16); }
float perlin2(float x, float y, u32 seed = 0);               // [-1,1]
float fbm2(float x, float y, int oct, u32 seed = 0, float gain = 0.5f, float lac = 2.03f);
float ridged2(float x, float y, int oct, u32 seed = 0);      // [0,1]

// 유틸 -----------------------------------------------------------------------
void logInit(const std::wstring& path);
void logf(const char* fmt, ...);
[[noreturn]] void fatal(const char* fmt, ...);
double nowSec();
std::wstring rootDir();                                       // 프로젝트 루트(에셋/셰이더가 있는 곳)
std::wstring widen(const std::string& s);
std::string narrow(const std::wstring& s);
bool readFile(const std::wstring& path, std::vector<u8>& out);
bool writeFile(const std::wstring& path, const void* data, size_t n);
bool fileExists(const std::wstring& path);
void parallelFor(int n, const std::function<void(int)>& fn, int grain = 1);
void noPool(); // 이 스레드의 parallelFor 를 혼자 돌게 한다 (주 스레드의 작업 풀을 뺏지 않도록)
