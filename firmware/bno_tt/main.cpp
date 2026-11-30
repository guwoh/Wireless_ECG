// SPDX-License-Identifier: GPL-3.0-or-later
// Independent bench firmware; no electrodes or ECG acquisition.
#include <Arduino.h>
#include <SPI.h>
#include <Adafruit_BNO08x.h>
#include "fusion.h"
constexpr int CS=27, INT_PIN=26, RESET_PIN=25, ADC_CS=33;
constexpr uint32_t INTERVAL=10000;
Adafruit_BNO08x bno(RESET_PIN);
ecg::Fusion fusion;
float acc[3],gyro[3];
uint64_t at=0,gt=0;
bool haveA=false,haveG=false;
bool reports(){
    bool a=bno.enableReport(SH2_ACCELEROMETER,INTERVAL);
    bool g=bno.enableReport(SH2_GYROSCOPE_CALIBRATED,INTERVAL);
    bool q=bno.enableReport(SH2_GAME_ROTATION_VECTOR,INTERVAL);
    return a&&g&&q;
}
void setup(){
    Serial.begin(460800);
    pinMode(ADC_CS,OUTPUT);digitalWrite(ADC_CS,HIGH);
    SPI.begin(18,19,23);
    if(!bno.begin_SPI(CS,INT_PIN,&SPI)||!reports()){
        Serial.println("# BNO085 initialization failed");while(true) delay(100);
    }
    Serial.println("# TT quaternion + synchronized acc/gyro; native quaternion separate timestamp");
}
void loop(){
    if(bno.wasReset()){
        fusion.reset();haveA=haveG=false;
        if(!reports()){Serial.println("# report reenable failed");while(true)delay(100);}
    }
    sh2_SensorValue_t v;
    if(!bno.getSensorEvent(&v)){delay(1);return;}
    uint64_t t=v.timestamp;
    switch(v.sensorId){
    case SH2_ACCELEROMETER:
        acc[0]=v.un.accelerometer.x;acc[1]=v.un.accelerometer.y;acc[2]=v.un.accelerometer.z;
        at=t;haveA=true;break;
    case SH2_GYROSCOPE_CALIBRATED:
        gyro[0]=v.un.gyroscope.x;gyro[1]=v.un.gyroscope.y;gyro[2]=v.un.gyroscope.z;
        gt=t;haveG=true;break;
    case SH2_GAME_ROTATION_VECTOR:{
        auto q=v.un.gameRotationVector;
        Serial.printf("native,%llu,%.6f,%.6f,%.6f,%.6f\n",(unsigned long long)t,q.real,q.i,q.j,q.k);break;
    }
    default:break;
    }
    if(haveA&&haveG){
        uint64_t skew=at>gt?at-gt:gt-at;
        if(skew>5000){if(at<gt)haveA=false;else haveG=false;return;}
        haveA=haveG=false;
        if(fusion.feed(acc,gyro,gt)){
            auto q=fusion.quaternion();
            Serial.printf("tt,%llu,%llu,%.6f,%.6f,%.6f,%.6f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f\n",
                (unsigned long long)gt,(unsigned long long)at,q.q0,q.q1,q.q2,q.q3,acc[0],acc[1],acc[2],gyro[0],gyro[1],gyro[2]);
        }else Serial.println("# fusion rejected sample");
    }
}
