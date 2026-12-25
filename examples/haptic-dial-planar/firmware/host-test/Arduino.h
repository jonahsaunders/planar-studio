#pragma once
#include <string>
#include <cstdint>
#include <deque>
#include <cmath>
#include <cassert>
enum {PA0,PA1,PA4,PA5,PA2,PA3,PA8,PA9,PA10,PB11,PB12,INPUT,OUTPUT,LOW,FALLING};
bool fault=false;
void (*irq)()=nullptr;
int digitalPinToInterrupt(int p){return p;}
void attachInterrupt(int p,void (*fn)(),int edge){assert(p==PB11 && edge==FALLING);irq=fn;}
void pinMode(int,int){}
void digitalWrite(int,int){}
int digitalRead(int pin){assert(pin==PB11);return !fault;}
uint32_t elapsed_us=0;
uint32_t millis(){return elapsed_us/1000;}
uint32_t micros(){return elapsed_us;}
void delay(int t){elapsed_us+=t*1000;}
struct Port {
  void setRx(int p){assert(p==PA3);}
  void setTx(int p){assert(p==PA2);}
  std::deque<char> in;
  std::string last;
  void begin(int){}
  int available(){return in.size();}
  int availableForWrite(){return 64;}
  int read(){char c=in.front();in.pop_front();return c;}
  void println(const char* text){last=text;}
  template<class... T> void print(T...){}
  template<class... T> void println(T...){}
} Serial;

extern float idealAngle;
bool sensorFault=false,flat=false;
void analogReadResolution(int bits){assert(bits==12);}
int analogRead(int pin) {
  elapsed_us+=50;
  if(sensorFault)return 0;
  if(flat)return 2048;
  float a=idealAngle;
  float d=(pin==PA0||pin==PA1)?(1190*cosf(a)+42):(1160*sinf(a)-61);
  return int(lroundf(2047.5f+((pin==PA0||pin==PA4)?d:-d)));
}
