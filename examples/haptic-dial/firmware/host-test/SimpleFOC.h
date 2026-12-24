#pragma once
// Ideal rotor for exercising the sketch's state transitions on a host.
float idealAngle=0;
struct BLDCDriver6PWM {
  float voltage_limit=0,voltage_power_supply=0,pwm_frequency=0;
  bool enabled=false,follow=true;
  BLDCDriver6PWM(int,int,int,int,int,int){}
  int init(){return 1;}
  void enable(){enabled=true;}
  void disable(){enabled=false;}
  void setPwm(float a,float b,float c) {
    if(follow)idealAngle=atan2f((b-c)/1.7320508f,a-6)/8.f;
  }
};
