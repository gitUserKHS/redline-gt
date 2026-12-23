// 트랙 데이터로 월드 메시(도로, 연석, 방호벽, 시설물, 관중)를 만든다
#pragma once
#include "render.h"
void buildScene(Renderer& r, const Track& t, const std::function<void(float, const char*)>& progress);
void collectLights(const Track& t, Vec3 cam, std::vector<LightS>& out, bool night, int startLights);
