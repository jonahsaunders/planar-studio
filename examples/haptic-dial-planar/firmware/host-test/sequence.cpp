#include "../HapticDial/HapticDial.ino"
#include <cstdio>
void command(char c){Serial.in.push_back(c);loop();}
int main(){
  setup();assert(!active&&!bridge.enabled);
  command('v');assert(!active);
  command('a');assert(!polarity&&!bridge.enabled);
  command('c');loop();command('k');assert(!encoder.ready);
  command('c');
  for(int i=0;i<=512;i++){idealAngle=dial::tau*i/512;loop();assert(!bridge.enabled);}
  command('k');assert(encoder.ready);
  for(int i=0;i<720;i++){
    idealAngle=i*dial::tau/720;float actual;
    assert(readAngle(actual)&&fabsf(dial::wrap(idealAngle-actual))<.002f);
  }
  idealAngle=0;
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
  command('s');sensorFault=true;loop();assert(!bridge.enabled&&Serial.last=="SENSOR ERROR");
  sensorFault=false;assert(!polarity);
  bridge.follow=true;command('a');bridge.follow=false;
  command('l');assert(active);flat=true;loop();assert(!bridge.enabled&&!polarity);
  command('c');loop();assert(!encoder.capturing&&!encoder.ready);
  flat=false;
  assert((!dial::Reading{2000,1900,3900,3200}.valid()));
  assert((!dial::Reading{4095,0,2048,2048}.valid()));
  puts("PASS: simulated sketch interlock, alignment, stop, heartbeat and sensor failures");
}
