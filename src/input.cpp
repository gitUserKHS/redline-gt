#include "input.h"
#include <Xinput.h>
#include <imm.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.Foundation.Collections.h>
#include <winrt/Windows.Gaming.Input.h>
#include <atomic>
#include <thread>
#include <mutex>
#pragma comment(lib, "imm32.lib")
#pragma comment(lib, "windowsapp.lib")
namespace wgi = winrt::Windows::Gaming::Input;
Input In;
typedef DWORD(WINAPI* GetStateFn)(DWORD, XINPUT_STATE*); typedef DWORD(WINAPI* SetStateFn)(DWORD, XINPUT_VIBRATION*);
static GetStateFn pGet = nullptr; static SetStateFn pSet = nullptr;
// 트리거 진동은 Windows.Gaming.Input 으로만 가능하다. 장치 검색이 느릴 수 있어 별도 스레드에서 한다.
static std::mutex gm; static wgi::Gamepad gpad{ nullptr }; static std::atomic<bool> gHave{ false };
static void wgiThread() { try { winrt::init_apartment(); for (;;) { try { auto v = wgi::Gamepad::Gamepads(); std::lock_guard<std::mutex> l(gm); if (v.Size() > 0) { gpad = v.GetAt(0); gHave = true; } else { gpad = nullptr; gHave = false; } } catch (...) {} Sleep(1000); } } catch (...) {} }

void Input::init(void* hwnd) {
    HMODULE m = LoadLibraryW(L"xinput1_4.dll"); if (!m) m = LoadLibraryW(L"xinput9_1_0.dll"); if (m) { pGet = (GetStateFn)GetProcAddress(m, "XInputGetState"); pSet = (SetStateFn)GetProcAddress(m, "XInputSetState"); }
    ImmAssociateContext((HWND)hwnd, nullptr); // 한글 입력기가 WASD 를 가로채지 않도록
    std::thread(wgiThread).detach();
}
bool Input::onMsg(unsigned m, unsigned long long w, long long l) {
    switch (m) {
    case WM_KEYDOWN: case WM_SYSKEYDOWN: if (w < 256) { if (!(l & (1ll << 30))) keyNew[w] = true; key[w] = true; } return true;
    case WM_KEYUP: case WM_SYSKEYUP: if (w < 256) key[w] = false; return true;
    case WM_MOUSEMOVE: { float x = (float)(short)LOWORD(l), y = (float)(short)HIWORD(l); float d = std::fabs(x - mx) + std::fabs(y - my); if (mInit) mAcc += d; mInit = true; if (mAcc > 14) mLive = true; if (d > 0) mMove = true; mx = x; my = y; return true; }
    case WM_LBUTTONDOWN: mHit = mouseDown = true; return true; case WM_LBUTTONUP: mouseDown = false; return true; case WM_MOUSEWHEEL: wh += GET_WHEEL_DELTA_WPARAM(w) / 120; return true; } return false;
}
void Input::focusLost() { memset(key, 0, sizeof key); mouseDown = false; stopRumble(); }
static float dz(float v, float d) { float a = std::fabs(v); return a < d ? 0 : signf(v) * std::min(1.f, (a - d) / (.98f - d)); }
void Input::poll(float dt) {
    memcpy(keyHit, keyNew, sizeof key); memset(keyNew, 0, sizeof keyNew); mouseHit = mHit; mouseMoved = mMove; wheel = wh; mHit = mMove = false; wh = 0; bool raw[B_COUNT] = {}; XINPUT_STATE st = {}; bool ok1 = false;
    if (pGet) { if (slot >= 0) { ok1 = pGet(slot, &st) == ERROR_SUCCESS; if (!ok1) { slot = -1; scanT = 0; } } if (slot < 0) { scanT -= dt; if (scanT <= 0) { scanT = 1.0f; for (int i = 0; i < 4; i++) if (pGet(i, &st) == ERROR_SUCCESS) { slot = i; ok1 = true; logf("[입력] Xbox 패드 연결됨 (슬롯 %d)", i); break; } } } }
    padOn = ok1; if (ok1) { auto& g = st.Gamepad; lx = dz(g.sThumbLX / 32767.f, .08f); ly = dz(g.sThumbLY / 32767.f, .12f); rx = dz(g.sThumbRX / 32767.f, .14f); ry = dz(g.sThumbRY / 32767.f, .14f); lt = saturate((g.bLeftTrigger - 8) / 240.f); rt = saturate((g.bRightTrigger - 8) / 240.f);
        static const WORD M[B_COUNT] = { XINPUT_GAMEPAD_A, XINPUT_GAMEPAD_B, XINPUT_GAMEPAD_X, XINPUT_GAMEPAD_Y, XINPUT_GAMEPAD_LEFT_SHOULDER, XINPUT_GAMEPAD_RIGHT_SHOULDER, XINPUT_GAMEPAD_BACK, XINPUT_GAMEPAD_START, XINPUT_GAMEPAD_LEFT_THUMB, XINPUT_GAMEPAD_RIGHT_THUMB, XINPUT_GAMEPAD_DPAD_UP, XINPUT_GAMEPAD_DPAD_DOWN, XINPUT_GAMEPAD_DPAD_LEFT, XINPUT_GAMEPAD_DPAD_RIGHT }; for (int i = 0; i < B_COUNT; i++) raw[i] = (g.wButtons & M[i]) != 0; }
    else lx = ly = rx = ry = lt = rt = 0;
    if (sim) { padOn = true; memcpy(raw, simB, sizeof raw); lx = simX; ly = simY; rt = simRT; lt = simLT; }
    bool anyPad = std::fabs(lx) + std::fabs(ly) + lt + rt > .3f; for (int i = 0; i < B_COUNT; i++) { hit[i] = raw[i] && !dPrev[i]; down[i] = raw[i]; dPrev[i] = raw[i]; held[i] = raw[i] ? held[i] + dt : 0; if (hit[i]) anyPad = true; } bool anyKey = false; for (int i = 8; i < 256; i++) if (keyHit[i]) anyKey = true;
    // 패드나 키보드로 조작하는 동안에는 가만히 놓인(또는 책상 진동으로 흔들린) 마우스가 커서를 빼앗지 못한다. 확실히 움직이거나 클릭해야 마우스 차례다.
    if (anyPad) { usePad = true; mLive = false; mAcc = 0; } if (anyKey) { usePad = false; mLive = false; mAcc = 0; } if (mLive) usePad = false; else mouseMoved = false;
    if (mouseHit && !mLive) { if (usePad) mouseHit = mouseDown = false; usePad = false; mLive = true; } // 포인터가 숨어 있을 때의 첫 클릭은 포인터만 꺼낸다
    // 메뉴 이동: 누르고 있으면 반복
    // 스틱은 더 많이 기운 쪽 한 방향만 인정하고, 되돌릴 때까지 그 방향을 지킨다 (비스듬히 내리다 값이 바뀌지 않도록)
    { float v[4] = { ly, -ly, -lx, lx }; if (stickDir >= 0 && v[stickDir] < .40f) stickDir = -1; if (stickDir < 0) { int b = 0; for (int i = 1; i < 4; i++) if (v[i] > v[b]) b = i; if (v[b] > .60f) stickDir = b; } }
    bool d[4] = { down[B_UP] || stickDir == 0 || key[VK_UP] || key['W'], down[B_DOWN] || stickDir == 1 || key[VK_DOWN] || key['S'], down[B_LEFT] || stickDir == 2 || key[VK_LEFT] || key['A'], down[B_RIGHT] || stickDir == 3 || key[VK_RIGHT] || key['D'] };
    { bool V = d[0] || d[1], H = d[2] || d[3]; if (axis == 1 && !V) axis = 0; if (axis == 2 && !H) axis = 0; if (!axis) axis = V ? 1 : H ? 2 : 0; if (axis == 1) d[2] = d[3] = false; if (axis == 2) d[0] = d[1] = false; } /* 십자키도 먼저 누른 축만 */ bool* o[4] = { &up,&dn,&left,&right };
    for (int i = 0; i < 4; i++) { *o[i] = false; if (!d[i]) rep[i] = -1; else if (rep[i] < 0) { *o[i] = true; rep[i] = .38f; } else { rep[i] -= dt; if (rep[i] <= 0) { *o[i] = true; rep[i] = .095f; } } }
    if (wheel > 0) up = true; if (wheel < 0) dn = true; ok = hit[B_A] || keyHit[VK_RETURN] || keyHit[VK_SPACE]; back = hit[B_B] || keyHit[VK_ESCAPE] || keyHit[VK_BACK];
}
void Input::applyRumble(float dt) {
    float k = rumbleScale; float v[4] = { saturate(std::max(rumL, pL)) * k, saturate(std::max(rumR, pR)) * k, saturate(std::max(rumLT, pT)) * k, saturate(std::max(rumRT, pT)) * k }; pL = std::max(0.f, pL - dt * 3.2f); pR = std::max(0.f, pR - dt * 4.5f); pT = std::max(0.f, pT - dt * 5.f); rumL = rumR = rumLT = rumRT = 0; if (!padOn) return;
    bool ch = false; for (int i = 0; i < 4; i++) if (std::fabs(v[i] - sent[i]) > .012f || (v[i] == 0 && sent[i] != 0)) ch = true; if (!ch) return; memcpy(sent, v, sizeof v);
    if (gHave) { std::lock_guard<std::mutex> l(gm); if (gpad) { try { wgi::GamepadVibration q; q.LeftMotor = v[0]; q.RightMotor = v[1]; q.LeftTrigger = v[2]; q.RightTrigger = v[3]; gpad.Vibration(q); return; } catch (...) {} } }
    if (pSet && slot >= 0) { XINPUT_VIBRATION q = { (WORD)(v[0] * 65535), (WORD)(v[1] * 65535) }; pSet(slot, &q); }
}
void Input::stopRumble() { pL = pR = pT = 0; rumL = rumR = rumLT = rumRT = 0; sent[0] = 1; applyRumble(0); }
