#include "protection-v21.h"
#include <cassert>
using namespace cct21;
int main() {
  Sample normal{1500,1200,1201,3.0,24.0,true};
  auto check=[&](Action expected, bool allowed,bool request,bool armed,bool driving,bool fault=false,bool latch=false,bool floor=false){
    assert(decide(normal,allowed,request,armed,driving,1000,fault,latch,floor)==expected);
  };
  check(Action::Off,false,true,false,false);
  check(Action::Off,true,false,true,true);
  check(Action::Arm,true,true,false,false);
  normal.now=1249;
  check(Action::Wait,true,true,true,false);
  normal.now=1250;
  check(Action::Run,true,true,true,false);
  check(Action::Trip,true,true,true,false,true);
  check(Action::Isolate,true,true,true,true,true);
  check(Action::Run,true,true,true,true,false,true);
  check(Action::Trip,true,true,false,false,false,true);
  check(Action::Trip,true,true,true,true,false,false,true);
  normal.now=4200;
  check(Action::Trip,true,true,true,true);
  normal.now=1500;
  normal.volts=19;
  check(Action::Trip,true,true,true,true);
  normal.volts=24;
  normal.amps=13.2;
  check(Action::Trip,true,true,true,true);
  normal.amps=0;
  normal.monitor_ok=false;
  check(Action::Trip,true,true,true,true);
  normal.monitor_ok=true;
  normal.amps=NAN;
  check(Action::Trip,true,true,true,true);
  normal={100,UINT32_MAX-30,UINT32_MAX-20,0,24,true};
  assert(normal.valid());
}
