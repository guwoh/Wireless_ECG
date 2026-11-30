// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cmath>
#include <cstdint>
#include "ttimu/detail/InavCore.h"
namespace ecg {
class Fusion {
    ttimu::detail::InavCore core;
    bool initialized=false;
    uint64_t last=0, first=0;
public:
    void reset(){core.reset();initialized=false;last=first=0;}
    bool feed(const float a[3],const float g[3],uint64_t us){
        using namespace ttimu::detail;
        for(int i=0;i<3;++i) if(!std::isfinite(a[i])||!std::isfinite(g[i])) return false;
        fpVector3_t acc={{a[0]*100,a[1]*100,a[2]*100}}, gyro={{g[0],g[1],g[2]}};
        if(initialized && us<=last) return false;
        if(initialized && us-last>50000) {reset();return false;}
        if(!initialized){
            if(!core.alignToAcceleration(acc)) return false;
            initialized=true;first=last=us;return true;
        }
        float dt=float(us-last)*1e-6f;last=us;
        auto n=core.recoveries;
        core.step(gyro,acc,dt,uint32_t((us-first)/1000),false);
        return core.recoveries==n;
    }
    ttimu::detail::fpQuaternion_t quaternion() const {return core.orientation;}
};
}
