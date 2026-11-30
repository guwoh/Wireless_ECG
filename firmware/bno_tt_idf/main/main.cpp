// SPDX-License-Identifier: GPL-3.0-or-later
// ESP-IDF native bench firmware. No human electrodes or ECG acquisition.
#include <cstdio>
#include <cstdint>
#include <cstring>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
extern "C" {
#include "sh2.h"
#include "sh2_hal.h"
#include "sh2_SensorValue.h"
}
#include "fusion.h"
namespace {
constexpr gpio_num_t CS=GPIO_NUM_27, INT=GPIO_NUM_26, RST=GPIO_NUM_25, ADC_CS=GPIO_NUM_33;
constexpr uint32_t INTERVAL_US=10000;
spi_device_handle_t dev=nullptr;
constexpr const char* TAG="bno_tt";
uint8_t zeros[SH2_HAL_MAX_TRANSFER_IN]={};
uint8_t header[4]={};
unsigned pending=0;
int64_t pending_since=0;
uint32_t packet_time=0, io_errors=0;
bool reset_seen=false, configured=false;
ecg::Fusion fusion;
float acc[3]={},gyro[3]={};
uint64_t at=0,gt=0;
bool have_a=false,have_g=false;
uint32_t rejected=0, pairs=0;
int64_t last_report=0;

bool xfer(const uint8_t* tx,uint8_t* rx,unsigned n){
    spi_transaction_t t={};
    t.length=n*8;
    t.tx_buffer=tx;
    t.rx_buffer=rx;
    const esp_err_t r=spi_device_polling_transmit(dev,&t);
    if(r!=ESP_OK){++io_errors;return false;}
    return true;
}
int hal_open(sh2_Hal_t*){
    pending=0;
    gpio_set_level(RST,0);vTaskDelay(pdMS_TO_TICKS(10));
    gpio_set_level(RST,1);vTaskDelay(pdMS_TO_TICKS(10));
    return 0;
}
void hal_close(sh2_Hal_t*){pending=0;gpio_set_level(RST,0);}
uint32_t hal_time(sh2_Hal_t*){return static_cast<uint32_t>(esp_timer_get_time());}
int hal_read(sh2_Hal_t*,uint8_t* buf,unsigned capacity,uint32_t* stamp){
    if(pending && esp_timer_get_time()-pending_since>100000){
        pending=0;++io_errors;
    }
    if(gpio_get_level(INT))return 0;
    if(!pending){
        packet_time=hal_time(nullptr); // polling timestamp, not hardware ISR capture
        if(!xfer(zeros,header,4))return 0;
        unsigned n=(unsigned(header[0])|(unsigned(header[1])<<8))&0x7fff;
        if(n<4 || n>capacity || n>sizeof(zeros)){++io_errors;return 0;}
        pending=n;pending_since=esp_timer_get_time();
    }
    // BNO08x SPI uses a second CS transaction to read the full packet, including header.
    if(gpio_get_level(INT))return 0;
    unsigned n=pending;pending=0;
    if(!xfer(zeros,buf,n))return 0;
    if(std::memcmp(header,buf,4)!=0){++io_errors;return 0;}
    *stamp=packet_time;
    return static_cast<int>(n);
}
int hal_write(sh2_Hal_t*,uint8_t* buf,unsigned len){
    if(pending || gpio_get_level(INT))return 0;
    return xfer(buf,nullptr,len)?static_cast<int>(len):0;
}
sh2_Hal_t hal={hal_open,hal_close,hal_read,hal_write,hal_time};

void clear_fusion(){fusion.reset();have_a=have_g=false;at=gt=0;}
void async_event(void*,sh2_AsyncEvent_t* event){
    if(event->eventId==SH2_RESET){reset_seen=true;configured=false;clear_fusion();}
}
void sensor_event(void*,sh2_SensorEvent_t* event){
    if(!configured)return;
    sh2_SensorValue_t v={};
    if(sh2_decodeSensorEvent(&v,event)!=0){++rejected;return;}
    last_report=esp_timer_get_time();
    uint64_t ts=v.timestamp;
    switch(v.sensorId){
    case SH2_ACCELEROMETER:
        if(have_a && ts<=at){++rejected;return;}
        acc[0]=v.un.accelerometer.x;acc[1]=v.un.accelerometer.y;acc[2]=v.un.accelerometer.z;
        at=ts;have_a=true;break;
    case SH2_GYROSCOPE_CALIBRATED:
        if(have_g && ts<=gt){++rejected;return;}
        gyro[0]=v.un.gyroscope.x;gyro[1]=v.un.gyroscope.y;gyro[2]=v.un.gyroscope.z;
        gt=ts;have_g=true;break;
    case SH2_GAME_ROTATION_VECTOR:{
        auto q=v.un.gameRotationVector;
        printf("native,%llu,%.6f,%.6f,%.6f,%.6f\n",(unsigned long long)ts,q.real,q.i,q.j,q.k);
        break;}
    default:return;
    }
    if(have_a&&have_g){
        uint64_t skew=at>gt?at-gt:gt-at;
        if(skew>5000){if(at<gt)have_a=false;else have_g=false;++rejected;return;}
        have_a=have_g=false;
        if(fusion.feed(acc,gyro,gt)){
            auto q=fusion.quaternion();++pairs;
            printf("tt,%llu,%llu,%.6f,%.6f,%.6f,%.6f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f\n",
                (unsigned long long)gt,(unsigned long long)at,q.q0,q.q1,q.q2,q.q3,acc[0],acc[1],acc[2],gyro[0],gyro[1],gyro[2]);
        }else ++rejected;
    }
}
bool configure_reports(){
    sh2_SensorConfig_t c={};c.reportInterval_us=INTERVAL_US;
    return sh2_setSensorConfig(SH2_ACCELEROMETER,&c)==0
       && sh2_setSensorConfig(SH2_GYROSCOPE_CALIBRATED,&c)==0
       && sh2_setSensorConfig(SH2_GAME_ROTATION_VECTOR,&c)==0;
}
void init_bus(){
    gpio_config_t out={};
    out.pin_bit_mask=(1ULL<<RST)|(1ULL<<ADC_CS);
    out.mode=GPIO_MODE_OUTPUT;ESP_ERROR_CHECK(gpio_config(&out));
    ESP_ERROR_CHECK(gpio_set_level(ADC_CS,1));ESP_ERROR_CHECK(gpio_set_level(RST,1));
    gpio_config_t in={};in.pin_bit_mask=1ULL<<INT;in.mode=GPIO_MODE_INPUT;in.pull_up_en=GPIO_PULLUP_ENABLE;
    ESP_ERROR_CHECK(gpio_config(&in));
    spi_bus_config_t bus={};bus.mosi_io_num=23;bus.miso_io_num=19;bus.sclk_io_num=18;bus.quadwp_io_num=-1;bus.quadhd_io_num=-1;
    bus.max_transfer_sz=SH2_HAL_MAX_TRANSFER_IN;
    ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST,&bus,SPI_DMA_CH_AUTO));
    spi_device_interface_config_t cfg={};cfg.clock_speed_hz=2000000;cfg.mode=3;cfg.spics_io_num=CS;cfg.queue_size=1;
    ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST,&cfg,&dev));
}
}
extern "C" void app_main(){
    init_bus();
    ESP_LOGI(TAG,"SPI bench, stationary startup; no ECG");
    int rc=sh2_open(&hal,async_event,nullptr);
    if(rc!=0){ESP_LOGE(TAG,"SH2 open failed: %d",rc);return;}
    rc=sh2_setSensorCallback(sensor_event,nullptr);
    if(rc!=0){ESP_LOGE(TAG,"sensor callback failed: %d",rc);sh2_close();return;}
    reset_seen=false;
    configured=configure_reports();
    if(!configured){ESP_LOGE(TAG,"report configuration failed");sh2_close();return;}
    int64_t next=esp_timer_get_time()+1000000;
    last_report=esp_timer_get_time();
    for(;;){
        sh2_service();
        if(reset_seen){
            reset_seen=false;configured=configure_reports();
            if(!configured){ESP_LOGE(TAG,"report reconfiguration failed");sh2_close();return;}
        }
        int64_t now=esp_timer_get_time();
        if(now>=next){
            printf("# pairs=%lu rejected=%lu io_errors=%lu last_report_age_ms=%lld\n",(unsigned long)pairs,(unsigned long)rejected,(unsigned long)io_errors,(long long)((now-last_report)/1000));
            next=now+1000000;
        }
        vTaskDelay(1);
    }
}
