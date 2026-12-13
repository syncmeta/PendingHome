// Host model for classic ESP32 with ESPHome 2026.7.4, no GPIO involved.
#include "../cct_pwm.h"

#include <algorithm>
#include <array>
#include <cassert>
#include <cstdio>

using cct::period;
using cct::full_scale;
constexpr float cap = 0.66f;
constexpr int angles[] = {0, 120, 240, 60, 180, 300};

int hpoint(float angle) { return int(angle * full_scale / 360.0f); }

struct Output {
  float limit;
  int start = -1, duty = -1;
  float get_max_power() const { return limit; }
  void set_phase_angle(float angle) { start = hpoint(angle); }
  void set_level(float level) { duty = int(std::round(level * limit * full_scale)); }
};

void sweep() {
  for (int angle : angles) {
    int cold = hpoint(angle);
    for (int i = 0; i < period; ++i) {
      float mix = float(i) / full_scale;
      // All representable HPOINT values, even outside the operating range.
      int start = hpoint(cct::warm_angle(cold, mix));
      assert((start + i + cct::gap) % period == cold);
      for (float limit : {cap, cap * 0.95f, cap * 0.3f, 0.0f}) {
        Output warm{limit};
        cct::write_warm(&warm, cold, mix);
        int cw = int(std::round((1 - mix) * limit * full_scale));
        assert((warm.start + warm.duty + cct::gap) % period == cold);
        assert(warm.duty + cw + cct::gap < period);
      }
    }
  }
}

using Wave = std::array<int, period>;
void report(const char *name, float mix, bool aligned) {
  Wave banks[2]{};
  for (int i = 0; i < 6; ++i) {
    int cold = aligned ? 0 : hpoint(angles[i]);
    Output warm{cap};
    cct::write_warm(&warm, cold, mix);
    int cw = int(std::round((1 - mix) * cap * full_scale));
    for (int t = 0; t < period; ++t) {
      bool a = (t - cold + period) % period < cw;
      bool b = (t - warm.start + period) % period < warm.duty;
      assert(!(a && b));
      banks[i / 3][t] += a + b;
    }
  }
  // Any relative offset can align the two bank maxima.
  int peak = 0;
  for (const auto &bank : banks)
    peak += *std::max_element(bank.begin(), bank.end());
  assert(peak == (aligned ? 6 : 4));

  // Offset zero only for AC RMS and shunt loss.
  double sum = 0, square = 0;
  for (int i = 0; i < period; ++i) {
    double amps = 2.92 * (banks[0][i] + banks[1][i]);
    sum += amps;
    square += amps * amps;
  }
  double mean = sum / period;
  double ac = std::sqrt(square / period - mean * mean);
  std::printf("%s: mean %.3f A, peak %.2f A, AC %.3f A rms, RS1 %.3f W\n",
              name, mean, peak * 2.92, ac, square / period * 0.002);
}

int main() {
  sweep();
  report("aligned CW", 0, true);
  report("CW", 0, false);
  report("WW", 1, false);
  report("50/50", 0.5f, false);
}
