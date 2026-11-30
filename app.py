import asyncio, csv, math, queue, sys, threading, time
from collections import deque
import tkinter as tk
from tkinter import ttk, filedialog
from protocol import CHAR, SERVICE, decode, encode_ecg, encode_imu, encode_power, power_metrics
from ui_theme import apply_theme, BG, PAPER, INK, MUTED, PLOT, ACCENT, WARN, TRACE
from plot_view import SignalPlot

class App:
    def __init__(self, root):
        self.root=root; root.title("Do an 2 | Wireless ECG Studio")
        apply_theme(root);root.geometry("1100x790");root.minsize(760,640)
        self.q=queue.Queue(maxsize=10000); self.stop=threading.Event()
        self.worker=None; self.file=None; self.writer=None
        self.demo=False; self.seq=0; self.last=None; self.gaps=0; self.imu_last=None
        self.imu_gaps=0; self.bad=0
        self.power=None;self.power_at=None;self.power_history=deque(maxlen=3600);self.source='Unknown'
        self.series=[deque(maxlen=2500) for _ in range(2)]+[deque(maxlen=500) for _ in range(6)]
        head=ttk.Frame(root,padding=(18,9,18,4));head.pack(fill="x")
        name=ttk.Frame(head);name.pack(side="left")
        ttk.Label(name,text="Wireless ECG Studio",style="Title.TLabel").pack(anchor="w")
        ttk.Label(name,text="Đồ án 2  /  Research instrumentation",style="Muted.TLabel").pack(anchor="w")
        self.battery_summary=tk.StringVar(value="Battery —")
        ttk.Label(head,textvariable=self.battery_summary,font=("TkDefaultFont",14,"bold")).pack(side="right",anchor="n")
        bar=ttk.Frame(root,padding=(18,5,18,5));bar.pack(fill="x")
        for label,fn in [("Connect BLE",self.start_ble),("Demo",self.start_demo),("Disconnect",self.disconnect),("Record CSV",self.record),("Stop recording",self.finish)]:
            ttk.Button(bar,text=label,command=fn,style="Primary.TButton" if label=="Connect BLE" else "TButton").pack(side="left",padx=(0,6))
        self.status=tk.StringVar(value="Disconnected — bench research only")
        ttk.Label(root,textvariable=self.status,padding=(18,5),font=("TkDefaultFont",10,"bold")).pack(fill="x")
        self.stats=tk.StringVar();ttk.Label(root,textvariable=self.stats,padding=(18,3),style="Muted.TLabel").pack(fill="x")
        self.tabs=ttk.Notebook(root);self.tabs.pack(fill="both",expand=True,padx=18,pady=(6,12));self.tabs.enable_traversal()
        signal=ttk.Frame(self.tabs,style="Paper.TFrame",padding=10);power=ttk.Frame(self.tabs,style="Paper.TFrame",padding=10)
        self.tabs.add(signal,text="Live signals");self.tabs.add(power,text="Power management")
        plotbar=ttk.Frame(signal,style="Paper.TFrame");plotbar.pack(fill="x",pady=(0,8))
        ttk.Label(plotbar,text="ACQUISITION  /  2 ECG channels + 6 motion axes",style="Paper.TLabel",font=("TkDefaultFont",10,"bold")).pack(side="left")
        self.auto_scale=tk.BooleanVar(value=True)
        ttk.Checkbutton(plotbar,text="Auto scale",variable=self.auto_scale,style="Paper.TCheckbutton",command=self.draw).pack(side="right")
        plotframe=ttk.Frame(signal,style="Paper.TFrame");plotframe.pack(fill="both",expand=True)
        self.c=tk.Canvas(plotframe,bg=PLOT,highlightthickness=0)
        scroll=ttk.Scrollbar(plotframe,orient="vertical",command=self.c.yview);scroll.pack(side="right",fill="y")
        self.c.configure(yscrollcommand=scroll.set);self.c.pack(side="left",fill="both",expand=True)
        self.c.bind("<Button-4>",lambda e:self.c.yview_scroll(-3,"units"))
        self.c.bind("<Button-5>",lambda e:self.c.yview_scroll(3,"units"))
        self.c.bind("<MouseWheel>",lambda e:self.c.yview_scroll(-int(e.delta/120)*3,"units"))
        self.signal_plot=SignalPlot(self.c)
        self.power_text=tk.StringVar(value="Battery telemetry unavailable")
        self.power_mode=tk.StringVar(value="Waiting for battery telemetry")
        ttk.Label(power,textvariable=self.power_mode,style="Paper.TLabel",font=("TkDefaultFont",13,"bold")).pack(anchor="w",pady=(0,8))
        body=ttk.Frame(power,style="Paper.TFrame");body.pack(fill="both",expand=True)
        body.columnconfigure(0,weight=1);body.columnconfigure(1,weight=2);body.rowconfigure(0,weight=1)
        left=ttk.Frame(body,style="Paper.TFrame");left.grid(row=0,column=0,sticky="nsew",padx=(0,12))
        right=ttk.Frame(body,style="Paper.TFrame");right.grid(row=0,column=1,sticky="nsew")
        metrics=ttk.Frame(left,style="Paper.TFrame");metrics.pack(fill="x")
        self.metrics={}
        for i,(key,label) in enumerate([("soc","State of charge"),("runtime","Estimated runtime"),("voltage","Battery voltage"),("current","Signed current"),("capacity","Remaining capacity"),("watts","Net discharge power")]):
            box=ttk.Frame(metrics,style="Paper.TFrame",padding=(8,3));box.grid(row=i//2,column=i%2,sticky="nsew")
            metrics.columnconfigure(i%2,weight=1,uniform="metrics")
            ttk.Label(box,text=label,style="MetricLabel.TLabel").pack(anchor="w")
            self.metrics[key]=tk.StringVar(value="—")
            ttk.Label(box,textvariable=self.metrics[key],style="Metric.TLabel").pack(anchor="w")
        self.battery=ttk.Progressbar(left,maximum=100);self.battery.pack(fill="x",pady=5)
        ttk.Label(right,text="STATE OF CHARGE HISTORY  /  %",style="MetricLabel.TLabel").pack(anchor="w",pady=(4,5))
        self.power_plot=tk.Canvas(right,bg=PLOT,highlightthickness=0,height=70);self.power_plot.pack(fill="both",expand=True)
        ttk.Label(power,text="Runtime is an estimate at the present load. Not a hardware protection function.",style="MetricLabel.TLabel").pack(anchor="w",pady=(6,0))
        self.last_power_draw=0
        root.protocol("WM_DELETE_WINDOW",self.close);root.after(40,self.tick)
    def reset(self):
        if self.worker and self.worker.is_alive():
            self.status.set("Disconnect first; wait for BLE worker to exit.");return False
        self.disconnect()
        while not self.q.empty():
            try:self.q.get_nowait()
            except queue.Empty:break
        for s in self.series:s.clear()
        self.last=None;self.imu_last=None;self.gaps=self.imu_gaps=self.bad=0;self.seq=0
        self.power=None;self.power_at=None;self.power_history.clear();self.source='Unknown'
        self.stop=threading.Event();return True
    def start_demo(self):
        if self.reset():
            self.demo=True;self.demo_next=time.monotonic();self.status.set("DEMO — synthetic data")
    def start_ble(self):
        if not self.reset():return
        self.status.set("Scanning for EDABK-ECG...")
        self.worker=threading.Thread(target=lambda:asyncio.run(self.ble()),daemon=True);self.worker.start()
    def post(self,item):
        try:self.q.put_nowait(item)
        except queue.Full:pass
    async def ble(self):
        try:
            from bleak import BleakScanner,BleakClient
            device=await BleakScanner.find_device_by_filter(lambda d,a: SERVICE.lower() in [s.lower() for s in a.service_uuids] or d.name=="EDABK-ECG",timeout=10)
            if not device:raise RuntimeError("Device not found")
            if self.stop.is_set():return
            async with BleakClient(device) as client:
                await client.start_notify(CHAR,lambda _,data:self.post(bytes(data)))
                self.post("BLE connected — raw ADC counts; source mode not verified")
                while client.is_connected and not self.stop.is_set():await asyncio.sleep(.1)
                if client.is_connected:await client.stop_notify(CHAR)
            self.post("BLE disconnected")
        except Exception as exc:self.post("BLE: "+str(exc))
    def disconnect(self):
        self.demo=False;self.stop.set();self.finish();self.power=None;self.power_at=None;self.source="Disconnected";self.status.set("Disconnected")
    def record(self):
        if self.file:return
        name=filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV","*.csv")])
        if not name:return
        self.file=open(name,"w",newline="");self.writer=csv.writer(self.file)
        self.writer.writerow(["host_unix_s","kind","sample_index","ecg1_counts","ecg2_counts","ax","ay","az","gx","gy","gz","flags","soc_raw_pct","battery_mv","battery_ma","remaining_mah","full_mah","gauge_flags","power_status","source"])
    def finish(self):
        if self.file:self.file.close()
        self.file=None;self.writer=None
    def ingest(self,data):
        try:kind,seq,values=decode(data)
        except ValueError:self.bad+=1;return
        now=time.time()
        if kind==1:
            if self.last is not None:
                missing=(seq-self.last)&0xffffffff
                if missing>0x7fffffff:self.bad+=1;return
                self.gaps+=missing
                for _ in range(min(missing,2500)):
                    self.series[0].append(float("nan"));self.series[1].append(float("nan"))
            self.last=(seq+5)&0xffffffff
            for i,(a,b) in enumerate(values):
                self.series[0].append(a);self.series[1].append(b)
                if self.writer:self.writer.writerow([now,"ecg",(seq+i)&0xffffffff,a,b]+[""]*14+[self.source])
        elif kind==3:
            self.power=power_metrics(values);self.power_at=time.monotonic()
            self.source="Synthetic" if values[-1]&2 else "Bench mode (unverified)"
            if self.power and self.power["soc"] is not None:
                self.power_history.append((self.power_at,self.power["soc"]))
            if self.writer:self.writer.writerow([now,"power",seq]+[""]*9+list(values)+[self.source])
        else:
            flags=values[6]
            self.source="Synthetic" if flags&2 else "Bench mode (unverified)"
            if self.imu_last is not None:
                delta=(seq-self.imu_last)&0xffffffff
                if delta>0x7fffffff:self.bad+=1;return
                self.imu_gaps+=max(0,delta//5-1)
            self.imu_last=seq
            for i,v in enumerate(values[:6]):self.series[i+2].append(v if flags&1 else float("nan"))
            if self.writer:self.writer.writerow([now,"imu",seq,"","",*values]+[""]*7+[self.source])
    def synth(self):
        n=self.seq
        if n%500==0:
            soc=max(0,100-n//30000)
            self.ingest(encode_power(n,soc,3300+9*soc,-80,5*soc,500,8,7))
        def ecg(i,scale):
            t=(i%500)/500
            return int(1900+scale*(math.exp(-((t-.32)/.018)**2)+.12*math.exp(-((t-.16)/.04)**2)+.24*math.exp(-((t-.56)/.07)**2)))
        self.ingest(encode_ecg(n,[(ecg(n+i,1100),ecg(n+i,700)) for i in range(5)]))
        t=n/500;self.ingest(encode_imu(n+4,[int(500*math.sin(t)),int(800*math.cos(t)),16384,0,0,int(400*math.sin(t))],3));self.seq+=5
    def tick(self):
        if self.demo:
            now=time.monotonic()
            for _ in range(30):
                if self.demo_next>now:break
                self.synth();self.demo_next+=.01
        for _ in range(2000):
            try:item=self.q.get_nowait()
            except queue.Empty:break
            if isinstance(item,str):
                self.status.set(item)
                if item=="BLE disconnected" or item.startswith("BLE:"):
                    self.power=None;self.power_at=None;self.finish()
            elif not self.stop.is_set():self.ingest(item)
        self.stats.set(f"ECG missing: {self.gaps} | IMU missing (estimate): {self.imu_gaps} | Invalid: {self.bad} | {'REC' if self.file else 'Not recording'} | 5 s nominal")
        if self.tabs.index("current")==0:self.draw()
        now=time.monotonic()
        if now-self.last_power_draw>=.5:
            self.draw_power();self.last_power_draw=now
        self.root.after(40,self.tick)
    def draw_power(self):
        p=self.power
        if p is None or self.power_at is None or time.monotonic()-self.power_at>4:
            self.power_text.set("Battery unavailable / stale — no current estimate");self.battery["value"]=0
            self.power_mode.set("Battery unavailable / stale")
            self.battery_summary.set("Battery —")
            for v in self.metrics.values():v.set("—")
        else:
            soc=p["soc"];hours=p["hours"]
            mode="SIMULATED" if p["synthetic"] else "Gauge readings"
            warning="CRITICAL" if soc is not None and soc<=10 else ("LOW" if soc is not None and soc<=20 else "")
            cap=f"{soc}% | {p['remaining']} / {p['full']} mAh" if soc is not None else "Unconfigured cell — SOC hidden"
            runtime=f"{hours:.2f} h (at present load)" if hours is not None else "Unavailable"
            self.power_text.set(f"{mode}    {warning}\\nSOC: {cap}\\nVoltage: {p['voltage']:.3f} V    Signed current: {p['current']} mA\\nNet discharge power: {p['power']:.1f} mW\\nRuntime estimate: {runtime}".replace("\\n","\n"))
            self.battery["value"]=soc or 0
            self.power_mode.set(mode+"  /  "+(warning or ("Cell configuration unverified" if soc is None else ("Charging" if p["current"]>0 else "Discharging" if p["current"]<0 else "Idle"))))
            self.battery_summary.set(("Demo · " if p["synthetic"] else "")+(f"Battery {soc}%" if soc is not None else "Battery unverified"))
            for key,val in {"soc":f"{soc}%" if soc is not None else "—","runtime":f"{hours:.2f} h" if hours is not None else "—","voltage":f"{p['voltage']:.3f} V","current":f"{p['current']:+d} mA","capacity":f"{p['remaining']} mAh" if soc is not None else "—","watts":f"{p['power']:.1f} mW"}.items():self.metrics[key].set(val)
        if self.tabs.index("current")!=1:return
        c=self.power_plot;c.delete("all");w=max(100,c.winfo_width());h=max(100,c.winfo_height())
        for val in (0,20,50,100):
            y=10+(h-30)*(1-val/100);c.create_line(40,y,w-10,y,fill="#334155");c.create_text(20,y,text=str(val),fill="#cbd5e1")
        hist=list(self.power_history)
        if len(hist)>1:
            end=hist[-1][0];span=max(60,end-hist[0][0]);pts=[]
            for t,v in hist:pts.extend([40+(w-50)*(1-(end-t)/span),10+(h-30)*(1-v/100)])
            c.create_line(*pts,fill=TRACE[0],width=2)
    def draw(self):
        self.signal_plot.draw(self.series,self.auto_scale.get())
    def close(self):
        self.disconnect();self.root.destroy()
if __name__=="__main__":
    root=tk.Tk();app=App(root)
    if "--demo" in sys.argv:app.start_demo()
    root.mainloop()
