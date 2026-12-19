#define CCT_HOST
#include "../driver-v4.h"
#include <cassert>
struct Bus {
  uint8_t reg[8]{};
  bool enabled=false,alive=false,bad=false;
  cct4::Plan frame{};
  bool init(){return true;}
  bool read(int a,uint8_t &v){v=reg[a];return !bad;}
  bool write(int a,uint8_t v){reg[a]=v;return !bad;}
  void run(bool on){enabled=on;}
  void heart(bool on){alive=on;}
  bool blank(){frame={};return true;}
  bool apply(cct4::Plan value){frame=value;return true;}
};
int main(){
  for(int fault=0;fault<6;fault++){
    Bus bus;
    cct4::Controller c;
    c.init(bus,0);
    c.tick(bus,20);
    assert(!c.running && !bus.reg[2]);
    c.set(0,1);
    bus.reg[1]=0xc0;
    c.tick(bus,40);
    assert(!c.running && !bus.reg[2]);
    c.set(0,0);
    c.tick(bus,60);
    assert(c.running);
    c.set(0,1);c.set(2,1);
    for(int t=80;t<=320;t+=20){
      c.tick(bus,t);
      assert(bus.reg[2]==1 && !bus.frame.p[0].width);
    }
    c.tick(bus,340);
    assert(bus.reg[2]==3 && bus.frame.p[0].width && !bus.frame.p[2].width);
    if(fault==0)bus.reg[1]|=1;
    if(fault==1)bus.reg[1]=0x40;
    if(fault==2)bus.reg[2]=7;
    if(fault==3)bus.reg[6]=255;
    if(fault==4)bus.bad=true;
    c.tick(bus,fault==5?500:360);
    assert(c.failed && !bus.enabled && !bus.alive && !bus.frame.p[0].width);
    bus.reg[1]=0xc0;
    bus.bad=false;
    c.tick(bus,520);
    assert(!bus.enabled && !bus.reg[2]);
  }
}
