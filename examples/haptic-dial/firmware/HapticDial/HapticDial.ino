// Rev B. The trace order A/B/C reaches OUTW/OUTU/OUTV respectively.
// Drive STBY via PB12. PB11 monitors the open-drain EN/FAULT node.
#include <Arduino.h>
#include <SimpleFOC.h>
#include <Wire.h>
#include "Dial.h"

BLDCDriver3PWM bridge(PA10,PA8,PA9,PB12);
dial::Controller haptic;
bool initialized=false, active=false;
// Latch the driver's automatic retry pulses even between encoder reads.
volatile bool faultSeen=false;
void driverFault(){faultSeen=true;}
bool driverOK(){return !faultSeen && digitalRead(PB11);}
float zeroAngle=0;
int polarity=0;
uint32_t pingAt=0, sampleAt=0, reportAt=0, poweredAt=0;

bool readAngle(float &a) {
  Wire.beginTransmission(0x36);
  Wire.write(uint8_t(0x0b)); // STATUS followed by RAW_ANGLE[11:8] and [7:0]
  if (Wire.endTransmission(false)!=0) return false;
  if (Wire.requestFrom(uint8_t(0x36),uint8_t(3))!=3) return false;
  int status=Wire.read(), high=Wire.read(), low=Wire.read();
  if (!dial::goodStatus(status) || high<0 || high>15 || low<0) return false;
  a=((high<<8)|low)*dial::tau/4096.f;
  return true;
}
void stopDrive(const char *why) {
  if(initialized) bridge.disable();
  if(faultSeen)polarity=0;
  active=false; haptic.mode='x';
  Serial.println(why);
}
void drive(float angle,float amplitude) {
  dial::Phase p=dial::field(angle,amplitude);
  bridge.setPwm(p.a,p.b,p.c);
}
// During automatic calibration abort immediately on stop or bad magnet status.
bool alignMove(float from,float to,uint32_t duration,float &a) {
  uint32_t start=millis();
  do {
    if(Serial.available() && Serial.read()=='x') return false;
    if(!driverOK() || !readAngle(a))return false;
    float t=fminf(1.f,float(millis()-start)/float(duration));
    drive(from+(to-from)*t,1.45f);
  } while(millis()-start<duration);
  return true;
}
bool alignRotor() {
  float start=0,end=0,back=0;
  faultSeen=false;
  bridge.enable();
  delay(2);
  bool ok=alignMove(0,0,350,start)
    && alignMove(0,dial::tau/4,300,end)
    && alignMove(dial::tau/4,dial::tau/4,220,end)
    && alignMove(dial::tau/4,0,300,back) && alignMove(0,0,250,back);
  bridge.disable();
  polarity=ok?dial::phaseDirection(dial::wrap(end-start)):0;
  if(!polarity || fabsf(dial::wrap(back-start))>.045f) {polarity=0;return false;}
  zeroAngle=back;
  return true;
}
void setup() {
  pinMode(PB12,OUTPUT);
  digitalWrite(PB12,LOW);
  pinMode(PB11,INPUT);
  attachInterrupt(digitalPinToInterrupt(PB11),driverFault,FALLING);
  Serial.setRx(PA3); Serial.setTx(PA2);
  Serial.begin(115200);
  Wire.setSDA(PB7); Wire.setSCL(PA15);
  Wire.begin(); Wire.setClock(100000);
  bridge.pwm_frequency=25000;
  bridge.voltage_power_supply=5.f; bridge.voltage_limit=5.f;
  initialized=bridge.init()!=0;
  stopDrive(initialized?"IDLE":"PWM ERROR");
}
void loop() {
  if(Serial.available()) {
    char c=Serial.read();
    if(c=='x') {stopDrive("STOP");return;}
    if(c=='.')pingAt=millis();
    if(c=='?' && !active) {
      float angle;
      if(readAngle(angle))Serial.println(angle,5);else Serial.println("SENSOR ERROR");
    }
    if(initialized && c=='a' && !active){
      Serial.println(alignRotor()?"ALIGNED":"ALIGN ERROR");
      return;
    }
    if(c=='+') haptic.drag=.15f;
    if(c=='-') haptic.drag=.02f;
    if(c>='0' && c<='9') haptic.marker=(c-'0')*24;
    if(c=='v'||c=='e'||c=='w'||c=='l'||c=='s'||c=='t'){
      float angle;
      if(!initialized || !polarity || active || !readAngle(angle)) {
        stopDrive("ARM ERROR");return;
      }
      haptic.begin(c,angle);bridge.enable();delay(2);
      if(!driverOK()){polarity=0;stopDrive("DRIVER FAULT");return;}
      active=true;
      pingAt=poweredAt=millis(); sampleAt=micros(); return;
    }
  }
  if(!active)return;
  if(!driverOK()){polarity=0;stopDrive("DRIVER FAULT");return;}
  if(millis()-pingAt>750 || millis()-poweredAt>90000){stopDrive("TIMEOUT");return;}
  float angle;
  if(!readAngle(angle)){stopDrive("SENSOR ERROR");return;}
  uint32_t now=micros();
  float dt=(now-sampleAt)*1e-6f; sampleAt=now;
  if(!haptic.sample(angle,dt)){stopDrive("TRACK ERROR");return;}
  float u=haptic.demand(dt);
  if(haptic.mode=='x'){stopDrive("TIMER STOP");return;}
  drive(8.f*polarity*dial::wrap(angle-zeroAngle)+dial::tau/4,polarity*u);
  if(millis()-reportAt>=20 && Serial.availableForWrite()>=38){
    reportAt=millis();
    Serial.print(haptic.mode);Serial.print(',');
    Serial.print(haptic.ticks());Serial.print(',');
    Serial.print(haptic.position,4);Serial.print(',');
    Serial.println(haptic.velocity,3);
  }
}
