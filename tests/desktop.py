# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import tempfile,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from studio import *

def layout(p,check=False):
    for w in p.winfo_children():
        if isinstance(w,tk.Toplevel):continue
        if w.winfo_ismapped():
            if w.winfo_y()+w.winfo_height()>p.winfo_height()+1 or w.winfo_x()+w.winfo_width()>p.winfo_width()+1:
                raise RuntimeError(f'Außerhalb {w} {w.winfo_geometry()} in {p.winfo_geometry()}')
            if isinstance(w,(tk.Button,tk.Checkbutton,tk.Label)) and w.cget('text') and w.winfo_width()<w.winfo_reqwidth()-4:
                print('Kürzung',w.cget('text'),w.winfo_width(),w.winfo_reqwidth())
        elif isinstance(w,(tk.Button,tk.Checkbutton)) and w.cget('text')!='Abbrechen':
            raise RuntimeError('Unsichtbar '+w.cget('text'))
        layout(w)

with tempfile.TemporaryDirectory() as td:
    r=tk.Tk();r.attributes('-alpha',0.0);app=Studio(r,td)
    def err(e):raise e
    app.error=err
    def wait():
        start=time.monotonic()
        while app.job or app.preview_thread or app.pending or app.timercall:
            r.update()
            if time.monotonic()-start>35:raise RuntimeError('Zeitüberschreitung')
            time.sleep(.02)
    app.demo();wait();print(len(app.clips),app.img,app.status.get())
    assert len(app.clips)==2 and app.img is not None
    for sz in ['1000x655','1280x720','1400x850']:
        r.geometry(sz);r.update();layout(r)
        print(sz,'Vorschau',app.pic.winfo_geometry())
        for fn in (app.export_dialog,app.high_dialog):
            fn();w=r.grab_current();w.attributes('-alpha',0.0);r.update()
            layout(w);w.destroy()
    app.seek(.6);app.mark(True);app.seek(4.0);app.mark(False)
    app.title.set('Titel 1');app.volume.set(66);app.light.set(5);app.fade.set(True);app.apply()
    assert app.cur.start==.6 and app.cur.end==4 and app.cur.volume==66
    app.seek(2);app.split();assert len(app.clips)==3 and app.sel==1
    app.duplicate();app.move(1);app.remove();app.back();assert len(app.clips)==4
    app.forward();assert len(app.clips)==3
    app.changezoom(4);assert app.zoom==4
    wait();assert app.img
    assert restore(app.auto.read_text(encoding='utf-8'))==(app.clips,app.opts)
    app.dirty=False;app.open(app.auto,True);wait()
    assert len(app.clips)==3 and app.dirty
    app.dirty=False;app.close()
    print('OK · Testclips, Vorschau, Layout, Markierung, Titel, Ton, Schnitt, Rückgängig, Wiederholen und Wiederherstellung')

