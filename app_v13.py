import asyncio,csv,queue,threading,time,math
import tkinter as tk
from tkinter import ttk,filedialog
from collections import deque
from protocol_v13 import *
class Studio:
 def __init__(self,root):
  self.root=root;root.title("Wireless ECG V1.3 — bench / demo");root.geometry("1000x720")
  self.q=queue.Queue(4096);self.stop=threading.Event();self.worker=None;self.demo=False;self.seq=0;self.last=None;self.gaps=0;self.bad=0;self.file=None
  self.series=[deque(maxlen=2500) for _ in range(4)]
  bar=ttk.Frame(root);bar.pack(fill="x")
  self.port=tk.StringVar(value="/dev/ttyUSB0");ttk.Entry(bar,textvariable=self.port,width=18).pack(side="left")
  for name,fn in [("Serial",lambda:self.start("serial")),("BLE",lambda:self.start("ble")),("Demo",lambda:self.start("demo")),("Stop",self.disconnect),("CSV",self.record)]:ttk.Button(bar,text=name,command=fn).pack(side="left")
  self.status=tk.StringVar(value="Disconnected");self.motion=tk.StringVar();self.power=tk.StringVar()
  for v in [self.status,self.motion,self.power]:ttk.Label(root,textvariable=v).pack(fill="x")
  self.canvas=tk.Canvas(root,bg="#15202b");self.canvas.pack(fill="both",expand=True)
  root.protocol("WM_DELETE_WINDOW",self.close);root.after(40,self.tick)
 def start(self,mode):
  if self.worker and self.worker.is_alive():return
  self.disconnect();self.stop=threading.Event();self.last=None;self.gaps=self.bad=self.seq=0
  for s in self.series:s.clear()
  while not self.q.empty():self.q.get_nowait()
  self.status.set(mode+" — source unverified")
  if mode=="demo":self.demo=True;self.next=time.monotonic();return
  port=self.port.get()
  def work():
   try:
    if mode=="serial":
     import serial
     parser=Stream()
     with serial.Serial(port,460800,timeout=.1) as ser:
      while not self.stop.is_set():
       for f in parser.feed(ser.read(4096)):self.post(f)
    else:asyncio.run(self.ble())
   except Exception as e:self.post(str(e))
  self.worker=threading.Thread(target=work,daemon=True);self.worker.start()
 def post(self,x):
  try:self.q.put_nowait(x)
  except queue.Full:pass
 async def ble(self):
  from bleak import BleakScanner,BleakClient
  d=await BleakScanner.find_device_by_filter(lambda d,a:SERVICE in a.service_uuids or d.name=="Wireless-ECG-V13",timeout=10)
  if not d:raise RuntimeError("V1.3 BLE not found")
  async with BleakClient(d) as c:
   await c.start_notify(CHAR,lambda _,v:self.post(bytes(v)))
   while c.is_connected and not self.stop.is_set():await asyncio.sleep(.1)
 def disconnect(self):
  self.stop.set();self.demo=False
  if self.file:self.file.close();self.file=None
  self.status.set("Disconnected")
 def record(self):
  if self.file:self.file.close();self.file=None;return
  p=filedialog.asksaveasfilename(defaultextension=".csv")
  if p:
   self.file=open(p,"w",newline="");self.writer=csv.writer(self.file);self.writer.writerow(["host_s","kind","flags","seq","device_us","values"])
 def ingest(self,f):
  try:k,flags,s,t,rows=decode(f)
  except ValueError:self.bad+=1;return
  if k==1:
   if self.last is not None:
    gap=(s-self.last)&0xffffffff
    if gap>0x7fffffff:self.bad+=1;return
    self.gaps+=gap
    for a in self.series:a.extend([float("nan")]*min(gap,2500))
   self.last=(s+len(rows))&0xffffffff
   for r in rows:
    for a,v in zip(self.series,r):a.append(v)
  elif k==2:self.motion.set("IMU raw: "+str(rows[-1]))
  else:
   soc,mv,ma,rem,full,gf,st=rows[-1];self.power.set(f"Battery: {mv} mV | {ma} mA | SOC "+(str(soc)+"%" if st&1 and st&4 else "unverified"))
  if self.file:
   for i,r in enumerate(rows):self.writer.writerow([time.time(),k,flags,(s+i if k==1 else s)&0xffffffff,t,repr(r)])
  self.status.set(f"{'SYNTHETIC' if flags&2 else 'BENCH unverified'} | missing ECG {self.gaps} | invalid {self.bad}")
 def tick(self):
  if self.demo:
   for _ in range(20):
    if self.next>time.monotonic():break
    rows=[]
    for i in range(10):
     t=(self.seq+i)%500/500;q=int(400000*math.exp(-((t-.32)/.018)**2));n=int(10000*math.sin(314.159*t));rows.append((q+n,q//2+n,q,q//2))
    self.ingest(encode(1,self.seq,self.seq*2000,rows,2));self.seq+=10;self.next+=.02
    if self.seq%500==0:self.ingest(encode(3,self.seq,self.seq*2000,[(90,3900,-150,900,1000,8,7)],2))
    self.ingest(encode(2,self.seq,self.seq*2000,[(0,0,1000,0,0,0,0,0,0)],2))
  for _ in range(500):
   try:x=self.q.get_nowait()
   except queue.Empty:break
   if isinstance(x,str):self.status.set(x)
   elif not self.stop.is_set():self.ingest(x)
  c=self.canvas;c.delete("all");w=max(100,c.winfo_width());h=max(100,c.winfo_height())/4
  for j,a in enumerate(self.series):
   c.create_text(8,j*h+12,anchor="w",fill="white",text=["Lead I RAW","Head RAW","Lead I filtered","Head filtered"][j])
   vals=list(a);scale=max([1]+[abs(v) for v in vals if math.isfinite(v)]);pts=[]
   for i,v in enumerate(vals):
    if not math.isfinite(v):
     if len(pts)>=4:c.create_line(*pts,fill="#70d6bc")
     pts=[];continue
    pts.extend((i*w/max(1,len(vals)-1),j*h+h*.55-v/scale*h*.38))
   if len(pts)>=4:c.create_line(*pts,fill="#70d6bc")
  self.root.after(40,self.tick)
 def close(self):self.disconnect();self.root.destroy()
if __name__=="__main__":
 r=tk.Tk();a=Studio(r);r.mainloop()
