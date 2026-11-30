"""Measured, DPI-aware canvas geometry; display-only scaling."""
import math
from tkinter import font as tkfont
from ui_theme import TRACE

def axis_range(series, default, auto):
    if not auto:return default
    values=[v for s in series for v in s if math.isfinite(v)]
    if not values:return default
    lo,hi=min(values),max(values)
    span=max(hi-lo,32)
    center=(hi+lo)/2
    step=10**math.floor(math.log10(span/2))
    lo=math.floor((center-span*.65)/step)*step
    hi=math.ceil((center+span*.65)/step)*step
    return lo,hi

class SignalPlot:
    def __init__(self,canvas):
        self.c=canvas
        self.title_font=tkfont.Font(root=canvas,family="TkDefaultFont",size=10,weight="bold")
        self.axis_font=tkfont.Font(root=canvas,family="TkFixedFont",size=9)
        self.info_font=tkfont.Font(root=canvas,family="TkDefaultFont",size=9)
    def draw(self,series,auto=True):
        c=self.c;c.delete("all")
        w,h=c.winfo_width(),c.winfo_height()
        if w<160 or h<80:return
        # Text measured in actual rendered pixels, not fixed offsets.
        line=self.axis_font.metrics("linespace")
        title_h=max(self.title_font.metrics("linespace"),self.info_font.metrics("linespace"))
        pad=max(5,round(line*.4))
        footer=line+pad*2
        header=title_h*2+pad*2
        margin_bottom=line/2+pad
        min_row=header+margin_bottom+line+max(32,line*2)
        h=max(h,math.ceil(min_row*4+footer+pad))
        c.configure(scrollregion=(0,0,w,h))
        row_h=(h-footer-pad)/4
        left=max(self.axis_font.measure("-32768"),self.axis_font.measure("65536"))+pad*3
        right=w-max(pad*2,self.axis_font.measure("-5s")/2+pad)
        if right-left<60:
            c.create_text(w/2,30,text="Enlarge window to view signals",fill="#E7F0F7",font=self.title_font)
            return
        names=("ECG 1  ·  ADC counts","ECG 2  ·  ADC counts","Accelerometer  ·  raw counts","Gyroscope  ·  raw counts")
        for j,ids in enumerate(((0,),(1,),(2,3,4),(5,6,7))):
            top=pad+j*row_h;bottom=top+row_h
            c.create_text(pad*2,top+pad,text=names[j],anchor="nw",fill="#E7F0F7",font=self.title_font,tags=("title",f"title{j}"))
            meta="500 Hz nominal" if j<2 else "100 Hz nominal"
            meta+= "  /  AUTO" if auto else "  /  FULL"
            c.create_text(right,top+pad+title_h,text=meta,anchor="ne",fill="#BACCDC",font=self.info_font,tags=("meta",f"meta{j}"))
            if j>=2:
                x=pad*2
                for i in range(3):
                    label="XYZ"[i]
                    c.create_text(x,top+pad+title_h,text=label,anchor="nw",fill=TRACE[i],font=self.info_font,tags=("legend",f"legend{j}"))
                    x+=self.info_font.measure(label)+pad*2
            default=(0,4095) if j<2 else (-32768,32767)
            lo,hi=axis_range([series[i] for i in ids],default,auto)
            y0=top+header+line/2
            y1=bottom-margin_bottom
            if y1<=y0:continue
            for k in range(6):
                x=left+(right-left)*k/5
                c.create_line(x,y0,x,y1,fill="#30485B")
            for k in range(3):
                y=y0+(y1-y0)*k/2
                c.create_line(left,y,right,y,fill="#30485B")
                c.create_text(left-pad,y,text=str(round(hi-(hi-lo)*k/2)),anchor="e",fill="#BACCDC",font=self.axis_font,tags=("ytick",f"ytick{j}"))
            c.create_line(pad,bottom,right,bottom,fill="#40596D")
            for i,idx in enumerate(ids):
                vals=series[idx];cap=vals.maxlen;pts=[]
                for k,v in enumerate(vals):
                    if not math.isfinite(v):
                        if len(pts)>=4:c.create_line(*pts,fill=TRACE[i],width=1.4)
                        pts=[];continue
                    pts.extend([left+(right-left)*(cap-len(vals)+k)/(cap-1),y1-(y1-y0)*(v-lo)/(hi-lo)])
                if len(pts)>=4:c.create_line(*pts,fill=TRACE[i],width=1.4)
        for k in range(6):
            x=left+(right-left)*k/5
            c.create_text(x,h-pad,text=f"{k-5}s",anchor="s",fill="#BACCDC",font=self.axis_font,tags=("xtick",))
