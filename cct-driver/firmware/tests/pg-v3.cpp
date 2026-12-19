#include "pg-v3.h"
#include <cassert>
#include <cstdio>
int main() {
  for(int cmd=0;cmd<64;++cmd)
    for(int settled=0;settled<64;++settled)
      for(int pg=0;pg<64;++pg) {
        auto result=cct3::evaluate(cmd,settled,pg,true,true,false);
        for(int i=1;i<64;i*=2) {
          bool requested=(cmd&i)&&(settled&i);
          assert(bool(result.missing_pg&i)==(requested&&!(pg&i)));
          assert(bool(result.allow_pwm&i)==(requested&&!result.trip));
        }
        assert(result.trip==bool(result.missing_pg));
        for(int fault=0;fault<3;fault++) {
          auto r=cct3::evaluate(cmd,settled,pg,fault!=0,fault!=1,fault==2);
          assert(r.trip&&!r.allow_pwm);
        }
      }
  assert(cct3::evaluate(1,1,129,true,true,false).trip);
  puts("PASS 262144 PG combinations plus bus/interlock/latch failures");
}
