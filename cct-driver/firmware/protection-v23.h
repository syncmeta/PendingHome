#pragma once

#include <cmath>
#include <cstdint>

namespace cct23 {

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

// TCA9534 P0..5 drive independent AND inputs. P6 = LOAD_EN, P7 = CLR_N.
// The separate MCU ARM pin must always drop even if I2C fails.
struct Bank {
  uint8_t mask = 0;
  bool fault_seen = false;
  uint32_t trip_time = 0;
  void latch(uint32_t now) {
    fault_seen = true;
    trip_time = now;
    mask = 0;
  }
  bool reset_allowed(const Sample &s) const {
    if (!fault_seen || !s.valid() || std::abs(s.amps) >= 0.3f) return false;
    // Unsigned ages also work across millis() rollover.
    const uint32_t age = s.now - trip_time;
    return age >= 500 && s.now - s.last_current < age && s.now - s.last_voltage < age;
  }
  uint32_t enabled_at[6]{};
  float duty[12]{};
  static constexpr uint8_t address = 0x20;
  template<class Bus> bool put(Bus &bus, uint8_t reg, uint8_t value) {
    uint8_t packet[]{reg, value};
    return bus.write(address, packet, 2) == 0;
  }
  template<class Bus> bool expect(Bus &bus, uint8_t reg, uint8_t value) {
    uint8_t data{};
    return bus.write_readv(address, &reg, 1, &data, 1) == 0 && data == value;
  }
  template<class Bus> bool verify(Bus &bus, bool armed) {
    return expect(bus, 1, mask) && expect(bus, 3, 0xc0) && expect(bus, 2, 0) &&
           expect(bus, 0, (armed ? 0xc0 : 0x80) | mask);
  }
  template<class Bus> bool prepare(Bus &bus) {
    mask = 0;
    return put(bus, 1, 0) && put(bus, 2, 0) && put(bus, 3, 0xc0) && verify(bus, false);
  }
  template<class Bus> bool select(Bus &bus, uint8_t wanted, uint32_t now) {
    if (wanted & 0xc0) return false;
    if (wanted == mask) return true;
    if (!put(bus, 1, wanted)) return false;
    for (int i = 0; i < 6; ++i)
      if ((wanted & ~mask) & (1 << i)) enabled_at[i] = now;
    mask = wanted;
    return verify(bus, true);
  }
  // Drop requests immediately. Admit at most one new branch per settling period.
  uint8_t staged(uint8_t wanted, uint32_t now) const {
    uint8_t keep = wanted & mask;
    for (int i=0; i<6; ++i)
      if ((mask & (1 << i)) && !ready(i, now)) return keep;
    uint8_t pending = wanted & ~mask;
    return keep | (pending & -pending);
  }
  bool ready(int i, uint32_t now) const {
    return (mask & (1 << i)) && now - enabled_at[i] >= 250;
  }
};
inline Bank bank;
}  // namespace cct23
