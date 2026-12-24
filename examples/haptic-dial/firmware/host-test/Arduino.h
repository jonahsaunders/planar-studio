#pragma once
#include <string>
#include <cstdint>
#include <deque>
#include <cmath>
enum {PB7,PB8,A_PHASE_UH,A_PHASE_UL,A_PHASE_VH,A_PHASE_VL,A_PHASE_WH,A_PHASE_WL};
uint32_t elapsed_us=0;
uint32_t millis(){return elapsed_us/1000;}
uint32_t micros(){return elapsed_us;}
struct Port {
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
