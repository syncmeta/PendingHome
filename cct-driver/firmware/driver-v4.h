#pragma once
#include "pwm-v4.h"
#include <cstring>
#ifndef CCT_HOST
#include "driver/ledc.h"
#include "driver/gpio.h"
#include "esp_rom_sys.h"
#endif
namespace cct4 {
constexpr int pins[12]={4,13,14,16,17,18,19,21,22,23,25,15};
struct Controller {
  uint16_t want[12]{};
  Plan previous{};
  uint8_t req=0, feedback=0;
  bool failed=false, running=false, beat=false;
  uint32_t start[6]{}, last=0;
  void set(unsigned i,float value) {
    if(i<12) want[i]=value>0?(value>=1?period:uint16_t(value*period)):0;
  }
  template<class IO> void stop(IO &io){
    failed=true;
    io.run(false);
    io.heart(false);
    io.blank();
    io.write(2,0);
    req=0;
  }
  template<class IO> void init(IO &io,uint32_t now) {
    if(!io.init() || !io.write(2,0) || !io.write(6,0xc0) ||
       !io.write(7,255) || !io.write(5,0)) return stop(io);
    last=now;
  }
  template<class IO> void tick(IO &io,uint32_t now) {
    if(failed) return;
    uint8_t config,actual;
    if(now-last>80 || !io.read(6,config) || config!=0xc0 ||
       !io.read(2,actual) || actual!=req || !io.read(1,feedback)) return stop(io);
    last=now;
    io.heart(beat=!beat);
    io.run(true);
    if((feedback&0xc0)!=0xc0){
      if(running) return stop(io);
      return;
    }
    uint8_t target=0;
    for(int j=0;j<6;j++) if(want[2*j] || want[2*j+1]) target|=1u<<j;
    if(!running) {
      if(target || (feedback&63)) return;
      running=true;
    }
    // A fault or manual loss of permission blocks further changes until restart.
    if(feedback&63) return stop(io);
    uint8_t next=req&target;
    bool settling=false;
    for(int j=0;j<6;j++) if((next>>j&1) && now-start[j]<250) settling=true;
    if(!settling) for(int j=0;j<6;j++) if(((target&~next)>>j)&1){
      next|=1u<<j; start[j]=now; break;
    }
    uint8_t ready=0;
    for(int j=0;j<6;j++) if((next>>j&1) && now-start[j]>=250) ready|=1u<<j;
    Plan frame=plan(want,true,ready,0);
    if(next!=req || std::memcmp(&frame,&previous,sizeof(frame))) {
      if(!io.blank() || (next!=req && !io.write(2,next)) || !io.apply(frame)) return stop(io);
      req=next; previous=frame;
    }
  }
};
#ifndef CCT_HOST
template<class Bus> struct EspIO {
  Bus *bus;
  void run(bool x){gpio_set_level(GPIO_NUM_27,x);}
  void heart(bool x){gpio_set_level(GPIO_NUM_26,x);}
  bool write(uint8_t reg,uint8_t value){
    uint8_t bytes[]={reg,value};
    return bus->write(0x20,bytes,2)==0;
  }
  bool read(uint8_t reg,uint8_t &value){
    return bus->write(0x20,&reg,1)==0 && bus->read(0x20,&value,1)==0;
  }
  bool init(){
    for(auto p:{GPIO_NUM_26,GPIO_NUM_27}){
      if(gpio_set_level(p,0)||gpio_set_direction(p,GPIO_MODE_OUTPUT)) return false;
    }
    for(int j=0;j<2;j++){
      ledc_timer_config_t t{};
      t.speed_mode=ledc_mode_t(j); t.timer_num=LEDC_TIMER_0;
      t.duty_resolution=LEDC_TIMER_12_BIT; t.freq_hz=19531; t.clk_cfg=LEDC_USE_APB_CLK;
      if(ledc_timer_config(&t)) return false;
      for(int k=0;k<6;k++){
        ledc_channel_config_t c{};
        c.speed_mode=t.speed_mode; c.channel=ledc_channel_t(k);
        c.timer_sel=t.timer_num; c.gpio_num=pins[6*j+k];
        if(ledc_channel_config(&c)) return false;
      }
    }
    return true;
  }
  bool apply(const Plan &frame){
    for(int k=0;k<12;k++){
      auto mode=ledc_mode_t(k/6); auto ch=ledc_channel_t(k%6);
      if(ledc_set_duty_with_hpoint(mode,ch,frame.p[k].width,frame.p[k].start) ||
         ledc_update_duty(mode,ch)) return false;
    }
    return true;
  }
  bool blank(){
    bool ok=apply(Plan{});
    esp_rom_delay_us(120);
    return ok;
  }
};
inline Controller controller;
#endif
}
