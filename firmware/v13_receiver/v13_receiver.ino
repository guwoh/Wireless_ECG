#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include "../v13_common/frame.h"
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
// Arduino ESP32 core 2.x. Set matching channel and authorized TX MAC before bench use.
struct Packet{uint16_t n;uint8_t data[250];};
QueueHandle_t q;
void receive(const uint8_t*mac,const uint8_t*d,int n){
 if(n<18||n>250||d[0]!='W'||d[1]!='E')return;
 Packet p{};p.n=n;memcpy(p.data,d,n);xQueueSend(q,&p,0);
}
void setup(){Serial.begin(460800);q=xQueueCreate(32,sizeof(Packet));WiFi.mode(WIFI_STA);esp_wifi_set_channel(1,WIFI_SECOND_CHAN_NONE);if(q&&esp_now_init()==ESP_OK)esp_now_register_recv_cb(receive);}
void loop(){Packet p;if(q&&xQueueReceive(q,&p,pdMS_TO_TICKS(20))==pdTRUE)Serial.write(p.data,p.n);}
