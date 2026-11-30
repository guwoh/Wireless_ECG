#pragma once
#include <Arduino.h>
#include <Wire.h>
// BQ27441-G1A read-only telemetry, TI SLUUAC9A.
// Commission cell parameters separately before enabling trusted SOC.
constexpr uint8_t GAUGE_ADDRESS=0x55;
constexpr bool CELL_CONFIG_VERIFIED=false;
struct Gauge {
 uint16_t soc=0,mv=0,maRaw=0,remaining=0,full=0,flags=0;
 bool valid=false;
 uint8_t index=0;
 bool ok=true;
 uint32_t due=0;
 bool readWord(uint8_t reg,uint16_t &out){
  Wire.beginTransmission(GAUGE_ADDRESS);Wire.write(reg);
  if(Wire.endTransmission(false)!=0)return false;
  if(Wire.requestFrom(GAUGE_ADDRESS,(uint8_t)2)!=2)return false;
  uint8_t lo=Wire.read(),hi=Wire.read();out=lo|((uint16_t)hi<<8);return true;
 }
 // One I2C register per slot; caller only invokes after ECG packet.
 bool poll(uint32_t now){
  if((int32_t)(now-due)<0)return false;
  due=now+160;
  const uint8_t regs[]={0x1c,0x04,0x10,0x0c,0x0e,0x06};
  uint16_t *fields[]={&soc,&mv,&maRaw,&remaining,&full,&flags};
  bool result=readWord(regs[index],*fields[index]);ok=ok&&result;
  if(++index<6)return false;
  index=0;valid=ok && soc<=100 && mv>=2000 && mv<=4600;ok=true;return true;
 }
 bool trusted() const {
  return valid && CELL_CONFIG_VERIFIED && (flags&0x0008) && !(flags&0x0030) && full>0 && remaining<=full;
 }
};
