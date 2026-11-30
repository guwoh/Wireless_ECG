// SPDX-License-Identifier: GPL-3.0-or-later
#include "fusion.h"
#include <cassert>
#include <cstdio>
int main(){
 ecg::Fusion f;float a[]={0,0,9.80665f},g[]={0,0,0};
 assert(f.feed(a,g,10000));
 for(unsigned i=2;i<=100;++i)assert(f.feed(a,g,i*10000));
 auto q=f.quaternion();assert(std::fabs(q.q0-1)<.001);
 assert(!f.feed(a,g,1000000));
 g[2]=1.57079632679f;
 for(unsigned i=101;i<=200;++i)assert(f.feed(a,g,i*10000));
 q=f.quaternion();assert(std::fabs(std::fabs(q.q3)-.7071f)<.025f);
 assert(!f.feed(a,g,2100000));
 g[2]=0;assert(f.feed(a,g,2110000));
 q=f.quaternion();assert(std::fabs(q.q0-1)<.001);
 a[0]=NAN;assert(!f.feed(a,g,2120000));
 puts("PASS stationary, yaw rotation, duplicate timestamp, gap reset, NaN");
}
