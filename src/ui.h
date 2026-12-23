// 2D 화면 그리기: Direct2D/DirectWrite. 좌표계는 세로 1080 고정, 가로는 화면비에 따라 늘어난다.
#pragma once
#include "gfx.h"
#include <d2d1_1.h>
#include <dwrite.h>
struct Col { float r = 1, g = 1, b = 1, a = 1; Col() = default; constexpr Col(float R, float G, float B, float A = 1) : r(R), g(G), b(B), a(A) {} Col al(float k) const { return { r, g, b, a * k }; } };
inline constexpr Col RED(.93f, .13f, .14f), WHITE(1, 1, 1), DIM(.72f, .75f, .80f), DARK(.03f, .035f, .045f), GREEN(.25f, .88f, .42f), YELLOW(1, .80f, .16f), BLUE(.22f, .60f, 1), PURPLE(.74f, .36f, 1);
enum { F_BOLD = 1, F_ITALIC = 2, F_WIDE = 4, F_LIGHT = 8, F_BLACK = 16, F_SHADOW = 32 };
struct UI {
    float VW = 1920; const float VH = 1080; float sc = 1; float alpha = 1;
    void init(); void begin(); void end();
    void push(float x, float y, float s = 1, float ang = 0, float skew = 0); void pop(); // 원점 기준 변환 쌓기
    void rect(float x, float y, float w, float h, Col c); void rrect(float x, float y, float w, float h, float r, Col c); void frame(float x, float y, float w, float h, Col c, float t = 1.5f, float r = 0); void slant(float x, float y, float w, float h, float k, Col c); // 기울어진 판
    void grad(float x, float y, float w, float h, Col a, Col b, bool vert); void line(float x0, float y0, float x1, float y1, Col c, float t); void circle(float x, float y, float r, Col c); void ring(float x, float y, float r, Col c, float t); void arc(float x, float y, float r, float a0, float a1, Col c, float t, bool round = false); void poly(const Vec2* p, int n, Col c, bool fill, float t = 2, bool closed = true);
    float text(const std::string& s, float x, float y, float size, Col c, int align = -1, int flags = 0); float textW(const std::string& s, float size, int flags = 0); void para(const std::string& s, float x, float y, float w, float size, Col c, int flags = 0);
    void clipCircle(float x, float y, float r); void unclip();
    float glyph(int btn, float x, float y, float r); // 패드 버튼 그림. 폭을 돌려준다
    ComPtr<ID2D1PathGeometry> path(const std::vector<Vec2>& p, bool closed); void drawPath(ID2D1Geometry* g, Col c, float t);
    ID2D1DeviceContext* dc() { return m_dc.Get(); }
private:
    ComPtr<ID2D1Factory1> fac; ComPtr<ID2D1Device> dev; ComPtr<ID2D1DeviceContext> m_dc; ComPtr<IDWriteFactory> dw; ComPtr<ID2D1SolidColorBrush> br; ComPtr<ID2D1StrokeStyle> round_; ComPtr<ID2D1Bitmap1> target; ID3D11Texture2D* tgtOf = nullptr;
    std::vector<std::pair<u32, ComPtr<IDWriteTextFormat>>> fmts; std::vector<D2D1_MATRIX_3X2_F> st; IDWriteTextFormat* fmt(float size, int flags); void setc(Col c);
};
extern UI U;
