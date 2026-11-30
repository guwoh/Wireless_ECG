#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLE2902.h>
#include <math.h>
#include "../v13_common/frame.h"
// Synthetic transport bring-up only. Hardware acquisition deliberately disabled.
constexpr bool USE_BLE=true;
constexpr uint32_t RATE=500, PERIOD=1000000/RATE;
uint8_t peer[]={0xff,0xff,0xff,0xff,0xff,0xff}; // bench broadcast; replace with receiver MAC
BLECharacteristic* stream=nullptr;
volatile bool connected=false;
class CB:public BLEServerCallbacks{void onConnect(BLEServer*)override{connected=true;}void onDisconnect(BLEServer*s)override{connected=false;s->getAdvertising()->start();}};
uint32_t seq=0,due=0,first=0,stamp=0;uint8_t payload[160],out[250];int count=0;float lp[2]={0,0};
void sendFrame(uint8_t kind,uint32_t s,uint32_t t,uint8_t*p,uint16_t n){
 size_t len=frame(out,kind,2,s,t,p,n);
 if(USE_BLE){if(connected&&stream){stream->setValue(out,len);stream->notify();}}
 else esp_now_send(peer,out,len);
}
void setup(){
 Serial.begin(115200);
 if(USE_BLE){BLEDevice::init("Wireless-ECG-V13");BLEDevice::setMTU(247);auto*s=BLEDevice::createServer();s->setCallbacks(new CB());auto*v=s->createService("6eec1301-b5a3-4f9c-9100-24dc3a871001");stream=v->createCharacteristic("6eec1302-b5a3-4f9c-9100-24dc3a871001",BLECharacteristic::PROPERTY_NOTIFY);stream->addDescriptor(new BLE2902());v->start();s->getAdvertising()->addServiceUUID(v->getUUID());s->getAdvertising()->start();}
 else{WiFi.mode(WIFI_STA);esp_wifi_set_channel(1,WIFI_SECOND_CHAN_NONE);if(esp_now_init()!=ESP_OK)return;esp_now_peer_info_t p{};memcpy(p.peer_addr,peer,6);p.channel=1;esp_now_add_peer(&p);}
 due=micros()+PERIOD;
}
void loop(){
 uint32_t now=micros();if((int32_t)(now-due)<0){delayMicroseconds(100);return;}
 uint32_t missed=(now-due)/PERIOD;if(missed){seq+=missed;count=0;}due+=(missed+1)*PERIOD;
 if(!count){first=seq;stamp=now;}
 float t=float(seq%RATE)/RATE;float q=expf(-powf((t-.32f)/.018f,2));
 for(int ch=0;ch<2;ch++){int32_t raw=int32_t(q*(ch?200000:400000)+10000*sinf(314.159f*t));lp[ch]+=.33f*(raw-lp[ch]);put32(payload+count*16+ch*4,raw);put32(payload+count*16+8+ch*4,int32_t(lp[ch]));}
 if(++count==10){sendFrame(1,first,stamp,payload,160);count=0;}
 if(seq%5==0){uint8_t p[18]={};put16(p+4,1000);sendFrame(2,seq,now,p,18);}
 if(seq%RATE==0){uint8_t p[12]={};p[0]=90;put16(p+1,3900);put16(p+3,uint16_t(-150));put16(p+5,900);put16(p+7,1000);p[11]=7;sendFrame(3,seq,now,p,12);}
 seq++;
}
