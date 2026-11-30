import struct
SERVICE = "6eec0001-b5a3-4f9c-9100-24dc3a871001"
CHAR = "6eec0002-b5a3-4f9c-9100-24dc3a871001"
def decode(data):
    if len(data) != 20:
        raise ValueError("expected 20 bytes")
    kind, seq = struct.unpack_from("<BI", data)
    if kind == 1:
        pairs=[]
        for i in range(5,20,3):
            a,b,c=data[i:i+3]
            pairs.append((a|((b&15)<<8), (b>>4)|(c<<4)))
        return kind, seq, pairs
    if kind == 2:
        return kind, seq, struct.unpack_from("<6hB",data,5)
    if kind == 3:
        values=struct.unpack_from("<BHhHHHB",data,5)
        if values[-1]&1 and values[0]>100:
            raise ValueError("invalid SOC")
        return kind, seq, values
    raise ValueError("unknown packet")
def encode_ecg(seq,pairs):
    if len(pairs)!=5: raise ValueError("five pairs required")
    out=bytearray(struct.pack("<BI",1,seq&0xffffffff))
    for a,b in pairs:
        if not (0<=a<=4095 and 0<=b<=4095): raise ValueError("ADC range")
        out.extend((a&255,(a>>8)|((b&15)<<4),b>>4))
    return bytes(out)
def encode_imu(seq,values,flags):
    return struct.pack("<BI6hB2x",2,seq&0xffffffff,*values,flags)

def encode_power(seq,soc,mv,ma,remaining,full,gauge_flags,status):
    return struct.pack("<BIBHhHHHB3x",3,seq&0xffffffff,soc,mv,ma,remaining,full,gauge_flags,status)

def power_metrics(values):
    soc,mv,ma,remaining,full,gauge_flags,status=values
    if not status&1:
        return None
    trusted=bool(status&4)
    return dict(soc=soc if trusted else None, voltage=mv/1000,
                current=ma, remaining=remaining if trusted else None,
                full=full if trusted else None, power=-mv*ma/1000,
                hours=remaining/-ma if trusted and ma < -5 else None,
                synthetic=bool(status&2), trusted=trusted)
