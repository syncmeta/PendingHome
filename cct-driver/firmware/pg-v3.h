#pragma once
#include <cstdint>

namespace cct3 {
// U26 reports voltage good, not a latched fault. Only evaluate commanded channels.
// Caller must inhibit all PWM and drop ARM on trip, including any bus failure.
struct Verdict {
  uint8_t allow_pwm;
  uint8_t missing_pg;
  bool trip;
};
inline Verdict evaluate(uint8_t commanded, uint8_t settled, uint8_t pg,
                        bool bus_ok, bool interlock_ok, bool latched) {
  if (!bus_ok || !interlock_ok || latched || ((commanded | settled | pg) & 0xc0))
    return {0, 0, true};
  const uint8_t active = commanded & settled;
  const uint8_t missing = active & ~pg;
  return {uint8_t(missing ? 0 : active), missing, missing != 0};
}
}  // namespace cct3
