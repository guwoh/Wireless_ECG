#include <Arduino.h>
#include <Wire.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLE2902.h>
#include <math.h>
#include "fuel_gauge.h"
#include <atomic>
// Provisional classic ESP32 DevKit only. Verify pins and voltage range before bench use.
constexpr bool BENCH_SENSOR_MODE = false;
constexpr int ECG_A=34, ECG_B=35, SDA_PIN=21, SCL_PIN=22;
constexpr uint8_t IMU=0x68;
constexpr uint32_t PERIOD_US=2000;
BLECharacteristic *stream;
std::atomic<bool> connected{false};
Gauge gauge;
uint32_t lastDemoPower=0;
uint32_t nextTick, seq=0, first=0;
uint8_t packet[20], count=0;
bool imuReady=false;
void put32(uint8_t *p,uint32_t v){for(int i=0;i<4;i++)p[i]=v>>(8*i);}
void put16(uint8_t *p,int16_t v){p[0]=uint16_t(v)&255;p[1]=uint16_t(v)>>8;}
class Callbacks: public BLEServerCallbacks {
 void onConnect(BLEServer*) override {connected=true;}
 void onDisconnect(BLEServer* s) override {connected=false;s->getAdvertising()->start();}
};
bool regWrite(uint8_t reg,uint8_t v){
 Wire.beginTransmission(IMU);Wire.write(reg);Wire.write(v);return Wire.endTransmission()==0;
}
bool readIMU(int16_t *v){
 Wire.beginTransmission(IMU);Wire.write(0x3b);if(Wire.endTransmission(false))return false;
 if(Wire.requestFrom(IMU,(uint8_t)14)!=14)return false;
 int16_t raw[7];for(int i=0;i<7;i++){uint8_t hi=Wire.read(),lo=Wire.read();raw[i]=(int16_t)((hi<<8)|lo);}
 for(int i=0;i<3;i++){v[i]=raw[i];v[i+3]=raw[i+4];}return true;
}
uint16_t demo(uint32_t n,int ch){
 float t=float(n%500)/500.0f;
 float q=expf(-powf((t-.32f)/.018f,2));
 float p=.12f*expf(-powf((t-.16f)/.04f,2));
 float tw=.24f*expf(-powf((t-.56f)/.07f,2));
 return (uint16_t)constrain(1900+int((q+p+tw)*(ch?700:1100)),0,4095);
}
void setup(){
 Serial.begin(115200);
 if(BENCH_SENSOR_MODE){
  analogReadResolution(12);
  pinMode(ECG_A,INPUT);pinMode(ECG_B,INPUT);
  Wire.begin(SDA_PIN,SCL_PIN,400000);Wire.setTimeOut(3);
  imuReady=regWrite(0x6b,0x01)&&regWrite(0x1a,0x03)&&regWrite(0x19,9)&&regWrite(0x1b,0)&&regWrite(0x1c,0);
 }
 BLEDevice::init("EDABK-ECG");
 BLEServer* server=BLEDevice::createServer();server->setCallbacks(new Callbacks());
 BLEService* service=server->createService("6eec0001-b5a3-4f9c-9100-24dc3a871001");
 stream=service->createCharacteristic("6eec0002-b5a3-4f9c-9100-24dc3a871001",BLECharacteristic::PROPERTY_NOTIFY);
 stream->addDescriptor(new BLE2902());service->start();
 BLEAdvertising* adv=server->getAdvertising();adv->addServiceUUID(service->getUUID());adv->start();
 nextTick=micros()+PERIOD_US;
}
void notify(uint8_t* p){if(connected){stream->setValue(p,20);stream->notify();}}
void powerTelemetry(){
 uint32_t now=millis();
 uint8_t p[20]={3};put32(p+1,seq);
 if(!BENCH_SENSOR_MODE){
  if(now-lastDemoPower<1000)return;
  lastDemoPower=now;
  uint8_t soc=100-min((uint32_t)100,now/60000);
  p[5]=soc;put16(p+6,3300+soc*9);put16(p+8,-80);
  put16(p+10,soc*5);put16(p+12,500);put16(p+14,8);p[16]=7;
 }else{
  if(!gauge.poll(now))return;
  p[5]=(uint8_t)gauge.soc;put16(p+6,gauge.mv);put16(p+8,(int16_t)gauge.maRaw);
  put16(p+10,gauge.remaining);put16(p+12,gauge.full);put16(p+14,gauge.flags);
  p[16]=(gauge.valid?1:0)|(gauge.trusted()?4:0);
 }
 notify(p);
}
void loop(){
 uint32_t now=micros();
 if((int32_t)(now-nextTick)<0){delay(1);return;}
 uint32_t missed=(now-nextTick)/PERIOD_US;
 if(missed){seq+=missed;count=0;}
 nextTick+=(missed+1)*PERIOD_US;
 if(!connected){count=0;seq++;return;}
 uint16_t a=BENCH_SENSOR_MODE?analogRead(ECG_A):demo(seq,0);
 uint16_t b=BENCH_SENSOR_MODE?analogRead(ECG_B):demo(seq,1);
 if(!count){first=seq;packet[0]=1;put32(packet+1,first);}
 int k=5+3*count;packet[k]=a&255;packet[k+1]=((a>>8)&15)|((b&15)<<4);packet[k+2]=b>>4;
 count++;
 if(count==5){
  notify(packet);count=0;
  uint8_t p[20]={2};put32(p+1,seq);
  int16_t v[6]={0,0,16384,0,0,0};
  bool valid=!BENCH_SENSOR_MODE || (imuReady&&readIMU(v));
  for(int i=0;i<6;i++)put16(p+5+2*i,v[i]);
  p[17]=(valid?1:0)|(!BENCH_SENSOR_MODE?2:0);notify(p);
  powerTelemetry();
 }
 seq++;
}
