"""V1.3 transport-neutral frames. Little endian; CRC32 over header + payload."""
import struct,zlib
HEADER=struct.Struct("<2sBBIIH")
ECG=struct.Struct("<4i")
IMU=struct.Struct("<9h")
POWER=struct.Struct("<BHhHHHB")
SERVICE="6eec1301-b5a3-4f9c-9100-24dc3a871001"
CHAR="6eec1302-b5a3-4f9c-9100-24dc3a871001"
def encode(kind,seq,tick,rows,flags=0):
    fmt={1:ECG,2:IMU,3:POWER}[kind]
    payload=b"".join(fmt.pack(*r) for r in rows)
    if not payload or len(payload)>232: raise ValueError("payload size")
    body=HEADER.pack(b"WE",kind,flags,seq&0xffffffff,tick&0xffffffff,len(payload))+payload
    return body+struct.pack("<I",zlib.crc32(body))
def decode(data):
    if len(data)<18 or len(data)>250: raise ValueError("frame size")
    magic,kind,flags,seq,tick,n=HEADER.unpack_from(data)
    fmt={1:ECG,2:IMU,3:POWER}.get(kind)
    if magic!=b"WE" or fmt is None or not n or n%fmt.size or len(data)!=18+n: raise ValueError("header")
    if zlib.crc32(data[:-4])!=struct.unpack_from("<I",data,len(data)-4)[0]: raise ValueError("CRC")
    rows=list(fmt.iter_unpack(data[14:-4]))
    if kind==1 and any(not -8388608<=v<=8388607 for r in rows for v in r[:2]): raise ValueError("ADC range")
    return kind,flags,seq,tick,rows
class Stream:
    def __init__(self): self.buf=bytearray()
    def feed(self,data):
        self.buf.extend(data)
        while True:
            i=self.buf.find(b"WE")
            if i<0:
                self.buf[:]=self.buf[-1:] if self.buf.endswith(b"W") else b""
                return
            del self.buf[:i]
            if len(self.buf)<14:return
            n=struct.unpack_from("<H",self.buf,12)[0]
            if not 0<n<=232:
                del self.buf[0];continue
            if len(self.buf)<18+n:return
            frame=bytes(self.buf[:18+n])
            try:decode(frame)
            except ValueError:
                del self.buf[0];continue
            del self.buf[:18+n]
            yield frame
