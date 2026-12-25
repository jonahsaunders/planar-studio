#pragma once
#include <cmath>
#include <cstdint>

namespace dial {
constexpr float tau = 6.28318530718f;
constexpr float limit = 1.45f; // commanded peak phase volts, not current feedback
inline float clamp(float x, float bound) { return fmaxf(-bound, fminf(bound, x)); }
inline float wrap(float a) { return remainderf(a, tau); }
inline bool goodStatus(uint8_t status) { return (status & 0x38) == 0x20; }
inline int phaseDirection(float travel) {
  return fabsf(travel) >= 0.11f && fabsf(travel) <= 0.28f ? (travel > 0 ? 1 : -1) : 0;
}
struct Phase { float a,b,c; };
inline Phase field(float angle, float amplitude) {
  amplitude=clamp(amplitude,limit);
  float x=cosf(angle)*amplitude, y=sinf(angle)*amplitude;
  return {2.5f+x,2.5f-.5f*x+.8660254f*y,2.5f-.5f*x-.8660254f*y};
}
struct Controller {
  char mode='x';
  float position=0, velocity=0, reference=0, last=0, timer=0, drag=.06f;
  int marker=24;
  bool begin(char m,float raw) {
    switch(m) {
      case 'v':case 'e':case 's':case 'w':case 't':case 'l': break;
      default: mode='x'; return false;
    }
    mode=m; last=raw; reference=position=velocity=timer=0;
    return true;
  }
  // Works over the encoder wrap and supports multi-revolution travel.
  bool sample(float raw,float dt) {
    float delta=wrap(raw-last);
    if (!std::isfinite(delta) || !(dt>0 && dt<=.015f) || fabsf(delta)>.18f) return false;
    position+=delta; last=raw;
    velocity+=dt/(.009f+dt)*(delta/dt-velocity);
    return fabsf(velocity)<19.f; // reject overspeed and discontinuities
  }
  int ticks() const {
    int divisions=mode=='e'?24:mode=='v'?100:mode=='l'?40:60;
    return int(lroundf(position*divisions/tau));
  }
  float demand(float dt) {
    float u=0;
    switch(mode) {
      case 'v':u=-.85f*sinf(100*position)-.035f*velocity;break;
      case 'e':{
        float scale=(marker>0 && ticks()%marker==0)?1.9f:1.0f;
        u=-scale*sinf(24*position)-.05f*velocity;break;
      }
      case 's':u=-1.55f*position-.14f*velocity;break;
      case 'w':u=-drag*velocity;break;
      case 't': // Return one turn in 60 seconds. Stop if stalled or restrained.
        timer+=dt;
        reference=-tau*fminf(timer/60.f,1.f);
        if (fabsf(reference-position)>.60f || timer>61.f) {mode='x';break;}
        u=5.f*(reference-position)-.16f*velocity;break;
      case 'l':{
        int k=(ticks()%40+40)%40;
        float depth=(k==7||k==19||k==32)?2.1f:.55f;
        u=-depth*sinf(40*position)-.04f*velocity;break;
      }
    }
    return clamp(u,limit);
  }
};
}
