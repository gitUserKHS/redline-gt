#include "gfx.h"
#include <d3dcompiler.h>
#include <set>
#include <wincodec.h>
#include <set>
Gfx G; GpuTimer GT;
#define HR(x) do { HRESULT _h = (x); if (FAILED(_h)) fatal("D3D 오류 0x%08X (%s:%d)\n%s", (unsigned)_h, __FILE__, __LINE__, #x); } while (0)

Instance makeInstance(const Mat4& w, const Mat4& pw, Vec4 tint, Vec4 ext) {
    Instance i; for (int r = 0; r < 4; r++) for (int c = 0; c < 3; c++) { i.w[c * 4 + r] = w.m[r][c]; i.pw[c * 4 + r] = pw.m[r][c]; }
    i.tint[0] = tint.x; i.tint[1] = tint.y; i.tint[2] = tint.z; i.tint[3] = tint.w; i.ext[0] = ext.x; i.ext[1] = ext.y; i.ext[2] = ext.z; i.ext[3] = ext.w; return i;
}

void Gfx::init(HWND h, int w, int hgt) {
    hwnd = h; UINT fl = D3D11_CREATE_DEVICE_BGRA_SUPPORT;
#ifdef _DEBUG
    fl |= D3D11_CREATE_DEVICE_DEBUG;
#endif
    ComPtr<IDXGIFactory6> fac; HR(CreateDXGIFactory2(0, IID_PPV_ARGS(&fac)));
    ComPtr<IDXGIAdapter1> ad; fac->EnumAdapterByGpuPreference(0, DXGI_GPU_PREFERENCE_HIGH_PERFORMANCE, IID_PPV_ARGS(&ad));
    D3D_FEATURE_LEVEL want[] = { D3D_FEATURE_LEVEL_11_1, D3D_FEATURE_LEVEL_11_0 }, got;
    HRESULT hr = D3D11CreateDevice(ad.Get(), ad ? D3D_DRIVER_TYPE_UNKNOWN : D3D_DRIVER_TYPE_HARDWARE, nullptr, fl, want, 2, D3D11_SDK_VERSION, &dev, &got, &ctx);
    if (FAILED(hr)) hr = D3D11CreateDevice(nullptr, D3D_DRIVER_TYPE_HARDWARE, nullptr, D3D11_CREATE_DEVICE_BGRA_SUPPORT, want, 2, D3D11_SDK_VERSION, &dev, &got, &ctx);
    HR(hr); ctx.As(&ctx1);
    ComPtr<ID3D11Multithread> mt; if (SUCCEEDED(ctx.As(&mt))) mt->SetMultithreadProtected(TRUE);
    if (ad) { DXGI_ADAPTER_DESC1 d; ad->GetDesc1(&d); adapter = narrow(d.Description); }
    logf("[그래픽] %s, feature level %x", adapter.c_str(), (unsigned)got);
    BOOL t = FALSE; fac->CheckFeatureSupport(DXGI_FEATURE_PRESENT_ALLOW_TEARING, &t, sizeof t); tearing = t;
    DXGI_SWAP_CHAIN_DESC1 sd = {}; sd.Width = w; sd.Height = hgt; sd.Format = DXGI_FORMAT_B8G8R8A8_UNORM; sd.SampleDesc.Count = 1;
    sd.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT; sd.BufferCount = 3; sd.SwapEffect = DXGI_SWAP_EFFECT_FLIP_DISCARD; sd.Flags = tearing ? DXGI_SWAP_CHAIN_FLAG_ALLOW_TEARING : 0; sd.Scaling = DXGI_SCALING_STRETCH;
    HR(fac->CreateSwapChainForHwnd(dev.Get(), h, &sd, nullptr, nullptr, &swap)); fac->MakeWindowAssociation(h, DXGI_MWA_NO_ALT_ENTER);
    ComPtr<IDXGIDevice1> dd; if (SUCCEEDED(dev.As(&dd))) dd->SetMaximumFrameLatency(2);
    width = w; height = hgt; makeBack(); makeStates(); CreateDirectoryW((rootDir() + L"cache").c_str(), nullptr);
    m_fsVS = vs("post.hlsl", "FullscreenVS", Layout::None);
}
void Gfx::makeBack() {
    HR(swap->GetBuffer(0, IID_PPV_ARGS(&back))); D3D11_RENDER_TARGET_VIEW_DESC rd = {}; rd.Format = DXGI_FORMAT_B8G8R8A8_UNORM_SRGB; rd.ViewDimension = D3D11_RTV_DIMENSION_TEXTURE2D;
    HR(dev->CreateRenderTargetView(back.Get(), &rd, &backRtv));
}
void Gfx::resize(int w, int h) {
    if (w <= 0 || h <= 0 || (w == width && h == height)) return;
    ctx->OMSetRenderTargets(0, nullptr, nullptr); backRtv.Reset(); back.Reset(); ctx->ClearState(); ctx->Flush();
    HR(swap->ResizeBuffers(0, w, h, DXGI_FORMAT_UNKNOWN, tearing ? DXGI_SWAP_CHAIN_FLAG_ALLOW_TEARING : 0)); width = w; height = h; makeBack();
}
void Gfx::present(bool vsync) {
    HRESULT hr = swap->Present(vsync ? 1 : 0, (!vsync && tearing) ? DXGI_PRESENT_ALLOW_TEARING : 0);
    if (hr == DXGI_ERROR_DEVICE_REMOVED || hr == DXGI_ERROR_DEVICE_RESET) fatal("GPU 장치가 초기화되었습니다 (0x%08X). 그래픽 드라이버를 확인해 주세요.", (unsigned)dev->GetDeviceRemovedReason());
}
void Gfx::makeStates() {
    auto samp = [&](D3D11_FILTER f, D3D11_TEXTURE_ADDRESS_MODE a, int an, D3D11_COMPARISON_FUNC c, float bias = 0) { D3D11_SAMPLER_DESC d = {}; d.Filter = f; d.AddressU = d.AddressV = d.AddressW = a; d.MaxAnisotropy = an; d.ComparisonFunc = c; d.MaxLOD = D3D11_FLOAT32_MAX; d.MipLODBias = bias; ComPtr<ID3D11SamplerState> s; HR(dev->CreateSamplerState(&d, &s)); return s; };
    sLinWrap = samp(D3D11_FILTER_MIN_MAG_MIP_LINEAR, D3D11_TEXTURE_ADDRESS_WRAP, 1, D3D11_COMPARISON_NEVER);
    sLinClamp = samp(D3D11_FILTER_MIN_MAG_MIP_LINEAR, D3D11_TEXTURE_ADDRESS_CLAMP, 1, D3D11_COMPARISON_NEVER);
    sLinMirror = samp(D3D11_FILTER_MIN_MAG_MIP_LINEAR, D3D11_TEXTURE_ADDRESS_MIRROR, 1, D3D11_COMPARISON_NEVER);
    sPointClamp = samp(D3D11_FILTER_MIN_MAG_MIP_POINT, D3D11_TEXTURE_ADDRESS_CLAMP, 1, D3D11_COMPARISON_NEVER);
    sAniso = samp(D3D11_FILTER_ANISOTROPIC, D3D11_TEXTURE_ADDRESS_WRAP, 8, D3D11_COMPARISON_NEVER, -0.4f);
    sShadow = samp(D3D11_FILTER_COMPARISON_MIN_MAG_LINEAR_MIP_POINT, D3D11_TEXTURE_ADDRESS_CLAMP, 1, D3D11_COMPARISON_LESS_EQUAL);
    auto rs = [&](D3D11_CULL_MODE c, int bias, float slope, bool clip, D3D11_FILL_MODE fm = D3D11_FILL_SOLID) { D3D11_RASTERIZER_DESC d = {}; d.FillMode = fm; d.CullMode = c; d.DepthBias = bias; d.SlopeScaledDepthBias = slope; d.DepthClipEnable = clip; ComPtr<ID3D11RasterizerState> r; HR(dev->CreateRasterizerState(&d, &r)); return r; };
    rsBack = rs(D3D11_CULL_BACK, 0, 0, true); rsNone = rs(D3D11_CULL_NONE, 0, 0, true); rsFront = rs(D3D11_CULL_FRONT, 0, 0, true);
    rsShadow = rs(D3D11_CULL_BACK, 40, 1.8f, false); rsShadowNone = rs(D3D11_CULL_NONE, 40, 1.8f, false); rsWire = rs(D3D11_CULL_NONE, 0, 0, true, D3D11_FILL_WIREFRAME);
    auto ds = [&](bool en, bool wr, D3D11_COMPARISON_FUNC f) { D3D11_DEPTH_STENCIL_DESC d = {}; d.DepthEnable = en; d.DepthWriteMask = wr ? D3D11_DEPTH_WRITE_MASK_ALL : D3D11_DEPTH_WRITE_MASK_ZERO; d.DepthFunc = f; ComPtr<ID3D11DepthStencilState> s; HR(dev->CreateDepthStencilState(&d, &s)); return s; };
    dsOff = ds(false, false, D3D11_COMPARISON_ALWAYS); dsWrite = ds(true, true, D3D11_COMPARISON_GREATER_EQUAL); dsRead = ds(true, false, D3D11_COMPARISON_GREATER_EQUAL); dsEqual = ds(true, false, D3D11_COMPARISON_EQUAL); dsLess = ds(true, true, D3D11_COMPARISON_LESS_EQUAL);
    auto bs = [&](bool en, D3D11_BLEND s, D3D11_BLEND d, D3D11_BLEND sa, D3D11_BLEND da, u8 mask = 15) { D3D11_BLEND_DESC b = {}; auto& r = b.RenderTarget[0]; r.BlendEnable = en; r.SrcBlend = s; r.DestBlend = d; r.BlendOp = D3D11_BLEND_OP_ADD; r.SrcBlendAlpha = sa; r.DestBlendAlpha = da; r.BlendOpAlpha = D3D11_BLEND_OP_ADD; r.RenderTargetWriteMask = mask; ComPtr<ID3D11BlendState> o; HR(dev->CreateBlendState(&b, &o)); return o; };
    bsOff = bs(false, D3D11_BLEND_ONE, D3D11_BLEND_ZERO, D3D11_BLEND_ONE, D3D11_BLEND_ZERO);
    bsAlpha = bs(true, D3D11_BLEND_SRC_ALPHA, D3D11_BLEND_INV_SRC_ALPHA, D3D11_BLEND_ZERO, D3D11_BLEND_INV_SRC_ALPHA);
    bsPremul = bs(true, D3D11_BLEND_ONE, D3D11_BLEND_INV_SRC_ALPHA, D3D11_BLEND_ZERO, D3D11_BLEND_INV_SRC_ALPHA);
    bsAdd = bs(true, D3D11_BLEND_ONE, D3D11_BLEND_ONE, D3D11_BLEND_ZERO, D3D11_BLEND_ONE);
    bsMul = bs(true, D3D11_BLEND_DEST_COLOR, D3D11_BLEND_ZERO, D3D11_BLEND_ZERO, D3D11_BLEND_ONE, 7);
    { // 데칼: GB0 은 알파 혼합, GB2 의 거칠기(R)만 혼합
        D3D11_BLEND_DESC b = {}; b.IndependentBlendEnable = TRUE;
        for (int i = 0; i < 2; i++) { auto& r = b.RenderTarget[i]; r.BlendEnable = TRUE; r.SrcBlend = D3D11_BLEND_SRC_ALPHA; r.DestBlend = D3D11_BLEND_INV_SRC_ALPHA; r.BlendOp = D3D11_BLEND_OP_ADD; r.SrcBlendAlpha = D3D11_BLEND_ZERO; r.DestBlendAlpha = D3D11_BLEND_ONE; r.BlendOpAlpha = D3D11_BLEND_OP_ADD; r.RenderTargetWriteMask = i == 0 ? 7 : 1; }
        HR(dev->CreateBlendState(&b, &bsDecal));
    }
}

static int fmtBlock(DXGI_FORMAT f, int& bpp) { // 반환: 블록 크기(1 또는 4), bpp: 블록/픽셀 바이트
    switch (f) {
    case DXGI_FORMAT_BC7_UNORM: case DXGI_FORMAT_BC7_UNORM_SRGB: case DXGI_FORMAT_BC5_UNORM: case DXGI_FORMAT_BC3_UNORM: bpp = 16; return 4;
    case DXGI_FORMAT_BC1_UNORM: case DXGI_FORMAT_BC1_UNORM_SRGB: case DXGI_FORMAT_BC4_UNORM: bpp = 8; return 4;
    default: bpp = 4; return 1;
    }
}
Tex Gfx::tex2D(int w, int h, DXGI_FORMAT f, u32 fl, int mips, int arr, const D3D11_SUBRESOURCE_DATA* init) {
    Tex t; t.w = w; t.h = h; t.d = arr; t.fmt = f; if (mips == 0) { mips = 1; int m = std::max(w, h); while (m > 1) { m >>= 1; mips++; } } t.mips = mips;
    D3D11_TEXTURE2D_DESC d = {}; d.Width = w; d.Height = h; d.MipLevels = mips; d.ArraySize = arr; d.Format = f; d.SampleDesc.Count = 1; d.Usage = (init && !(fl & (TF_RTV | TF_UAV | TF_DSV))) ? D3D11_USAGE_IMMUTABLE : D3D11_USAGE_DEFAULT;
    if (fl & TF_SRV) d.BindFlags |= D3D11_BIND_SHADER_RESOURCE; if (fl & TF_RTV) d.BindFlags |= D3D11_BIND_RENDER_TARGET; if (fl & TF_DSV) d.BindFlags |= D3D11_BIND_DEPTH_STENCIL; if (fl & TF_UAV) d.BindFlags |= D3D11_BIND_UNORDERED_ACCESS;
    if (fl & TF_CUBE) d.MiscFlags |= D3D11_RESOURCE_MISC_TEXTURECUBE; if ((fl & TF_SRV) && (fl & TF_RTV) && mips > 1) d.MiscFlags |= D3D11_RESOURCE_MISC_GENERATE_MIPS;
    DXGI_FORMAT vf = f, df = f;
    if (fl & TF_DSV) { if (f == DXGI_FORMAT_D32_FLOAT) { d.Format = DXGI_FORMAT_R32_TYPELESS; vf = DXGI_FORMAT_R32_FLOAT; } if (f == DXGI_FORMAT_D16_UNORM) { d.Format = DXGI_FORMAT_R16_TYPELESS; vf = DXGI_FORMAT_R16_UNORM; } }
    ComPtr<ID3D11Texture2D> r; HR(dev->CreateTexture2D(&d, init, &r)); t.res = r;
    if (fl & TF_SRV) {
        D3D11_SHADER_RESOURCE_VIEW_DESC s = {}; s.Format = vf;
        if (fl & TF_CUBE) { s.ViewDimension = D3D11_SRV_DIMENSION_TEXTURECUBE; s.TextureCube.MipLevels = mips; }
        else if (arr > 1) { s.ViewDimension = D3D11_SRV_DIMENSION_TEXTURE2DARRAY; s.Texture2DArray.MipLevels = mips; s.Texture2DArray.ArraySize = arr; }
        else { s.ViewDimension = D3D11_SRV_DIMENSION_TEXTURE2D; s.Texture2D.MipLevels = mips; }
        HR(dev->CreateShaderResourceView(r.Get(), &s, &t.srv));
        if (fl & TF_MIPSRV) for (int m = 0; m < mips; m++) { auto q = s; if (fl & TF_CUBE) { q.TextureCube.MostDetailedMip = m; q.TextureCube.MipLevels = 1; } else if (arr > 1) { q.Texture2DArray.MostDetailedMip = m; q.Texture2DArray.MipLevels = 1; } else { q.Texture2D.MostDetailedMip = m; q.Texture2D.MipLevels = 1; } ComPtr<ID3D11ShaderResourceView> v; HR(dev->CreateShaderResourceView(r.Get(), &q, &v)); t.mipSrv.push_back(v); }
    }
    if (fl & TF_RTV) for (int m = 0; m < mips; m++) for (int a = 0; a < arr; a++) { D3D11_RENDER_TARGET_VIEW_DESC v = {}; v.Format = vf; if (arr > 1) { v.ViewDimension = D3D11_RTV_DIMENSION_TEXTURE2DARRAY; v.Texture2DArray.MipSlice = m; v.Texture2DArray.FirstArraySlice = a; v.Texture2DArray.ArraySize = 1; } else { v.ViewDimension = D3D11_RTV_DIMENSION_TEXTURE2D; v.Texture2D.MipSlice = m; } ComPtr<ID3D11RenderTargetView> o; HR(dev->CreateRenderTargetView(r.Get(), &v, &o)); t.rtv.push_back(o); }
    if (fl & TF_DSV) { for (int a = 0; a < arr; a++) { D3D11_DEPTH_STENCIL_VIEW_DESC v = {}; v.Format = df; if (arr > 1) { v.ViewDimension = D3D11_DSV_DIMENSION_TEXTURE2DARRAY; v.Texture2DArray.FirstArraySlice = a; v.Texture2DArray.ArraySize = 1; } else v.ViewDimension = D3D11_DSV_DIMENSION_TEXTURE2D; ComPtr<ID3D11DepthStencilView> o; HR(dev->CreateDepthStencilView(r.Get(), &v, &o)); t.dsv.push_back(o); if (a == 0) { v.Flags = D3D11_DSV_READ_ONLY_DEPTH; HR(dev->CreateDepthStencilView(r.Get(), &v, &t.dsvRO)); } } }
    if (fl & TF_UAV) for (int m = 0; m < mips; m++) { D3D11_UNORDERED_ACCESS_VIEW_DESC v = {}; v.Format = vf; if (arr > 1) { v.ViewDimension = D3D11_UAV_DIMENSION_TEXTURE2DARRAY; v.Texture2DArray.MipSlice = m; v.Texture2DArray.ArraySize = arr; } else { v.ViewDimension = D3D11_UAV_DIMENSION_TEXTURE2D; v.Texture2D.MipSlice = m; } ComPtr<ID3D11UnorderedAccessView> o; HR(dev->CreateUnorderedAccessView(r.Get(), &v, &o)); t.uav.push_back(o); }
    return t;
}
Tex Gfx::tex3D(int w, int h, int dd, DXGI_FORMAT f, u32 fl, int mips) {
    Tex t; t.w = w; t.h = h; t.d = dd; t.fmt = f; t.mips = mips; D3D11_TEXTURE3D_DESC d = {}; d.Width = w; d.Height = h; d.Depth = dd; d.MipLevels = mips; d.Format = f; d.Usage = D3D11_USAGE_DEFAULT; d.BindFlags = D3D11_BIND_SHADER_RESOURCE | ((fl & TF_UAV) ? D3D11_BIND_UNORDERED_ACCESS : 0); if (mips > 1) { d.BindFlags |= D3D11_BIND_RENDER_TARGET; d.MiscFlags = D3D11_RESOURCE_MISC_GENERATE_MIPS; }
    ComPtr<ID3D11Texture3D> r; HR(dev->CreateTexture3D(&d, nullptr, &r)); t.res = r; HR(dev->CreateShaderResourceView(r.Get(), nullptr, &t.srv)); if (fl & TF_UAV) { ComPtr<ID3D11UnorderedAccessView> o; HR(dev->CreateUnorderedAccessView(r.Get(), nullptr, &o)); t.uav.push_back(o); } return t;
}
Buf Gfx::cbuffer(u32 size) { Buf b; b.size = (size + 15) & ~15u; D3D11_BUFFER_DESC d = { b.size, D3D11_USAGE_DYNAMIC, D3D11_BIND_CONSTANT_BUFFER, D3D11_CPU_ACCESS_WRITE, 0, 0 }; HR(dev->CreateBuffer(&d, nullptr, &b.b)); return b; }
Buf Gfx::vbuffer(const void* data, u32 size, bool dyn) { Buf b; b.size = size; if (!size) return b; D3D11_BUFFER_DESC d = { size, dyn ? D3D11_USAGE_DYNAMIC : D3D11_USAGE_IMMUTABLE, D3D11_BIND_VERTEX_BUFFER, dyn ? (UINT)D3D11_CPU_ACCESS_WRITE : 0u, 0, 0 }; D3D11_SUBRESOURCE_DATA s = { data, 0, 0 }; HR(dev->CreateBuffer(&d, data ? &s : nullptr, &b.b)); return b; }
Buf Gfx::ibuffer(const void* data, u32 size) { Buf b; b.size = size; if (!size) return b; D3D11_BUFFER_DESC d = { size, D3D11_USAGE_IMMUTABLE, D3D11_BIND_INDEX_BUFFER, 0, 0, 0 }; D3D11_SUBRESOURCE_DATA s = { data, 0, 0 }; HR(dev->CreateBuffer(&d, &s, &b.b)); return b; }
Buf Gfx::structured(u32 stride, u32 count, const void* data, bool dyn, bool uav) {
    Buf b; b.stride = stride; b.size = stride * count; D3D11_BUFFER_DESC d = { b.size, dyn ? D3D11_USAGE_DYNAMIC : D3D11_USAGE_DEFAULT, D3D11_BIND_SHADER_RESOURCE | (uav ? (UINT)D3D11_BIND_UNORDERED_ACCESS : 0u), dyn ? (UINT)D3D11_CPU_ACCESS_WRITE : 0u, D3D11_RESOURCE_MISC_BUFFER_STRUCTURED, stride };
    D3D11_SUBRESOURCE_DATA s = { data, 0, 0 }; HR(dev->CreateBuffer(&d, data ? &s : nullptr, &b.b)); HR(dev->CreateShaderResourceView(b.b.Get(), nullptr, &b.srv)); if (uav) HR(dev->CreateUnorderedAccessView(b.b.Get(), nullptr, &b.uav)); return b;
}
void Gfx::upload(Buf& b, const void* data, u32 size) { if (!size) return; D3D11_MAPPED_SUBRESOURCE m; HR(ctx->Map(b.b.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &m)); memcpy(m.pData, data, std::min(size, b.size)); ctx->Unmap(b.b.Get(), 0); }

// --- 셰이더 ---------------------------------------------------------------------
static std::string g_shSrcCacheDir; static std::mutex g_shMx; static std::unordered_map<std::string, std::string> g_srcMemo; static std::unordered_map<std::string, ComPtr<ID3DBlob>> g_blobMemo;
static std::string loadShaderSrc(const std::string& f) {
    { std::lock_guard<std::mutex> l(g_shMx); auto it = g_srcMemo.find(f); if (it != g_srcMemo.end()) return it->second; }
    std::vector<u8> d; if (!readFile(rootDir() + L"shaders\\" + widen(f), d)) fatal("셰이더 파일이 없습니다: %s", f.c_str());
    std::string s(d.begin(), d.end()); std::lock_guard<std::mutex> l(g_shMx); g_srcMemo[f] = s; return s;
}
static void gather(const std::string& f, std::set<std::string>& seen, std::string& all) {
    if (!seen.insert(f).second) return; std::string s = loadShaderSrc(f); all += s; size_t p = 0;
    while ((p = s.find("#include \"", p)) != std::string::npos) { p += 10; size_t e = s.find('"', p); gather(s.substr(p, e - p), seen, all); }
}
static u64 fnv(const std::string& s) { u64 h = 1469598103934665603ull; for (unsigned char c : s) { h ^= c; h *= 1099511628211ull; } return h; }
struct Inc : ID3DInclude {
    HRESULT __stdcall Open(D3D_INCLUDE_TYPE, LPCSTR n, LPCVOID, LPCVOID* d, UINT* b) override { std::string s = loadShaderSrc(n); char* p = new char[s.size()]; memcpy(p, s.data(), s.size()); *d = p; *b = (UINT)s.size(); return S_OK; }
    HRESULT __stdcall Close(LPCVOID d) override { delete[](const char*)d; return S_OK; }
};
static std::mutex g_usedM; static std::set<std::wstring> g_used;
void Gfx::listCache() { std::string o; for (auto& w : g_used) { for (wchar_t c : w) o += (char)c; o += "\n"; } writeFile(rootDir() + L"cache\\used.txt", o.data(), o.size()); }
ComPtr<ID3DBlob> Gfx::compile(const char* file, const char* entry, const char* target, const char* defs) {
    std::string key = std::string(file) + "|" + entry + "|" + target + "|" + defs;
    { std::lock_guard<std::mutex> l(g_shMx); auto it = g_blobMemo.find(key); if (it != g_blobMemo.end()) return it->second; }
    std::set<std::string> seen; std::string all; gather(file, seen, all);
    char hx[32]; sprintf_s(hx, "%016llx", fnv(all + key + "v1")); { std::lock_guard<std::mutex> l(g_usedM); g_used.insert(widen(hx) + L".cso"); } std::wstring cp = rootDir() + L"cache\\" + widen(hx) + L".cso"; std::vector<u8> d; ComPtr<ID3DBlob> blob;
    if (readFile(cp, d) && d.size() > 32) { D3DCreateBlob(d.size(), &blob); memcpy(blob->GetBufferPointer(), d.data(), d.size()); }
    else {
        std::vector<std::string> st; std::vector<D3D_SHADER_MACRO> mac; std::string ds = defs; size_t p = 0; // "A=1;B;C=2"
        while (p < ds.size()) { size_t e = ds.find(';', p); if (e == std::string::npos) e = ds.size(); st.push_back(ds.substr(p, e - p)); p = e + 1; }
        for (auto& s : st) { size_t q = s.find('='); if (q != std::string::npos) s[q] = 0; mac.push_back({ s.c_str(), q == std::string::npos ? "1" : s.c_str() + q + 1 }); } mac.push_back({ nullptr,nullptr });
        std::string src = loadShaderSrc(file); ComPtr<ID3DBlob> err; Inc inc; double t0 = nowSec();
        HRESULT hr = D3DCompile(src.data(), src.size(), file, mac.data(), &inc, entry, target, D3DCOMPILE_OPTIMIZATION_LEVEL3 | D3DCOMPILE_PACK_MATRIX_ROW_MAJOR | D3DCOMPILE_ALL_RESOURCES_BOUND, 0, &blob, &err);
        if (FAILED(hr)) fatal("셰이더 컴파일 실패: %s %s\n%s", file, entry, err ? (const char*)err->GetBufferPointer() : "?");
        double dt = nowSec() - t0; if (dt > 2) logf("[셰이더] %s:%s %.1f초", file, entry, dt);
        writeFile(cp, blob->GetBufferPointer(), blob->GetBufferSize());
    }
    std::lock_guard<std::mutex> l(g_shMx); g_blobMemo[key] = blob; return blob;
}
void Gfx::precompile(const std::vector<Pre>& list, const std::function<void(int, int)>& progress) {
    std::atomic<int> done{ 0 }; std::atomic<int> nx{ 0 }; int n = (int)list.size(); std::vector<std::thread> th;
    for (int k = 0; k < 10; k++) th.emplace_back([&] { for (;;) { int i = nx++; if (i >= n) break; compile(list[i].file.c_str(), list[i].entry.c_str(), list[i].target.c_str(), list[i].defs.c_str()); done++; } });
    while (done < n) { if (progress) progress(done, n); else Sleep(5); } for (auto& t : th) t.join();
}
VS Gfx::vs(const char* f, const char* e, Layout l, const char* defs) {
    auto b = compile(f, e, "vs_5_0", defs); VS v; HR(dev->CreateVertexShader(b->GetBufferPointer(), b->GetBufferSize(), nullptr, &v.s));
    std::vector<D3D11_INPUT_ELEMENT_DESC> d;
    auto I = D3D11_INPUT_PER_INSTANCE_DATA; auto V = D3D11_INPUT_PER_VERTEX_DATA;
    if (l == Layout::Mesh || l == Layout::MeshInst) d = { {"POSITION",0,DXGI_FORMAT_R32G32B32_FLOAT,0,0,V,0},{"NORMAL",0,DXGI_FORMAT_R16G16B16A16_SNORM,0,12,V,0},{"TANGENT",0,DXGI_FORMAT_R16G16B16A16_SNORM,0,20,V,0},{"TEXCOORD",0,DXGI_FORMAT_R32G32_FLOAT,0,28,V,0},{"COLOR",0,DXGI_FORMAT_R8G8B8A8_UNORM,0,36,V,0} };
    if (l == Layout::MeshInst) for (UINT i = 0; i < 8; i++) d.push_back({ "INST", i, DXGI_FORMAT_R32G32B32A32_FLOAT, 1, i * 16, I, 1 });
    if (l == Layout::Particle) for (UINT i = 0; i < 4; i++) d.push_back({ "INST", i, DXGI_FORMAT_R32G32B32A32_FLOAT, 0, i * 16, I, 1 });
    if (!d.empty()) HR(dev->CreateInputLayout(d.data(), (UINT)d.size(), b->GetBufferPointer(), b->GetBufferSize(), &v.il));
    return v;
}
PS Gfx::ps(const char* f, const char* e, const char* defs) { auto b = compile(f, e, "ps_5_0", defs); PS p; HR(dev->CreatePixelShader(b->GetBufferPointer(), b->GetBufferSize(), nullptr, &p)); return p; }
CS Gfx::cs(const char* f, const char* e, const char* defs) { auto b = compile(f, e, "cs_5_0", defs); CS p; HR(dev->CreateComputeShader(b->GetBufferPointer(), b->GetBufferSize(), nullptr, &p)); return p; }

void Gfx::fullscreen(const PS& p) { ctx->IASetInputLayout(nullptr); ctx->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST); ctx->VSSetShader(m_fsVS.s.Get(), nullptr, 0); ctx->PSSetShader(p.Get(), nullptr, 0); ctx->RSSetState(rsNone.Get()); ctx->Draw(3, 0); }
void Gfx::dispatch(const CS& c, int x, int y, int z) { ctx->CSSetShader(c.Get(), nullptr, 0); ctx->Dispatch(x, y, z); }
void Gfx::unbind() {
    static ID3D11ShaderResourceView* n[32] = {}; static ID3D11UnorderedAccessView* u[8] = {}; ctx->PSSetShaderResources(0, 32, n); ctx->VSSetShaderResources(0, 16, n); ctx->CSSetShaderResources(0, 32, n); ctx->CSSetUnorderedAccessViews(0, 8, u, nullptr); ctx->OMSetRenderTargets(0, nullptr, nullptr);
}
void Gfx::viewport(int w, int h, int x, int y) { D3D11_VIEWPORT v = { (float)x,(float)y,(float)w,(float)h,0,1 }; ctx->RSSetViewports(1, &v); }

bool Gfx::saveTex(ID3D11Texture2D* src, const std::wstring& path) {
    D3D11_TEXTURE2D_DESC d; src->GetDesc(&d); auto sd = d; sd.MipLevels = 1; sd.ArraySize = 1; sd.BindFlags = 0; sd.MiscFlags = 0; sd.Usage = D3D11_USAGE_STAGING; sd.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    ComPtr<ID3D11Texture2D> st; if (FAILED(dev->CreateTexture2D(&sd, nullptr, &st))) return false; ctx->CopySubresourceRegion(st.Get(), 0, 0, 0, 0, src, 0, nullptr);
    D3D11_MAPPED_SUBRESOURCE m; if (FAILED(ctx->Map(st.Get(), 0, D3D11_MAP_READ, 0, &m))) return false;
    std::vector<u8> px(d.Width * d.Height * 3); bool bgra = d.Format == DXGI_FORMAT_B8G8R8A8_UNORM || d.Format == DXGI_FORMAT_B8G8R8A8_UNORM_SRGB;
    for (UINT y = 0; y < d.Height; y++) { const u8* s = (const u8*)m.pData + y * m.RowPitch; u8* o = &px[y * d.Width * 3]; for (UINT x = 0; x < d.Width; x++) { o[x*3] = s[x*4 + (bgra ? 0 : 2)]; o[x*3+1] = s[x*4+1]; o[x*3+2] = s[x*4 + (bgra ? 2 : 0)]; } }
    ctx->Unmap(st.Get(), 0); CoInitializeEx(nullptr, COINIT_MULTITHREADED);
    ComPtr<IWICImagingFactory> f; if (FAILED(CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f)))) return false;
    ComPtr<IWICStream> s; f->CreateStream(&s); if (FAILED(s->InitializeFromFilename(path.c_str(), GENERIC_WRITE))) return false;
    bool jpg = path.size() > 4 && path.substr(path.size() - 4) == L".jpg"; ComPtr<IWICBitmapEncoder> e; f->CreateEncoder(jpg ? GUID_ContainerFormatJpeg : GUID_ContainerFormatPng, nullptr, &e); e->Initialize(s.Get(), WICBitmapEncoderNoCache);
    ComPtr<IWICBitmapFrameEncode> fr; ComPtr<IPropertyBag2> pb; e->CreateNewFrame(&fr, &pb);
    if (jpg) { PROPBAG2 o = {}; o.pstrName = (LPOLESTR)L"ImageQuality"; VARIANT v; VariantInit(&v); v.vt = VT_R4; v.fltVal = 0.92f; pb->Write(1, &o, &v); }
    fr->Initialize(pb.Get()); fr->SetSize(d.Width, d.Height); WICPixelFormatGUID g = GUID_WICPixelFormat24bppBGR; fr->SetPixelFormat(&g); fr->WritePixels(d.Height, d.Width * 3, (UINT)px.size(), px.data()); fr->Commit(); return SUCCEEDED(e->Commit());
}
bool Gfx::saveScreenshot(const std::wstring& path) { return saveTex(back.Get(), path); }

void GpuTimer::begin() {
    if (!enabled) return; cur = (cur + 1) % 5; auto& f = fr[cur];
    if (f.used) { // 가장 오래된 프레임을 읽는다
        D3D11_QUERY_DATA_TIMESTAMP_DISJOINT dj; if (G.ctx->GetData(f.disjoint.Get(), &dj, sizeof dj, 0) == S_OK && !dj.Disjoint) {
            std::vector<std::pair<std::string, float>> r; u64 prev = 0, first = 0; bool ok = true;
            for (int i = 0; i < f.n; i++) { u64 t; if (G.ctx->GetData(f.q[i].Get(), &t, 8, 0) != S_OK) { ok = false; break; } if (i) r.push_back({ f.names[i], (float)((t - prev) * 1000.0 / dj.Frequency) }); else first = t; prev = t; }
            if (ok) { float tt = (float)((prev - first) * 1000.0 / dj.Frequency); total = total * 0.9f + tt * 0.1f; if (result.size() != r.size()) result = r; else for (size_t i = 0; i < r.size(); i++) { result[i].first = r[i].first; result[i].second = result[i].second * 0.9f + r[i].second * 0.1f; } }
        }
    }
    if (!f.disjoint) { D3D11_QUERY_DESC d = { D3D11_QUERY_TIMESTAMP_DISJOINT,0 }; G.dev->CreateQuery(&d, &f.disjoint); }
    f.n = 0; f.used = true; G.ctx->Begin(f.disjoint.Get()); mark("begin");
}
void GpuTimer::mark(const char* name) { if (!enabled) return; auto& f = fr[cur]; if (f.n >= (int)f.q.size()) { D3D11_QUERY_DESC d = { D3D11_QUERY_TIMESTAMP,0 }; ComPtr<ID3D11Query> q; G.dev->CreateQuery(&d, &q); f.q.push_back(q); f.names.push_back(""); } f.names[f.n] = name; G.ctx->End(f.q[f.n++].Get()); }
void GpuTimer::end() { if (!enabled) return; G.ctx->End(fr[cur].disjoint.Get()); }
