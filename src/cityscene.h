#pragma once
#include "render.h"
#include "city.h"
void buildCityScene(Renderer& r, City& c, const std::function<void(float, const char*)>& pr);
int citySignal(int node, int axis, double t);                   // 0 빨강 1 노랑 2 초록
void updateCitySignals(Renderer& r, double t, Vec3 cam);
void hideCityInst(Renderer& r, int grp, int idx);               // 부서진 시설물/옮겨진 주차 차량을 장면에서 뺀다
int cityInst(Renderer& r, int grp, const Mat4& w, Vec4 tint);
