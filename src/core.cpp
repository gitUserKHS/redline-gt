#include "core.h"
#include <cstdarg>
#include <condition_variable>

Mat4 inverse(const Mat4& M) {
    const float* m = &M.m[0][0]; float inv[16];
    inv[0]=m[5]*m[10]*m[15]-m[5]*m[11]*m[14]-m[9]*m[6]*m[15]+m[9]*m[7]*m[14]+m[13]*m[6]*m[11]-m[13]*m[7]*m[10];
    inv[4]=-m[4]*m[10]*m[15]+m[4]*m[11]*m[14]+m[8]*m[6]*m[15]-m[8]*m[7]*m[14]-m[12]*m[6]*m[11]+m[12]*m[7]*m[10];
    inv[8]=m[4]*m[9]*m[15]-m[4]*m[11]*m[13]-m[8]*m[5]*m[15]+m[8]*m[7]*m[13]+m[12]*m[5]*m[11]-m[12]*m[7]*m[9];
    inv[12]=-m[4]*m[9]*m[14]+m[4]*m[10]*m[13]+m[8]*m[5]*m[14]-m[8]*m[6]*m[13]-m[12]*m[5]*m[10]+m[12]*m[6]*m[9];
    inv[1]=-m[1]*m[10]*m[15]+m[1]*m[11]*m[14]+m[9]*m[2]*m[15]-m[9]*m[3]*m[14]-m[13]*m[2]*m[11]+m[13]*m[3]*m[10];
    inv[5]=m[0]*m[10]*m[15]-m[0]*m[11]*m[14]-m[8]*m[2]*m[15]+m[8]*m[3]*m[14]+m[12]*m[2]*m[11]-m[12]*m[3]*m[10];
    inv[9]=-m[0]*m[9]*m[15]+m[0]*m[11]*m[13]+m[8]*m[1]*m[15]-m[8]*m[3]*m[13]-m[12]*m[1]*m[11]+m[12]*m[3]*m[9];
    inv[13]=m[0]*m[9]*m[14]-m[0]*m[10]*m[13]-m[8]*m[1]*m[14]+m[8]*m[2]*m[13]+m[12]*m[1]*m[10]-m[12]*m[2]*m[9];
    inv[2]=m[1]*m[6]*m[15]-m[1]*m[7]*m[14]-m[5]*m[2]*m[15]+m[5]*m[3]*m[14]+m[13]*m[2]*m[7]-m[13]*m[3]*m[6];
    inv[6]=-m[0]*m[6]*m[15]+m[0]*m[7]*m[14]+m[4]*m[2]*m[15]-m[4]*m[3]*m[14]-m[12]*m[2]*m[7]+m[12]*m[3]*m[6];
    inv[10]=m[0]*m[5]*m[15]-m[0]*m[7]*m[13]-m[4]*m[1]*m[15]+m[4]*m[3]*m[13]+m[12]*m[1]*m[7]-m[12]*m[3]*m[5];
    inv[14]=-m[0]*m[5]*m[14]+m[0]*m[6]*m[13]+m[4]*m[1]*m[14]-m[4]*m[2]*m[13]-m[12]*m[1]*m[6]+m[12]*m[2]*m[5];
    inv[3]=-m[1]*m[6]*m[11]+m[1]*m[7]*m[10]+m[5]*m[2]*m[11]-m[5]*m[3]*m[10]-m[9]*m[2]*m[7]+m[9]*m[3]*m[6];
    inv[7]=m[0]*m[6]*m[11]-m[0]*m[7]*m[10]-m[4]*m[2]*m[11]+m[4]*m[3]*m[10]+m[8]*m[2]*m[7]-m[8]*m[3]*m[6];
    inv[11]=-m[0]*m[5]*m[11]+m[0]*m[7]*m[9]+m[4]*m[1]*m[11]-m[4]*m[3]*m[9]-m[8]*m[1]*m[7]+m[8]*m[3]*m[5];
    inv[15]=m[0]*m[5]*m[10]-m[0]*m[6]*m[9]-m[4]*m[1]*m[10]+m[4]*m[2]*m[9]+m[8]*m[1]*m[6]-m[8]*m[2]*m[5];
    float det = m[0]*inv[0]+m[1]*inv[4]+m[2]*inv[8]+m[3]*inv[12];
    Mat4 r; if (det == 0) return r; det = 1.0f / det;
    for (int i = 0; i < 16; i++) (&r.m[0][0])[i] = inv[i] * det;
    return r;
}

static inline float grad2(u32 h, float x, float y) {
    static const float g[8][2] = { {1,0},{-1,0},{0,1},{0,-1},{.7071f,.7071f},{-.7071f,.7071f},{.7071f,-.7071f},{-.7071f,-.7071f} };
    const float* v = g[h & 7]; return v[0] * x + v[1] * y;
}
float perlin2(float x, float y, u32 seed) {
    float fx = std::floor(x), fy = std::floor(y); int ix = (int)fx, iy = (int)fy; x -= fx; y -= fy;
    float u = x*x*x*(x*(x*6-15)+10), v = y*y*y*(y*(y*6-15)+10);
    float a = grad2(hash2(ix, iy, seed), x, y), b = grad2(hash2(ix+1, iy, seed), x-1, y);
    float c = grad2(hash2(ix, iy+1, seed), x, y-1), d = grad2(hash2(ix+1, iy+1, seed), x-1, y-1);
    return 1.5f * lerpf(lerpf(a, b, u), lerpf(c, d, u), v);
}
float fbm2(float x, float y, int oct, u32 seed, float gain, float lac) {
    float s = 0, a = 0.5f;
    for (int i = 0; i < oct; i++) { s += a * perlin2(x, y, seed + i * 17); float nx = x * lac * 0.8f - y * lac * 0.6f, ny = x * lac * 0.6f + y * lac * 0.8f; x = nx; y = ny; a *= gain; }
    return s;
}
float ridged2(float x, float y, int oct, u32 seed) {
    float s = 0, a = 0.5f, w = 1;
    for (int i = 0; i < oct; i++) {
        float n = 1 - std::fabs(perlin2(x, y, seed + i * 31)); n *= n; n *= w; w = saturate(n * 1.8f); s += n * a;
        float nx = x * 1.65f - y * 1.2f, ny = x * 1.2f + y * 1.65f; x = nx; y = ny; a *= 0.5f;
    }
    return s;
}

static FILE* g_log = nullptr; static std::mutex g_logMx;
void logInit(const std::wstring& path) { _wfopen_s(&g_log, path.c_str(), L"wb"); }
static void vlog(const char* fmt, va_list ap) {
    char buf[2048]; vsnprintf(buf, sizeof buf - 2, fmt, ap); strcat_s(buf, "\n");
    std::lock_guard<std::mutex> l(g_logMx);
    if (g_log) { fputs(buf, g_log); fflush(g_log); }
    fputs(buf, stdout); fflush(stdout); OutputDebugStringA(buf);
}
void logf(const char* fmt, ...) { va_list ap; va_start(ap, fmt); vlog(fmt, ap); va_end(ap); }
bool g_noDialogs = false;
void fatal(const char* fmt, ...) {
    va_list ap; va_start(ap, fmt); char buf[2048]; vsnprintf(buf, sizeof buf, fmt, ap); va_end(ap);
    logf("[치명적 오류] %s", buf);
    if (!g_noDialogs) MessageBoxW(nullptr, widen(buf).c_str(), L"REDLINE GT", MB_ICONERROR | MB_OK);
    ExitProcess(1);
}
double nowSec() { static LARGE_INTEGER f = [] { LARGE_INTEGER x; QueryPerformanceFrequency(&x); return x; }(); LARGE_INTEGER c; QueryPerformanceCounter(&c); return (double)c.QuadPart / (double)f.QuadPart; }
std::wstring widen(const std::string& s) { int n = MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), nullptr, 0); std::wstring w(n, 0); MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), w.data(), n); return w; }
std::string narrow(const std::wstring& s) { int n = WideCharToMultiByte(CP_UTF8, 0, s.data(), (int)s.size(), nullptr, 0, nullptr, nullptr); std::string r(n, 0); WideCharToMultiByte(CP_UTF8, 0, s.data(), (int)s.size(), r.data(), n, nullptr, nullptr); return r; }
bool fileExists(const std::wstring& p) { return GetFileAttributesW(p.c_str()) != INVALID_FILE_ATTRIBUTES; }
std::wstring rootDir() {
    static std::wstring root = [] {
        wchar_t b[1024]; GetModuleFileNameW(nullptr, b, 1024); std::wstring d = b; d = d.substr(0, d.find_last_of(L"\\/"));
        for (int i = 0; i < 4; i++) { if (fileExists(d + L"\\shaders\\common.hlsli")) return d + L"\\"; auto p = d.find_last_of(L"\\/"); if (p == std::wstring::npos) break; d = d.substr(0, p); }
        return std::wstring(L".\\");
    }();
    return root;
}
bool readFile(const std::wstring& path, std::vector<u8>& out) {
    FILE* f = nullptr; if (_wfopen_s(&f, path.c_str(), L"rb") || !f) return false;
    _fseeki64(f, 0, SEEK_END); size_t n = (size_t)_ftelli64(f); _fseeki64(f, 0, SEEK_SET); out.resize(n);
    size_t r = n ? fread(out.data(), 1, n, f) : 0; fclose(f); return r == n;
}
bool writeFile(const std::wstring& path, const void* data, size_t n) {
    std::wstring tmp = path + L".tmp"; FILE* f = nullptr; if (_wfopen_s(&f, tmp.c_str(), L"wb") || !f) return false;
    size_t w = fwrite(data, 1, n, f); fclose(f); if (w != n) return false;
    return MoveFileExW(tmp.c_str(), path.c_str(), MOVEFILE_REPLACE_EXISTING) != 0;
}

// 간단한 상주 작업자 풀
namespace {
struct Pool {
    std::vector<std::thread> th; std::mutex m; std::condition_variable cv, done;
    const std::function<void(int)>* fn = nullptr; std::atomic<int> next{ 0 }; int n = 0, grain = 1, active = 0; u64 gen = 0; bool quit = false;
    std::mutex callMx;
    Pool() { int c = std::max(1, (int)std::thread::hardware_concurrency() - 1); for (int i = 0; i < c; i++) th.emplace_back([this] { loop(); }); }
    ~Pool() { { std::lock_guard<std::mutex> l(m); quit = true; } cv.notify_all(); for (auto& t : th) t.join(); }
    void work() { for (;;) { int i = next.fetch_add(grain); if (i >= n) break; int e = std::min(n, i + grain); for (; i < e; i++) (*fn)(i); } }
    void loop() { u64 seen = 0; for (;;) { std::unique_lock<std::mutex> l(m); cv.wait(l, [&] { return quit || gen != seen; }); if (quit) return; seen = gen; if (!fn) continue; active++; l.unlock(); work(); l.lock(); if (--active == 0) done.notify_all(); } }
};
thread_local bool t_inPool = false;
}
void noPool() { t_inPool = true; }
void parallelFor(int n, const std::function<void(int)>& fn, int grain) {
    static Pool* pool = new Pool; // 종료 순서 문제를 피하려고 일부러 해제하지 않는다
    if (n <= 0) return;
    if (n == 1 || t_inPool || !pool->callMx.try_lock()) { for (int i = 0; i < n; i++) fn(i); return; }
    std::function<void(int)> wrapped = [&](int i) { t_inPool = true; fn(i); t_inPool = false; };
    { std::lock_guard<std::mutex> l(pool->m); pool->fn = &wrapped; pool->n = n; pool->grain = std::max(1, grain); pool->next = 0; pool->gen++; }
    pool->cv.notify_all(); pool->work();
    { std::unique_lock<std::mutex> l(pool->m); pool->done.wait(l, [&] { return pool->active == 0; }); pool->fn = nullptr; }
    pool->callMx.unlock();
}
