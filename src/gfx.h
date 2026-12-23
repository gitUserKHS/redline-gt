// D3D11 얇은 래퍼: 장치, 리소스, 셰이더 캐시, 상태 객체, GPU 타이머
#pragma once
#include "core.h"
#include <d3d11_4.h>
#include <dxgi1_6.h>
#include <wrl/client.h>
using Microsoft::WRL::ComPtr;

struct Tex {
    ComPtr<ID3D11Resource> res;
    ComPtr<ID3D11ShaderResourceView> srv;
    std::vector<ComPtr<ID3D11RenderTargetView>> rtv;     // [mip * array + slice]
    std::vector<ComPtr<ID3D11DepthStencilView>> dsv;     // [slice]
    ComPtr<ID3D11DepthStencilView> dsvRO;
    std::vector<ComPtr<ID3D11UnorderedAccessView>> uav;  // [mip]
    std::vector<ComPtr<ID3D11ShaderResourceView>> mipSrv;
    int w = 0, h = 0, d = 1, mips = 1; DXGI_FORMAT fmt = DXGI_FORMAT_UNKNOWN;
    explicit operator bool() const { return res != nullptr; }
    ID3D11Texture2D* t2() const { return static_cast<ID3D11Texture2D*>(res.Get()); }
};
struct Buf {
    ComPtr<ID3D11Buffer> b; ComPtr<ID3D11ShaderResourceView> srv; ComPtr<ID3D11UnorderedAccessView> uav; u32 size = 0, stride = 0;
    explicit operator bool() const { return b != nullptr; }
};
enum TexFlags : u32 { TF_SRV = 1, TF_RTV = 2, TF_DSV = 4, TF_UAV = 8, TF_CUBE = 16, TF_MIPSRV = 32 };

enum class Layout { None, Mesh, MeshInst, Particle };
struct VS { ComPtr<ID3D11VertexShader> s; ComPtr<ID3D11InputLayout> il; };
using PS = ComPtr<ID3D11PixelShader>;
using CS = ComPtr<ID3D11ComputeShader>;

// 정점 40바이트. 도장면 반사가 계단지지 않도록 법선은 16비트.
struct Vertex { Vec3 p; int16_t n[4]; int16_t t[4]; float u, v; u8 c[4]; };
static_assert(sizeof(Vertex) == 40);
// 인스턴스 스트림: 3x4 월드 두 개(현재/이전)와 색조
struct Instance { float w[12]; float pw[12]; float tint[4]; float ext[4]; }; // ext: x 점무늬로 사라지는 정도, y 점무늬로 나타난 정도(1 이면 다 보임)
Instance makeInstance(const Mat4& w, const Mat4& pw, Vec4 tint = { 1,1,1,1 }, Vec4 ext = { 0,1,0,0 });

struct Gfx {
    ComPtr<ID3D11Device> dev; ComPtr<ID3D11DeviceContext> ctx; ComPtr<ID3D11DeviceContext1> ctx1;
    ComPtr<IDXGISwapChain1> swap; ComPtr<ID3D11Texture2D> back; ComPtr<ID3D11RenderTargetView> backRtv; // sRGB 뷰
    HWND hwnd = nullptr; int width = 0, height = 0; bool tearing = false; std::string adapter;

    // 상태 객체
    ComPtr<ID3D11SamplerState> sLinWrap, sLinClamp, sPointClamp, sAniso, sShadow, sLinMirror;
    ComPtr<ID3D11RasterizerState> rsBack, rsNone, rsFront, rsShadow, rsShadowNone, rsWire;
    ComPtr<ID3D11DepthStencilState> dsOff, dsWrite, dsRead, dsEqual, dsLess;   // dsWrite: 역깊이(GREATER_EQUAL)
    ComPtr<ID3D11BlendState> bsOff, bsAlpha, bsPremul, bsAdd, bsMul, bsDecal;

    void init(HWND h, int w, int hgt);
    void resize(int w, int h);
    void present(bool vsync);

    Tex tex2D(int w, int h, DXGI_FORMAT f, u32 flags, int mips = 1, int array = 1, const D3D11_SUBRESOURCE_DATA* init = nullptr);
    Tex tex3D(int w, int h, int d, DXGI_FORMAT f, u32 flags, int mips = 1);
    Buf cbuffer(u32 size);
    Buf vbuffer(const void* data, u32 size, bool dynamic = false);
    Buf ibuffer(const void* data, u32 size);
    Buf structured(u32 stride, u32 count, const void* data, bool dynamic, bool uav = false);
    void upload(Buf& b, const void* data, u32 size);

    VS vs(const char* file, const char* entry, Layout l, const char* defs = "");
    PS ps(const char* file, const char* entry, const char* defs = "");
    CS cs(const char* file, const char* entry, const char* defs = "");
    ComPtr<ID3DBlob> compile(const char* file, const char* entry, const char* target, const char* defs);
    // 여러 셰이더를 미리 병렬 컴파일해 캐시에 넣는다
    struct Pre { std::string file, entry, target, defs; };
    void listCache(); /* 이번에 쓴 셰이더 캐시의 목록을 cache/used.txt 로 남긴다 (dist.ps1 이 읽는다) */ void precompile(const std::vector<Pre>& list, const std::function<void(int, int)>& progress);

    void fullscreen(const PS& p);                       // 삼각형 하나로 화면 채우기
    void dispatch(const CS& c, int x, int y, int z = 1);
    void unbind();
    void viewport(int w, int h, int x = 0, int y = 0);
    bool saveScreenshot(const std::wstring& path);
    bool saveTex(ID3D11Texture2D* t, const std::wstring& path);
private:
    VS m_fsVS; void makeStates(); void makeBack();
};
extern Gfx G;

// 구간별 GPU 시간 측정 (4프레임 지연)
struct GpuTimer {
    struct Frame { ComPtr<ID3D11Query> disjoint; std::vector<ComPtr<ID3D11Query>> q; std::vector<std::string> names; int n = 0; bool used = false; };
    Frame fr[5]; int cur = 0; std::vector<std::pair<std::string, float>> result; bool enabled = true;
    void begin(); void mark(const char* name); void end();
    float total = 0;
};
extern GpuTimer GT;
