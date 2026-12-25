#include "../HapticDial/HapticDial.ino"
#include <cstdio>
void command(char c){Serial.in.push_back(c);loop();}
int main(){
  setup();assert(!active&&!bridge.enabled);
  command('v');assert(!active);
  bridge.follow=false;command('a');assert(!polarity&&!bridge.enabled);
  bridge.follow=true;command('a');assert(polarity==1&&!bridge.enabled);
  bridge.follow=false;
  command('e');assert(active&&bridge.enabled);
  command('x');assert(!active&&!bridge.enabled);
  command('s');fault=true;loop();assert(!bridge.enabled&&Serial.last=="DRIVER FAULT");fault=false;
  assert(!polarity);
  bridge.follow=true;command('a');bridge.follow=false;
  command('s');assert(active);irq();loop();assert(!bridge.enabled&&!polarity);
  bridge.follow=true;command('a');bridge.follow=false;
  command('w');assert(active);
  elapsed_us+=751000;loop();assert(!bridge.enabled&&Serial.last=="TIMEOUT");
  command('s');Wire.status=0;loop();assert(!bridge.enabled&&Serial.last=="SENSOR ERROR");
  Wire.status=32;command('l');Wire.fail=true;loop();assert(!bridge.enabled);
  puts("PASS: simulated sketch interlock, alignment, stop, heartbeat and sensor failures");
}
