// 소리: 모든 소리를 실시간으로 합성하는 믹서 (엔진, 타이어, 바람, 충돌, 비, 음악)
#pragma once
#include "core.h"
struct EngVoice { int id = 0, type = 0; float rpm = 900, redline = 8000, thr = 0, load = 0, boost = 0; bool cut = false, shift = false; Vec3 pos, vel; bool player = false; float vol = 1; };
struct AudioScene {
    Vec3 pos, fwd{ 0,0,1 }, right{ 1,0,0 }, vel; bool interior = false; std::vector<EngVoice> cars; float speed = 0, skid = 0, skidWet = 0, kerb = 0, gravel = 0, grass = 0, scrape = 0, rain = 0, crowd = 0, wet = 0; float duck = 1; bool paused = false;
};
enum Sfx { SX_MOVE, SX_OK, SX_BACK, SX_BEEP, SX_GO, SX_HIT, SX_HITHARD, SX_SHIFT, SX_POP, SX_LAP, SX_BEST, SX_WIN, SX_REWIND, SX_SHUTTER, SX_HORN, SX_COUNT };
struct Audio {
    float master = .9f, eng = .9f, fx = .9f, mus = .55f; bool ok = false;
    bool init(); void shutdown(); void set(const AudioScene& s); void sfx(int id, float vol = 1, float pitch = 1, float pan = 0); void music(int track); // 0 없음, 1 메뉴, 2 레이스, 3 결과
    void renderWav(const std::wstring& path, float sec, const std::function<void(float, AudioScene&)>& f); // 검증용
};
extern Audio Snd;
