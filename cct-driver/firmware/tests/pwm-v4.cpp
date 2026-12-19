#include "../pwm-v4.h"
#include <cassert>
#include <random>
using namespace cct4;
int main(){
  std::mt19937 rng(42);
  uint16_t in[channels]{period,0};
  assert(plan(in,true,1,0).p[0].width==period);
  in[0]=in[1]=period/2;
  auto mix=plan(in,true,1,0);
  assert(mix.p[0].width+guard==mix.p[1].start);
  assert(mix.p[1].start+mix.p[1].width+guard==period);
  in[0]=guard; in[1]=0;
  assert(!plan(in,true,1,0).p[0].width);
  for(int test=0;test<4096;test++){
    for(auto &w:in) w=test==0?period:rng()%8193;
    bool safe=test%13!=1;
    unsigned auth=test%2?63:rng()%64, fault=test%2?0:rng()%64;
    auto out=plan(in,safe,auth,fault);
    unsigned group[2]{},sum=0, active[period]{};
    for(unsigned k=0;k<channels;k++){
      auto p=out.p[k];
      assert(p.start<period && p.width<=period && p.width<=in[k]);
      if(!safe || !(auth & ~fault & (1u<<(k/2)))) assert(!p.width);
      sum+=p.width; group[k/6]+=p.width;
      unsigned envelope=p.width && p.width<period?p.width+guard:p.width;
      for(unsigned t=0;t<envelope;t++){
        auto &mask=active[(p.start+t)%period];
        unsigned bit=1u<<(k/2);
        assert(!(mask&bit));
        mask|=bit;
        assert(__builtin_popcount(mask & 7)<=2);
        assert(__builtin_popcount(mask >> 3)<=2);
      }
    }
    for(auto n:group) assert(n*3063<=6000*period);
    assert(sum*3063<=12000*period);
  }
}
