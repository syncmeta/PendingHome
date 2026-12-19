// g++ -std=c++17 -Ifirmware firmware/tests/protection-v23.cpp -o /tmp/test23
#include "protection-v23.h"
#include <cassert>
#include <algorithm>
#include <cstdio>
#include <cstddef>
struct Fake {
  uint8_t r[4]{0, 255, 0, 255};
  uint8_t feedback = 0x80;
  int fail = -1;
  int writes = 0;
  int write(uint8_t address, uint8_t* packet, size_t n) {
    assert(n == 2 && address == 0x20 && packet[0] < 4);
    if (!writes++) assert(packet[0] == 1 && packet[1] == 0);
    if (fail-- == 0) return 1;
    r[packet[0]] = packet[1];
    return 0;
  }
  int write_readv(uint8_t a, uint8_t *reg, size_t n, uint8_t *out, size_t m) {
    assert(n==1 && m==1 && a==0x20);
    if (fail-- == 0) return 1;
    *out = *reg ? r[*reg] : (feedback | (r[1] & 63)) ^ r[2];
    return 0;
  }
};
int main(){
  using namespace cct23;
  for (int i=0; i<7; ++i) {
    Fake bus; Bank b; bus.fail=i;
    assert(!b.prepare(bus));
  }
  for (int prev=0; prev<64; ++prev) for(int next=0; next<64; ++next) {
    Fake bus; Bank b;
    assert(b.prepare(bus));
    assert(!b.verify(bus,true));
    bus.feedback=0xc0;
    assert(b.select(bus,prev,1000));
    assert(b.staged(next,1249) == (prev ? (prev & next) : (next & -next)));
    auto stage=b.staged(next,1250);
    assert((stage & prev)==(next & prev) && !(stage & ~next));
    assert(__builtin_popcount(stage & ~prev)==int(bool(next & ~prev)));
    assert(b.select(bus,next,1500));
    assert(bus.r[1]==next);
    for(int i=0;i<6;++i) {
      assert(b.ready(i,1749)==bool(prev & next & (1<<i)));
      assert(b.ready(i,1750)==bool(next & (1<<i)));
    }
    bus.feedback=0x80; assert(!b.verify(bus,true));
    bus.feedback=0; assert(!b.verify(bus,true));
    bus.feedback=0xc0; bus.r[3]=255; assert(!b.verify(bus,true));
    bus.r[3]=0xc0; bus.r[1]^=1; assert(!b.verify(bus,true));
  }
  Fake bus; Bank b;
  assert(b.prepare(bus)); bus.feedback=0xc0;
  assert(b.select(bus,1,UINT32_MAX-100));
  assert(!b.ready(0,148) && b.ready(0,149));
  assert(!b.select(bus,64,200));
  bus.fail=0; assert(!b.select(bus,2,300));
  // Emulate a simultaneous all-on request at 20 ms cadence, across rollover.
  for (int request = 1; request <= 63; ++request) {
    Fake io;
    Bank staged;
    assert(staged.prepare(io));
    io.feedback = 0xc0;
    uint32_t start = UINT32_MAX - 150;
    for (uint32_t dt = 0; dt <= 1560; dt += 20) {
      auto now = start + dt;
      auto old = staged.mask;
      assert(staged.select(io, staged.staged(request, now), now));
      assert((staged.mask & old) == old && !(staged.mask & ~request));
      if (old != staged.mask) assert(dt % 260 == 0);
      assert(__builtin_popcount(staged.mask) ==
             std::min(int(dt / 260 + 1), __builtin_popcount(request)));
    }
    assert(staged.mask == request);
    for (int i=0;i<6;i++)
      assert(staged.ready(i,start+1560) == bool(request & (1<<i)));
    assert(staged.staged(0,start+1560)==0);
  }
  Sample s{3100,101,102,1,24,true};
  assert(s.valid()); s.now++; assert(!s.valid());
  s.now--; s.volts=26.1; assert(!s.valid());
  s.volts=24; s.amps=NAN; assert(!s.valid());
  Bank guard;
  Sample quiet{1000,900,950,0,24,true};
  assert(!guard.reset_allowed(quiet));
  guard.latch(950);
  assert(!guard.reset_allowed(quiet));
  quiet.now=1450;
  assert(!guard.reset_allowed(quiet));
  quiet.last_current=1200;
  assert(!guard.reset_allowed(quiet));
  quiet.last_voltage=1250;
  assert(guard.reset_allowed(quiet));
  quiet.amps=0.3f;
  assert(!guard.reset_allowed(quiet));
  guard.latch(UINT32_MAX-300);
  assert(guard.reset_allowed({200,50,100,0,24,true}));
  assert(!guard.reset_allowed({200,50,UINT32_MAX-400,0,24,true}));
  Fake io;
  assert(guard.prepare(io));
  io.r[1]=128; // hidden by input configuration on bit 7
  assert(!guard.verify(io,false));
  puts("PASS: reset freshness, holdoff, rollover and output register corruption");
  puts("PASS: 63 staggered startups, 4096 mask transitions, feedback, bus errors, wraparound and invalid samples");
}
