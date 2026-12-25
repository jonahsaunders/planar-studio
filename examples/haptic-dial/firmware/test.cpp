#include <initializer_list>
#include "HapticDial/Dial.h"
#include <cassert>
#include <cstdio>
int main(){
  using namespace dial;
  Controller c;
  assert(!c.begin('?',0) && c.demand(.001f)==0);
  assert(goodStatus(0x20) && !goodStatus(0x30) && !goodStatus(0x28) && !goodStatus(0));
  assert(phaseDirection(.195)==1 && phaseDirection(-.196)==-1 && phaseDirection(.08)==0);
  c.begin('v',tau-.01f);assert(c.sample(.005f,.001f));assert(fabsf(c.position-.015f)<1e-5);
  assert(!c.sample(2,.001f));assert(!c.sample(.005f,.08f));
  for(char m: {'v','e','s','l','w','t'}){
    assert(c.begin(m,0));
    c.position=.01f;c.velocity=.2f;assert(c.demand(.001f)<0);
    for(int j=-500;j<500;++j){
      c.position=.001f*j;
      float v=c.demand(.0005f);assert(fabsf(v)<=limit);
      Phase p=field(c.position*8,v);
      assert(fabsf(p.a+p.b+p.c-7.5f)<.0001f);
      for(float x:{p.a,p.b,p.c})assert(x>1.04f && x<3.96f);
    }
  }
  c.begin('e',0);c.position=tau;assert(c.ticks()==24);
  c.begin('v',0);c.position=-tau;assert(c.ticks()==-100);
  c.begin('t',0);c.position=.8f;assert(c.demand(.002f)==0 && c.mode=='x');
  c.begin('t',0);for(int i=0;i<6200;i++){c.position=c.reference;c.demand(.01f);}
  assert(c.mode=='x' && fabsf(c.reference+tau)<1e-5f);
  puts("PASS: six modes, sensor faults, timing, direction, phase bounds, wrap and timer");
}
