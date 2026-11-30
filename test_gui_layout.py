"""Real-display geometry regression; run explicitly: python3 test_gui_layout.py."""
import tkinter as tk
from app import App
def check(app, root):
    root.update_idletasks();root.update();app.draw()
    c=app.c;w,h=c.winfo_width(),int(float(c.cget("scrollregion").split()[-1]))
    tags=("title","meta","legend","ytick","xtick")
    items=[i for tag in tags for i in c.find_withtag(tag)]
    assert len(items)==32,(w,h,len(items))
    boxes=[(i,c.bbox(i)) for i in items]
    for i,(x0,y0,x1,y1) in boxes:
        assert 0<=x0<x1<=w and 0<=y0<y1<=h,(w,h,i,(x0,y0,x1,y1),c.itemcget(i,"text"))
    for j,(i,a) in enumerate(boxes):
        for k,b in boxes[j+1:]:
            assert not (min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])),(w,h,c.itemcget(i,"text"),c.itemcget(k,"text"))
    print(f"PASS {w}x{h}: {len(items)} labels, bounds + no overlap")
if __name__=="__main__":
    root=tk.Tk();app=App(root)
    try:
        for _ in range(500):app.synth()
        for scale in (1.0,1.333,1.75):
            root.tk.call("tk","scaling",scale)
            # Tk's existing named fonts may cache metrics, recreate plot fonts.
            from plot_view import SignalPlot
            app.signal_plot=SignalPlot(app.c)
            for size in ("1100x790","1500x900","760x640"):
                root.geometry(size);root.update()
                check(app,root)
        app.auto_scale.set(False);check(app,root)
    finally:app.close()
