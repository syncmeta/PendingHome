// g++ -std=c++17 -Ifirmware firmware/tests/protection-v22.cpp -o /tmp/test22
#include "protection-v22.h"
#include <cassert>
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
  using namespace cct22;
  for (int i=0; i<6; ++i) {
    Fake bus; Bank b; bus.fail=i;
    assert(!b.prepare(bus));
  }
  for (int prev=0; prev<64; ++prev) for(int next=0; next<64; ++next) {
    Fake bus; Bank b;
    assert(b.prepare(bus));
    assert(!b.verify(bus,true));
    bus.feedback=0xc0;
    assert(b.select(bus,prev,1000));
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
  Sample s{3100,101,102,1,24,true};
  assert(s.valid()); s.now++; assert(!s.valid());
  s.now--; s.volts=26.1; assert(!s.valid());
  s.volts=24; s.amps=NAN; assert(!s.valid());
  puts("PASS: 4096 mask transitions, feedback, bus errors, wraparound and invalid samples");
}
