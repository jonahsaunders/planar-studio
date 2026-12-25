#pragma once
#include <cassert>
struct Bus {
  int status=32,index=0,raw=0;
  bool fail=false;
  void setSDA(int pin){assert(pin==PB7);}
  void setSCL(int pin){assert(pin==PA15);}
  void begin(){}
  void setClock(int speed){assert(speed==100000);}
  void beginTransmission(int a){assert(a==0x36);}
  void write(uint8_t a){assert(a==0x0b);}
  int endTransmission(bool stop){assert(!stop);return fail;}
  int requestFrom(uint8_t addr,uint8_t count){
    assert(addr==0x36 && count==3);
    elapsed_us+=700;index=0;
    raw=int(lroundf(idealAngle*4096/6.2831853f))&4095;
    return 3;
  }
  int read(){int bytes[]={status,raw>>8,raw&255};return bytes[index++];}
} Wire;
