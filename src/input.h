// 입력: Xbox 패드(XInput + 트리거 진동), 키보드, 마우스(메뉴)
#pragma once
#include "core.h"
enum Btn { B_A, B_B, B_X, B_Y, B_LB, B_RB, B_VIEW, B_MENU, B_LS, B_RS, B_UP, B_DOWN, B_LEFT, B_RIGHT, B_COUNT };
struct Input {
    // 패드 원본
    bool padOn = false; float lx = 0, ly = 0, rx = 0, ry = 0, lt = 0, rt = 0; bool down[B_COUNT] = {}, hit[B_COUNT] = {}; float held[B_COUNT] = {};
    // 키보드/마우스
    bool key[256] = {}, keyHit[256] = {}; float mx = 0, my = 0; bool mouseHit = false, mouseMoved = false, mouseDown = false; int wheel = 0;
    bool sim = false, simB[B_COUNT] = {}; float simX = 0, simY = 0, simRT = 0, simLT = 0; // 검증용: 실제 패드 대신 넣는 신호 (이후 처리는 실제와 같은 길을 지난다)
    bool usePad = false;             // 마지막으로 쓴 장치 (버튼 그림 전환용)
    // 통합 메뉴 동작
    bool up = false, dn = false, left = false, right = false, ok = false, back = false;
    // 진동 0..1
    float rumL = 0, rumR = 0, rumLT = 0, rumRT = 0, rumbleScale = 1;
    void holdMenu() { bool* o[4] = { &up, &dn, &left, &right }; for (int i = 0; i < 4; i++) if (rep[i] >= 0 && rep[i] != .38f) { rep[i] = 1e9f; *o[i] = false; } } // 화면이 바뀔 때: 누르고 있던 방향은 한 번 떼야 다시 먹는다
    void init(void* hwnd); void poll(float dt); void applyRumble(float dt); void stopRumble(); void focusLost(); bool onMsg(unsigned m, unsigned long long w, long long l);
    bool any() const { for (bool b : hit) if (b) return true; return keyHit[13] || keyHit[32] || mouseHit; }
    void pulse(float l, float r, float t) { pL = std::max(pL, l); pR = std::max(pR, r); pT = std::max(pT, t); } // 짧은 충격 진동
private:
    float rep[4] = {}; float scanT = 0; int slot = -1; float pL = 0, pR = 0, pT = 0; float sent[4] = {}; bool keyNew[256] = {}; int stickDir = -1, axis = 0; bool mLive = false, mInit = false; float mAcc = 0; bool mHit = false, mMove = false; int wh = 0; bool dPrev[B_COUNT] = {};
};
extern Input In;
