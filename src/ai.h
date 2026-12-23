// AI 운전자: 레이싱 라인 추종 + 제동점 예측 + 추월/회피
#pragma once
#include "vehicle.h"
struct AIDriver {
    float skill = 0.95f, aggression = 0.5f; float offset = 0, offTarget = 0; float stuck = 0, noiseT = 0; u32 seed = 1; float mistake = 0, rubber = 1; float lost = 0, reverseT = 0; float launchDelay = 0;
    CarInput drive(const Car& c, const Track& t, const std::vector<Car>& all, int self, float dt, bool reverseDir = false);
};
