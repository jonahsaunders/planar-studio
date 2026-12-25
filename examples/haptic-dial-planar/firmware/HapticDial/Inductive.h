#pragma once
#include "Dial.h"

namespace dial {
// OUT0P, OUT0N, OUT1P, OUT1N. Thresholds are prototype screening limits
// in 12-bit ADC counts, to be checked with the real target and ADC.
struct Reading {
  int xp,xn,yp,yn;
  bool valid() const {
    if(xp<180||xn<180||yp<180||yn<180||xp>3915||xn>3915||yp>3915||yn>3915)return false;
    if(abs(xp+xn-4095)>600||abs(yp+yn-4095)>600)return false;
    float mag=hypotf(float(xp-xn),float(yp-yn));
    return mag>1350 && mag<3350;
  }
};
struct Inductive {
  bool ready=false, capturing=false;
  uint32_t sectors=0;
  float last=0,travel=0,loX=4096,hiX=-4096,loY=4096,hiY=-4096;
  float cx=0,cy=0,rx=1,ry=1;
  void start(){*this=Inductive{};capturing=true;}
  bool collect(Reading r) {
    if(!capturing || !r.valid())return capturing=false;
    float x=r.xp-r.xn,y=r.yp-r.yn;
    float a=atan2f(y,x);
    if(a<0)a+=tau;
    if(sectors){
      float delta=wrap(a-last);
      if(fabsf(delta)>.16f)return capturing=false;
      travel+=delta;
    }
    last=a;
    sectors|=uint32_t(1)<<(int(32*a/tau)&31);
    loX=fminf(x,loX);hiX=fmaxf(x,hiX);
    loY=fminf(y,loY);hiY=fmaxf(y,hiY);
    return true;
  }
  bool finish(){
    bool complete=capturing && sectors==0xffffffffu && fabsf(travel)>=tau-.08f;
    capturing=false;
    cx=(hiX+loX)/2;cy=(hiY+loY)/2;
    rx=(hiX-loX)/2;ry=(hiY-loY)/2;
    ready=complete && rx>1500 && ry>1500 && rx<3300 && ry<3300 &&
          fabsf(cx)<450 && fabsf(cy)<450 && fabsf(rx-ry)<700;
    return ready;
  }
  bool angle(Reading r,float &a) const {
    if(!ready || !r.valid())return false;
    float x=(r.xp-r.xn-cx)/rx,y=(r.yp-r.yn-cy)/ry;
    float mag=hypotf(x,y);
    if(mag<.78f||mag>1.22f)return false;
    a=atan2f(y,x);
    if(a<0)a+=tau;
    return true;
  }
};
}
