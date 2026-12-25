#pragma once
// Ideal rotor for exercising the sketch's state transitions on a host.
float idealAngle=0;
struct BLDCDriver3PWM {
  float voltage_limit=0,voltage_power_supply=0,pwm_frequency=0;
  bool enabled=false,follow=true;
  BLDCDriver3PWM(int a,int b,int c,int en){assert(a==PA10 && b==PA8 && c==PA9 && en==PB12);}
  int init(){assert(voltage_limit==5 && voltage_power_supply==5);return 1;}
  void enable(){enabled=true;}
  void disable(){enabled=false;}
  void setPwm(float a,float b,float c) {
    if(follow)idealAngle=atan2f((b-c)/1.7320508f,a-2.5f)/8.f;
  }
};
