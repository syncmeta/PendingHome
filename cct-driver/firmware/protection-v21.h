#pragma once

#include <cmath>
#include <cstdint>

namespace cct21 {

struct Sample {
  uint32_t now;
  uint32_t last_current;
  uint32_t last_voltage;
  float amps;
  float volts;
  bool monitor_ok;

  bool valid() const {
    return monitor_ok && last_current && last_voltage && now - last_current < 3000 &&
           now - last_voltage < 3000 && std::isfinite(amps) && amps > -0.3f &&
           volts >= 21.0f && volts <= 26.0f;
  }
};

enum class Action { Off, Arm, Wait, Run, Isolate, Trip };

// FAULT_N is shared. Keep a running branch latched off in hardware by
// holding ARM steady, then inhibit the next rising edge until manual reset.
inline Action decide(const Sample &sample, bool permitted, bool requested,
                     bool armed, bool driving, uint32_t armed_at,
                     bool fault, bool latched, bool limiter_exhausted) {
  if (!permitted)
    return Action::Off;
  if (!sample.valid() || sample.amps > 13.0f || limiter_exhausted)
    return Action::Trip;
  if (armed && driving && fault)
    return requested ? Action::Isolate : Action::Trip;
  if (!requested)
    return Action::Off;
  if (!armed)
    return latched ? Action::Trip : Action::Arm;
  if (sample.now - armed_at < 250)
    return Action::Wait;
  if (!driving && (fault || latched))
    return Action::Trip;
  return Action::Run;
}

}  // namespace cct21
