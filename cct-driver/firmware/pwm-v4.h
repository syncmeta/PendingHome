#pragma once
#include <stdint.h>
namespace cct4 {
// Plan only. Apply all edges atomically, or disable outputs while updating.
// Each pair is CW then WW, both on the same carrier. Zero means disabled.
constexpr unsigned period=4096, channels=12;
// 80 MHz tick, tentative 0.5 us blanking. Must be scoped on the real driver.
constexpr unsigned guard=40;
struct Pulse { uint16_t start, width; };
struct Plan { Pulse p[channels]; };
inline Plan plan(const uint16_t (&requested)[channels], bool safe,
                 uint8_t authorized, uint8_t fault) {
  Plan out{};
  if (!safe) return out;
  unsigned width[channels]{}, total[2]{};
  for(unsigned j=0;j<channels;j+=2) {
    if (!(authorized & ~fault & (1u<<(j/2)))) continue;
    unsigned sum=unsigned(requested[j])+requested[j+1];
    unsigned divisor=sum>period?sum:period;
    for(unsigned k=j;k<j+2;k++) {
      width[k]=unsigned(requested[k])*period/divisor;
      total[k/6]+=width[k];
    }
  }
  // 70W/24V + 5%, rounded up to 3063 mA for either colour.
  constexpr unsigned ticks=6000u*period/3063u;
  unsigned cursor=0;
  for(unsigned k=0;k<channels;k++) {
    // Independent high/low speed timers, three pairs each.
    if(k==6) cursor=0;
    unsigned sum=total[k/6];
    unsigned w=sum>ticks?width[k]*ticks/sum:width[k];
    // Charge the guard against each slot, never lengthen the frame.
    // A continuously driven single colour has no periodic transition.
    unsigned drive=w==period?w:(w>guard?w-guard:0);
    out.p[k]={uint16_t(cursor%period),uint16_t(drive)};
    cursor+=w;
  }
  return out;
}
}
