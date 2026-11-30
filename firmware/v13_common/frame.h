#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
inline void put16(uint8_t*p,uint16_t v){p[0]=v;p[1]=v>>8;}
inline void put32(uint8_t*p,uint32_t v){for(int i=0;i<4;i++)p[i]=v>>(8*i);}
inline uint32_t crc32(const uint8_t*p,size_t n){uint32_t c=~0u;while(n--){c^=*p++;for(int j=0;j<8;j++)c=(c>>1)^((0u-(c&1))&0xedb88320u);}return ~c;}
inline size_t frame(uint8_t*out,uint8_t kind,uint8_t flags,uint32_t seq,uint32_t tick,const uint8_t*p,uint16_t n){if(!n||n>232)return 0;out[0]='W';out[1]='E';out[2]=kind;out[3]=flags;put32(out+4,seq);put32(out+8,tick);put16(out+12,n);memcpy(out+14,p,n);put32(out+14+n,crc32(out,14+n));return 18+n;}
