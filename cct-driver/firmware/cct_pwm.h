#pragma once

#include <cmath>
#include <cstdint>

namespace cct {
// ESP32 APB 80 MHz / 4096. ESPHome 2026.7.4 truncates angle * 4095 / 360.
constexpr int period = 4096;
constexpr int full_scale = period - 1;
constexpr int gap = 16;  // 200 ns nominal spacing between warm off and cold on

// A fixed end point for WW means a duty unchanged by quantization also leaves
// the phase unchanged. This matters because LEDCOutput skips same-duty writes.
inline float warm_angle(int cold_start, float level) {
  const int duty = static_cast<int>(std::round(level * full_scale));
  const int start = (cold_start - gap - duty + 2 * period) % period;
  return start == full_scale ? 360.0f : (start + 0.5f) * (360.0f / full_scale);
}

template<class Output>
void write_warm(Output *out, int cold_start, float state) {
  out->set_phase_angle(warm_angle(cold_start, state * out->get_max_power()));
  out->set_level(state);
}
}  // namespace cct
