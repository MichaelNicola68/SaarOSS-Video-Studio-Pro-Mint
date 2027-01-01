#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-only
from engine import *
import highlights
import tkinter as tk
from tkinter import ttk, filedialog as fd, messagebox as mb
import queue, base64, sys, webbrowser

BG='#0b101a'; PANEL='#151e2f'; IN='#0e1624'; LINE='#2b3a51'; BUTTON='#23314a'
WHITE='#edf4ff'; MUTED='#a6b9d1'; AQUA='#65e4cc'; TEAL='#184640'; BLUE='#81c6ff'
GOLD='#ffcf80'; RED='#ff98a3'; PURPLE='#c8bbff'
FACE='DejaVu Sans'
def font(n=13,b=False):return (FACE,-n,'bold' if b else 'normal')
def box(p,color=PANEL,**kw):return tk.Frame(p,bg=color,**kw)
def label(p,t='',color=WHITE,n=13,b=False,**kw):
    return tk.Label(p,text=t,fg=color,bg=p['bg'],font=font(n,b),anchor='w',**kw)
def btn(p,t,cmd,style='',**kw):
    bg,fg={'go':(AQUA,'#062421'),'hint':(TEAL,AQUA),'warn':('#3b2332',RED),'soft':(IN,MUTED),
           'violet':('#322e50',PURPLE)}.get(style,(BUTTON,WHITE))
    return tk.Button(p,text=t,command=cmd,bg=bg,fg=fg,relief='flat',bd=0,highlightthickness=1,
        highlightcolor=AQUA,highlightbackground=p['bg'],padx=10,pady=7,cursor='hand2',font=font(12,True),
        activebackground='#87f5dd' if style=='go' else '#394c68',activeforeground=fg,disabledforeground='#778398',**kw)
def edit(p,var,width=10):
    return tk.Entry(p,bg=IN,fg=WHITE,insertbackground=AQUA,relief='flat',highlightbackground=LINE,
                    highlightthickness=1,highlightcolor=AQUA,font=font(),textvariable=var,width=width)
def check(p,t,var):
    return tk.Checkbutton(p,text=t,variable=var,bg=p['bg'],fg=WHITE,activebackground=p['bg'],
            activeforeground=AQUA,selectcolor=IN,font=font(12),highlightthickness=0,anchor='w')
def select(p,var,values):
    return ttk.Combobox(p,textvariable=var,values=list(values),state='readonly',font=font(),width=12)
def bar(p,var,lo,hi):
    return tk.Scale(p,variable=var,from_=lo,to=hi,bg=p['bg'],fg=WHITE,troughcolor=LINE,
                  activebackground=WHITE,highlightthickness=0,sliderrelief='flat',sliderlength=14,
                  orient='horizontal',width=10,showvalue=False,bd=0,length=70)
def shorten(text,n=25):
    return text if len(text)<=n else text[:n-8]+'…'+text[-7:]
def dialog(root,title,w,h):
    win=tk.Toplevel(root,bg=BG)
    win.title(APP+'   ·   '+title);win.transient(root)
    win.geometry(f'{w}x{h}+{max(0,root.winfo_rootx()+(root.winfo_width()-w)//2)}+{max(0,root.winfo_rooty()+(root.winfo_height()-h)//2)}')
    win.resizable(False,False)
    win.grab_set()
    win.bind('<Escape>',lambda e:win.destroy())
    return win

class Studio:
    def __init__(self,root,state=None):
        self.r=root
        r=root;r.title(APP+'   ·   Linux Mint   '+VERSION+' Alpha')
        r.configure(bg=BG);r.minsize(1000,655)
        sw,sh=r.winfo_screenwidth(),r.winfo_screenheight()
        r.geometry(f'{max(1000,min(sw-40,1420))}x{max(655,min(sh-95,890))}')
        r.option_add('*Font',font())
        r.option_add('*TCombobox*Listbox.background',IN);r.option_add('*TCombobox*Listbox.foreground',WHITE)
        r.option_add('*TCombobox*Listbox.selectBackground',TEAL)
        st=ttk.Style(r);st.theme_use('clam')
        st.configure('TCombobox',padding=6,arrowsize=14,fieldbackground=IN,background=BUTTON,foreground=WHITE,
                     bordercolor=LINE,arrowcolor=AQUA,lightcolor=LINE,darkcolor=LINE)
        for key,val in [('fieldbackground',IN),('selectbackground',IN),('foreground',WHITE),('selectforeground',WHITE)]:
            st.map('TCombobox',**{key:[('readonly',val)]})
        st.configure('Horizontal.TProgressbar',troughcolor=LINE,background=AQUA,borderwidth=0,thickness=5)
        st.configure('TScrollbar',background=BUTTON,troughcolor=IN,bordercolor=IN,arrowcolor=MUTED,arrowsize=12)
        self.icon=tk.PhotoImage(file=str(ROOT/'icon.png'));r.iconphoto(True,self.icon)
        self.small=self.icon.subsample(6);self.hero=self.icon.subsample(3)
        self.home=Path(state or Path(os.environ.get('XDG_STATE_HOME',Path.home()/'.local/state'))/'saaross-video-studio')
        self.home.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.auto=self.home/'Wiederherstellung.svmint'
        self.clips=[];self.sel=0;self.p=0.;self.zoom=1.;self.undo=[];self.redo=[]
        self.opts=[next(iter(SIZES)),RATE[0],TYPES[0],QUALITY[1],HW[0]]
        self.path=None;self.dirty=False;self.job=None;self.player=None;self.still_id=0
        self.pending=None;self.img=None;self.locked=False;self.preview_thread=False
        self.done=queue.Queue();self.events=[];self.timercall=None
        self.temp=tempfile.TemporaryDirectory(prefix='saaross-video-')
        self.temps=Path(self.temp.name)
        self.status=tk.StringVar(value='Bereit   ·   Videos importieren oder mit zwei Testclips starten.')
        self.start,self.end,self.title=[tk.StringVar() for _ in range(3)]
        self.volume=tk.IntVar(value=100);self.light=tk.IntVar(value=0);self.fade=tk.BooleanVar()
        self.make()
        for key,fn in [('<Control-z>',self.back),('<Control-y>',self.forward),('<Control-s>',self.save),
                       ('<Control-o>',self.open),('<Control-i>',self.add),('<Control-e>',self.export_dialog),
                       ('<F1>',self.help),('<Delete>',self.remove),('<space>',self.play),
                       ('<Key-i>',lambda:self.mark(True)),('<Key-o>',lambda:self.mark(False)),
                       ('<Key-s>',self.split),('<Left>',lambda:self.seek(self.p-1/max(1,self.cur.media.fps)) if self.cur else None),
                       ('<Right>',lambda:self.seek(self.p+1/max(1,self.cur.media.fps)) if self.cur else None)]:
            r.bind(key,lambda e,f=fn:self.hot(e,f))
        r.protocol('WM_DELETE_WINDOW',self.close)
        r.report_callback_exception=lambda t,v,tb:self.error(v)
        r.after(65,self.poll)
        self.redraw()
    @property
    def cur(self):return self.clips[self.sel] if self.clips else None
    def error(self,err):
        self.status.set('Vorgang angehalten.')
        mb.showerror(APP,str(err)[:1100] or 'Unerwarteter Fehler.',parent=self.r.grab_current() or self.r)
    def hot(self,e,fn):
        if self.job or self.r.grab_current() or isinstance(e.widget,(tk.Entry,tk.Text,ttk.Combobox)):return
        fn();return 'break'
    def make(self):
        r=self.r
        head=box(r,BG);head.pack(fill='x',padx=15,pady=(10,8))
        label(head,image=self.small).pack(side='left')
        brand=box(head,BG);brand.pack(side='left',padx=10)
        label(brand,APP,WHITE,17,True).pack(anchor='w')
        label(brand,'LINUX MINT    /    '+VERSION+'  ALPHA',AQUA,10,True).pack(anchor='w')
        for title,fn,style in [('MP4 exportieren  ↗',self.export_dialog,'go'),('Highlights',self.high_dialog,'hint'),
                               ('Speichern',self.save,''),('Öffnen',self.open,''),('Neu',self.new,''),('Hilfe',self.help,'soft')]:
            btn(head,title,fn,style).pack(side='right',padx=3)
        self.fname=label(head,'Unbenannt',MUTED,12);self.fname.pack(expand=True,fill='x',padx=15)
        foot=box(r,BG);foot.pack(side='bottom',fill='x',padx=14,pady=4)
        self.prog=ttk.Progressbar(foot,maximum=1,length=118)
        self.stopbtn=btn(foot,'Abbrechen',self.cancel,'warn')
        label(foot,'SaarOSS.de   ·   Michael Nicola',MUTED,11).pack(side='right')
        label(foot,textvariable=self.status,color=BLUE,n=12).pack(side='left',fill='x',expand=True)
        tl=box(r);tl.pack(side='bottom',fill='x',padx=10,pady=(7,0))
        tools=box(tl);tools.pack(fill='x',padx=9,pady=(6,4))
        label(tools,'Timeline',WHITE,14,True).pack(side='left',padx=(3,14))
        for t,fn,s in [('↶',self.back,''),('↷',self.forward,''),('Teilen  S',self.split,'hint'),('←',lambda:self.move(-1),''),
                       ('→',lambda:self.move(1),''),('Kopie',self.duplicate,''),('Entfernen',self.remove,'warn'),
                       ('Filmvorschau',self.preview,'violet')]:
            btn(tools,t,fn,s).pack(side='left',padx=2)
        self.length=label(tools,'00:00',AQUA,13,True);self.length.pack(side='right',padx=9)
        for tx,f in [('+',1.5),('−',1/1.5)]:btn(tools,tx,lambda k=f:self.changezoom(k),'soft').pack(side='right',padx=1)
        self.line=tk.Canvas(tl,bg=IN,height=102,highlightthickness=0,width=50)
        self.line.pack(fill='x',padx=10)
        sc=ttk.Scrollbar(tl,orient='horizontal',command=self.line.xview)
        sc.pack(fill='x',padx=10,pady=(0,5));self.line.configure(xscrollcommand=sc.set)
        self.line.bind('<Configure>',lambda e:self.drawline())
        for ev in ('<Button-1>','<B1-Motion>'):self.line.bind(ev,self.lineclick)
        self.line.bind('<Control-Button-4>',lambda e:self.changezoom(1.5))
        self.line.bind('<Control-Button-5>',lambda e:self.changezoom(1/1.5))
        body=box(r,BG);body.pack(expand=True,fill='both',padx=10)
        body.columnconfigure(1,weight=1);body.rowconfigure(0,weight=1)
        left=box(body,width=218);left.grid(row=0,column=0,sticky='nsew');left.pack_propagate(False)
        side=box(body,width=236);side.grid(row=0,column=2,sticky='nsew');side.pack_propagate(False)
        center=box(body);center.grid(row=0,column=1,sticky='nsew',padx=7)
        self.lefttitle=label(left,'Ausschnitte',WHITE,14,True);self.lefttitle.pack(anchor='w',padx=13,pady=(12,8))
        btn(left,'＋  Videos importieren',self.add,'go').pack(fill='x',padx=10)
        btn(left,'Testclips hinzufügen',self.demo).pack(fill='x',padx=10,pady=(4,9))
        btn(left,'Mint-Selbsttest',self.diagnostic,'hint').pack(side='bottom',fill='x',padx=10,pady=(0,9))
        btn(left,'Kapitel als Text …',self.chapter_dialog,'soft').pack(side='bottom',fill='x',padx=10,pady=9)
        self.lb=tk.Listbox(left,font=font(12),relief='flat',bg=IN,fg=WHITE,selectbackground=TEAL,
                            selectforeground=AQUA,activestyle='none',bd=0,highlightthickness=0,exportselection=False)
        self.lb.pack(fill='both',expand=True,padx=10)
        self.lb.bind('<<ListboxSelect>>',self.selectrow)
        h=box(center);h.pack(fill='x',padx=10,pady=8)
        label(h,'Clipvorschau',WHITE,14,True).pack(side='left')
        self.meta=label(h,'',MUTED,11);self.meta.pack(side='right')
        self.pic=tk.Canvas(center,bg='#080e18',width=100,height=100,highlightthickness=0)
        self.pic.pack(expand=True,fill='both',padx=9)
        self.pic.bind('<Configure>',lambda e:self.loadpic())
        self.pic.bind('<Button-1>',lambda e:self.play() if self.cur else self.add())
        self.track=tk.Canvas(center,bg=PANEL,height=23,highlightthickness=0,width=100)
        self.track.pack(fill='x',padx=12)
        for ev in ('<Button-1>','<B1-Motion>'):self.track.bind(ev,self.slide)
        self.track.bind('<Configure>',lambda e:self.drawtrack())
        controls=box(center);controls.pack(fill='x',padx=8,pady=(0,7))
        self.time=label(controls,'00:00,000',AQUA,12,True);self.time.pack(side='left')
        self.full=label(controls,'',MUTED,12);self.full.pack(side='right')
        btn(controls,'▶   Clip mit Ton',self.play,'hint').pack()
        label(side,'Ausschnitt',WHITE,14,True).pack(anchor='w',padx=12,pady=(12,5))
        self.fileinfo=label(side,'Kein Clip ausgewählt',MUTED,11);self.fileinfo.pack(fill='x',padx=12,pady=(0,5))
        trim=box(side);trim.pack(fill='x',padx=10)
        for b,t,var in [(True,'Anfang  I',self.start),(False,'Ende  O',self.end)]:
            col=box(trim);col.pack(side='left',fill='x',expand=True,padx=2)
            btn(col,t,lambda k=b:self.mark(k)).pack(fill='x')
            edit(col,var).pack(fill='x',ipady=5,pady=3)
        label(side,'Titel  ·  erste 4 Sekunden',MUTED,12).pack(anchor='w',padx=12,pady=(6,2))
        edit(side,self.title).pack(fill='x',ipady=5,padx=12)
        for text,var,a,b in [('Lautstärke',self.volume,0,200),('Helligkeit',self.light,-50,50)]:
            row=box(side);row.pack(fill='x',padx=12,pady=(7,3))
            label(row,text,MUTED,12).pack(side='left')
            val=label(row,'',AQUA,12);val.pack(side='right')
            var.trace_add('write',lambda *_,x=var,l=val:l.config(text=f'{x.get()} %'))
            k=bar(side,var,a,b);k.config(bg=AQUA);k.pack(fill='x',padx=12)
        check(side,'Bild & Ton ein-/ausblenden',self.fade).pack(fill='x',padx=10,pady=6)
        btn(side,'Änderungen übernehmen',self.apply,'hint').pack(fill='x',padx=10)
        btn(side,'Ganzer Originalclip',self.reset,'soft').pack(fill='x',padx=10,pady=4)


    def save_auto(self):
        if self.clips:
            safe_text(self.auto,project(self.clips,self.opts))
        else:self.auto.unlink(missing_ok=True)
    def change(self,clips,idx=0,keep=None):
        if self.job:return
        if len(clips)>5000:raise Problem('Höchstens 5000 Abschnitte pro Projekt.')
        self.undo=(self.undo+[(self.clips,self.sel)])[-60:];self.redo=[]
        self.replaceall(clips,idx,keep)
    def replaceall(self,clips,idx,keep=None):
        self.clips=list(clips);self.sel=max(0,min(idx,len(clips)-1));self.dirty=True
        self.redraw(keep);self.save_auto()
    def back(self):
        if self.undo and not self.job:
            self.redo.append((self.clips,self.sel));self.replaceall(*self.undo.pop())
    def forward(self):
        if self.redo and not self.job:
            self.undo.append((self.clips,self.sel));self.replaceall(*self.redo.pop())
    def selectrow(self,e):
        if self.lb.curselection() and not self.job:
            idx=self.lb.curselection()[0]
            if idx!=self.sel:self.sel=idx;self.redraw()
    def redraw(self,keep=None):
        self.fname.config(text=shorten(self.path.name if self.path else 'Unbenannt',19)+('  •' if self.dirty else ''))
        self.lefttitle.config(text='Ausschnitte   ·   '+str(len(self.clips)))
        self.lb.delete(0,'end')
        for i,c in enumerate(self.clips):
            self.lb.insert('end',f' {i+1:02d}   {shorten(c.title or Path(c.media.path).stem,14)}   {stamp(c.dur)}')
        c=self.cur
        self.start.set(stamp(c.start,True) if c else '')
        self.end.set(stamp(c.end,True) if c else '')
        self.title.set(c.title if c else '')
        self.volume.set(c.volume if c else 100);self.light.set(c.light if c else 0);self.fade.set(c.fade if c else False)
        if c:
            self.lb.selection_set(self.sel);self.lb.see(self.sel)
            m=c.media
            self.fileinfo.config(text=shorten(Path(m.path).name,29))
            self.meta.config(text=f'{m.w} × {m.h}   ·   {m.fps:.2f} fps   ·   {m.codec.upper()}'+('' if m.audio else '   ·   stumm'))
            self.full.config(text=stamp(m.duration,True))
        else:self.meta.config(text='');self.full.config(text='');self.fileinfo.config(text='Kein Clip ausgewählt')
        self.p=keep if keep is not None else (c.start if c else 0)
        self.drawline();self.drawtrack();self.loadpic()
        if self.cur:self.reveal()
    def slide(self,e):
        if self.cur and not self.job:self.seek(max(0,min(1,(e.x-6)/max(1,self.track.winfo_width()-12)))*self.cur.media.duration)
    def seek(self,t):
        self.p=min(self.cur.media.duration,max(0,t))
        self.drawtrack();self.cursor();self.loadpic()
    def drawtrack(self):
        self.time.config(text=stamp(self.p,True))
        k=self.track;k.delete('all')
        width=max(1,k.winfo_width()-12)
        k.create_line(6,11,width+6,11,fill=LINE,width=5)
        if self.cur:
            c=self.cur;d=c.media.duration
            k.create_line(6+width*c.start/d,11,6+width*c.end/d,11,fill=AQUA,width=5)
            x=6+width*self.p/d
            k.create_oval(x-6,5,x+6,17,fill=WHITE,outline=BG)
    def loadpic(self):
        self.still_id+=1
        if self.timercall:self.r.after_cancel(self.timercall)
        if not self.cur:
            self.pic.delete('all');self.pending=None
            x,y=self.pic.winfo_width()/2,self.pic.winfo_height()/2
            self.pic.create_image(x,y-38,image=self.hero)
            self.pic.create_text(x,y+30,text='Dein erster Schnitt',fill=WHITE,font=font(20,True))
            self.pic.create_text(x,y+59,text='Video öffnen oder Testclips ausprobieren',fill=MUTED,font=font(13))
        else:self.timercall=self.r.after(125,self.requestpic)
    def requestpic(self):
        self.timercall=None
        if not self.cur:return
        w=max(100,self.pic.winfo_width()//2*2);h=max(80,self.pic.winfo_height()//2*2)
        self.pending=(self.still_id,self.cur,self.p,w,h)
        self.nextpic()
    def nextpic(self):
        if self.preview_thread or not self.pending:return
        i,c,p,w,h=self.pending;self.pending=None;self.preview_thread=True
        def worker():
            try:img=still(c,p,w,h)
            except Exception as e:
                if os.environ.get("SAAROSS_QA"):print("Vorschau",repr(e))
                img=None
            self.done.put(('pic',i,img))
        threading.Thread(target=worker,daemon=True).start()
    def changezoom(self,k):
        self.zoom=max(1,min(100,self.zoom*k));self.drawline();self.reveal()
    def reveal(self):
        if not self.cur:return
        x=self.pix*(sum(a.dur for a in self.clips[:self.sel])+min(self.cur.dur,max(0,self.p-self.cur.start)))
        if not self.line.canvasx(0)<=x<=self.line.canvasx(self.line.winfo_width()):
            self.line.xview_moveto(max(0,x-self.line.winfo_width()/3)/self.plotwidth)
    def drawline(self):
        k=self.line;k.delete('all')
        total=sum(c.dur for c in self.clips);self.length.config(text=stamp(total,True))
        self.plotwidth=max(10,(k.winfo_width()-4)*self.zoom)
        self.pix=self.plotwidth/max(total,.01)
        k.configure(scrollregion=(0,0,self.plotwidth+4,100))
        if not self.clips:
            k.create_text(24,49,text='Deine Video- und Tonspur erscheint hier.',fill=MUTED,anchor='w',font=font(13))
            return
        step=next((v for v in (.25,.5,1,2,5,10,15,30,60,120,300,600,1200,3600,7200,18000) if self.pix*v>68),36000)
        for i in range(math.ceil(total/step)):
            x=2+i*step*self.pix
            k.create_text(x+4,12,text=stamp(i*step,step<1),anchor='w',font=font(10),fill=MUTED)
            k.create_line(x,19,x,98,fill=LINE)
        x=2
        for i,c in enumerate(self.clips):
            x2=x+c.dur*self.pix
            k.create_rectangle(x,25,max(x+1,x2-2),64,fill=TEAL if i==self.sel else BUTTON,
                               outline=AQUA if i==self.sel else LINE,width=2 if i==self.sel else 1)
            audio=c.media.audio and c.volume>0
            k.create_rectangle(x,68,max(x+1,x2-2),95,fill='#30294c' if audio else '#192234',outline='')
            if x2-x>26:
                n=int((x2-x-14)/8)
                text=f'{i+1:02d}   '+(c.title or Path(c.media.path).stem)
                k.create_text(x+7,44,text=text[:n],fill=WHITE,anchor='w',font=font(11,True))
                if n>7:k.create_text(x+7,81,text=(f'Ton  {c.volume} %' if audio else 'Stumm')[:n],anchor='w',fill=PURPLE if audio else MUTED,font=font(11))
            x=x2
        self.cursor()
    def cursor(self):
        k=self.line;k.delete('playhead')
        if not self.cur:return
        x=2+(sum(c.dur for c in self.clips[:self.sel])+max(0,min(self.cur.dur,self.p-self.cur.start)))*self.pix
        k.create_line(x,15,x,99,width=2,fill=GOLD,tags='playhead')
        k.create_polygon(x-5,13,x+5,13,x,21,fill=GOLD,tags='playhead')
    def lineclick(self,e):
        if self.job or not self.cur:return
        at=max(0,(self.line.canvasx(e.x)-2)/self.pix)
        for i,c in enumerate(self.clips):
            if at<c.dur or i==len(self.clips)-1:
                p=c.start+min(at,c.dur)
                if i==self.sel:self.seek(p)
                else:self.sel=i;self.redraw(p)
                break
            at-=c.dur
    def mark(self,start):
        if self.cur and not self.job:
            (self.start if start else self.end).set(stamp(self.p,True));self.status.set('Zeit markiert   ·   Mit „Änderungen übernehmen“ in den Schnitt setzen.')
    def patchclip(self,c):
        self.change(self.clips[:self.sel]+[c.validate()]+self.clips[self.sel+1:],self.sel,c.start)
    def apply(self):
        if self.cur and not self.job:
            c=replace(self.cur,start=seconds(self.start.get()),end=min(seconds(self.end.get()),self.cur.media.duration),
                      title=self.title.get().strip(),volume=self.volume.get(),light=self.light.get(),fade=self.fade.get())
            self.patchclip(c);self.status.set('Ausschnitt übernommen.')
    def reset(self):
        if self.cur:self.patchclip(replace(self.cur,start=0,end=self.cur.media.duration))
    def split(self):
        at=self.p
        if self.cur and not self.job and self.accept_edits():
            self.change(self.clips[:self.sel]+self.cur.split(at)+self.clips[self.sel+1:],self.sel+1)
    def move(self,d):
        j=self.sel+d
        if not self.job and 0<=j<len(self.clips):
            clips=self.clips.copy();clips[j],clips[self.sel]=clips[self.sel],clips[j]
            self.change(clips,j)
    def duplicate(self):
        if self.cur:self.change(self.clips[:self.sel+1]+self.clips[self.sel:],self.sel+1)
    def remove(self):
        if self.cur:self.change(self.clips[:self.sel]+self.clips[self.sel+1:],self.sel)
    def startwork(self,title,func,success,cancel=True):
        if self.job:return
        job=Job(lambda f,s:self.done.put(('status',f,s)));self.job=job
        self.status.set(title);self.prog.configure(value=0)
        if cancel:self.stopbtn.pack(side='right',padx=8)
        self.prog.pack(side='right',padx=6)
        self.success=success
        def execute():
            try:self.done.put(('ok',func(job)))
            except Stop:self.done.put(('stop',None))
            except Exception as e:self.done.put(('error',e))
        threading.Thread(target=execute,daemon=True).start()
    def cancel(self):
        if self.job:
            self.status.set('Breche ab …');self.job.cancel()
    def poll(self):
        self.r.after(65,self.poll)
        for _ in range(120):
            try:x=self.done.get_nowait()
            except queue.Empty:break
            if x[0]=='pic':
                self.preview_thread=False
                if x[1]==self.still_id and self.cur:
                    k=self.pic;k.delete('all')
                    if x[2]:
                        self.img=tk.PhotoImage(data=base64.b64encode(x[2]).decode('ascii'))
                        k.create_image(0,0,anchor='nw',image=self.img)
                    else:k.create_text(k.winfo_width()/2,k.winfo_height()/2,text='Vorschaubild nicht verfügbar',fill=GOLD)
                self.nextpic()
            elif x[0]=='status':
                if self.job and not self.job.stop.is_set():
                    self.status.set(f'{x[1]*100:.0f} %   ·   '+x[2]);self.prog.configure(value=x[1])
            else:
                self.job=None;self.stopbtn.pack_forget();self.prog.pack_forget()
                self.status.set('Bereit')
                if x[0]=='ok':self.success(x[1])
                elif x[0]=='stop':self.status.set('Abgebrochen. Die Originale blieben erhalten.')
                else:self.error(x[1])


    def add(self,files=None):
        if self.job:return
        paths=files or fd.askopenfilenames(parent=self.r,title='Videos auswählen',filetypes=[('Videos',' '.join('*'+x for x in sorted(FORMATS))),('Alle Dateien','*')])
        if not paths:return
        def read(job):
            clips=[]
            for i,path in enumerate(paths):
                job.check();job.report(i/len(paths),'Lese '+shorten(Path(path).name,38))
                m=probe(path);clips.append(Clip(m,0,m.duration))
            job.check();return clips
        self.startwork('Lese Aufnahmen …',read,self.insert)
    def insert(self,items):
        self.change(self.clips+items,len(self.clips))
        self.status.set(f'{len(items)} Clips eingefügt   ·   I und O markieren Anfang und Ende. S teilt den Clip.')
    def demo(self):
        if self.job:return
        dest=self.home/'Testclips';dest.mkdir(exist_ok=True)
        def make(job):
            clips=[]
            for i,(pattern,frequency) in enumerate([('testsrc2','440'),('smptebars','620')]):
                p=dest/f'Testclip-{i+1}.mp4'
                if not p.exists():
                    with tempfile.TemporaryDirectory(dir=dest) as td:
                        tmp=Path(td)/p.name
                        job.encode(ff('-f','lavfi','-i',f'{pattern}=size=1280x720:rate=30:duration=5','-f','lavfi','-i',
                                f'sine=frequency={frequency}:duration=5','-c:v','libx264','-preset','veryfast','-crf',22,
                                '-af','volume=0.25','-c:a','aac',tmp),td,lambda s:job.report(min(1,(i+s/5)/2),'Erstelle zwei Testclips …'))
                        job.check()
                        try:os.link(tmp,p)
                        except FileExistsError:raise Problem("Testclip existiert bereits.")
                        except OSError:
                            with tmp.open('rb') as src,p.open('xb') as dst:
                                try:shutil.copyfileobj(src,dst);dst.flush()
                                except BaseException:
                                    dst.close();p.unlink(missing_ok=True);raise
                m=probe(p);clips.append(Clip(m,0,m.duration))
            return clips
        self.startwork('Erzeuge zwei kurze Testclips …',make,self.insert)
    def pending_edit(self):
        c=self.cur
        return bool(c and (self.start.get()!=stamp(c.start,True) or self.end.get()!=stamp(c.end,True) or
                           self.light.get()!=c.light or self.title.get().strip()!=c.title or
                           self.volume.get()!=c.volume or self.fade.get()!=c.fade))
    def accept_edits(self):
        if not self.pending_edit():return True
        answer=mb.askyesnocancel('Offene Änderungen','Die Eigenschaften des gewählten Clips wurden geändert. Vor dem Fortfahren übernehmen?\n\nMit „Nein“ verwirfst du diese Eingaben.',parent=self.r)
        if answer is None:return False
        if answer:self.apply()
        else:self.redraw(self.p)
        return True
    def confirm(self):
        if not self.accept_edits():return False
        if not self.dirty:return True
        ans=mb.askyesnocancel(APP,'Änderungen am aktuellen Projekt speichern?',parent=self.r)
        if ans is None:return False
        return not ans or self.save()
    def new(self):
        if self.job or not self.confirm():return
        self.path=None;self.clips=[];self.undo=[];self.redo=[];self.sel=0;self.dirty=False;self.zoom=1
        self.auto.unlink(missing_ok=True);self.redraw()
    def save(self):
        if self.job or not self.accept_edits():return False
        name=fd.asksaveasfilename(parent=self.r,title='Projekt speichern',defaultextension='.svmint',
                    initialdir=str(self.path.parent if self.path else Path.home()),initialfile=self.path.name if self.path else 'Mein Schnitt.svmint',
                    filetypes=[('SaarOSS Mint-Projekt','*.svmint')])
        if not name:return False
        path=Path(name)
        if path.suffix!='.svmint':raise Problem('Projekte bitte mit der Endung .svmint speichern.')
        safe_text(path,project(self.clips,self.opts));self.path=path;self.dirty=False;self.redraw(self.p)
        self.auto.unlink(missing_ok=True);self.status.set('Projekt gespeichert   ·   '+shorten(path.name,46));return True
    def open(self,path=None,recovery=False):
        if self.job or not self.confirm():return
        name=path or fd.askopenfilename(parent=self.r,title='Mint-Projekt öffnen',filetypes=[('SaarOSS Mint-Projekt','*.svmint')])
        if not name:return
        p=Path(name)
        if not p.is_file() or p.stat().st_size>8*1024*1024:raise Problem('Projekt fehlt oder ist zu groß.')
        def loaded(result):
            self.clips,self.opts=result;self.sel=0;self.path=None if recovery else p
            self.dirty=recovery;self.zoom=1;self.undo=[];self.redo=[];self.redraw()
            self.status.set('Wiederhergestellt. Bitte separat speichern.' if recovery else 'Projekt geöffnet.')
            if not recovery:self.auto.unlink(missing_ok=True)
        self.startwork('Prüfe Projekt und Medien …',lambda j:restore(p.read_text(encoding='utf-8-sig')),loaded,False)
    def recover(self):
        if self.auto.exists():
            if mb.askyesno(APP,'Eine ungesicherte Sitzung wurde gefunden. Wiederherstellen?',parent=self.r):
                self.open(self.auto,True)
            else:
                backup=self.home/('Wiederherstellung-'+str(time.time_ns())+'.svmint')
                self.auto.rename(backup)
    def close(self):
        if self.job:
            if mb.askyesno(APP,'Der Vorgang läuft noch. Abbruch anfordern und im Studio bleiben?',parent=self.r):self.cancel()
            return
        if not self.confirm():return
        if self.dirty:self.auto.unlink(missing_ok=True)
        self.stopplayer();self.temp.cleanup();self.r.destroy()
    def stopplayer(self):
        if self.player and self.player.poll() is None:
            self.player.terminate()
            try:self.player.wait(timeout=2)
            except sp.TimeoutExpired:self.player.kill();self.player.wait()
        self.player=None
    def launch(self,args):
        self.stopplayer()
        self.player=sp.Popen([binpath('ffplay'),'-hide_banner','-loglevel','error','-autoexit','-window_title',APP+'  ·  Vorschau',
            '-x',str(min(1100,self.r.winfo_screenwidth()-80)),'-protocol_whitelist','file,pipe',*args],stdin=sp.DEVNULL,
            stdout=sp.DEVNULL,stderr=sp.DEVNULL,creationflags=HIDE)
        self.status.set('Vorschau im Player   ·   Leertaste pausiert, Esc schließt die Vorschau.')
        def checkplayer(p):
            if p is not self.player:return
            if p.poll() is None:self.r.after(350,lambda:checkplayer(p))
            else:self.status.set('Vorschau beendet.' if p.returncode==0 else 'Wiedergabe fehlgeschlagen. Prüfe ffplay und die Audioausgabe.')
        checkplayer(self.player)
    def play(self):
        if not self.cur or self.job:return
        if self.player and self.player.poll() is None:
            self.stopplayer();self.status.set('Vorschau beendet.');return
        c=self.cur;at=self.p if c.start<=self.p<c.end-.06 else c.start
        self.launch(['-ss',str(at),'-t',str(c.end-at),'-volume',str(min(c.volume,100)),c.media.path])
    def preview(self):
        if self.job or not self.cur or not self.accept_edits():return
        self.stopplayer();p=self.temps/'vorschau.mp4';p.unlink(missing_ok=True)
        self.startwork('Erstelle Filmvorschau …',lambda j:export(self.clips,self.opts,p,j,True),lambda result:self.launch([str(p)]))
    def diagnostic(self):
        if self.job:return
        def ready(report):
            self.status.set('Selbsttest bestanden.')
            if mb.askyesno('Mint-Selbsttest bestanden',report+'\n\nPrüfbericht als Text speichern?',parent=self.r):
                path=fd.asksaveasfilename(parent=self.r,title='Prüfbericht speichern',initialfile='SaarOSS-Mint-Test.txt',defaultextension='.txt',filetypes=[('Textdatei','*.txt')])
                if path:
                    if not path.lower().endswith('.txt'):raise Problem('Bitte eine Textdatei wählen.')
                    safe_text(path,report+'\n')
        self.startwork('Prüfe die Mint-Einrichtung …',mint_test,ready)
    def chapter_dialog(self):
        if self.job or not self.cur or not self.accept_edits():return
        name=fd.asksaveasfilename(parent=self.r,title='Kapitelentwurf speichern',initialfile='Kapitel.txt',defaultextension='.txt',filetypes=[('Textdatei','*.txt')])
        if name:
            if not name.lower().endswith('.txt'):raise Problem('Bitte eine Textdatei wählen.')
            safe_text(name,chapters(self.clips));self.status.set('Kapitelentwurf gespeichert. Zeiten und Namen vor dem Teilen prüfen.')
    def high_dialog(self):
        if self.job or not self.accept_edits():return
        if not self.cur:return mb.showinfo(APP,'Bitte zuerst ein Video importieren oder die Testclips hinzufügen.',parent=self.r)
        c=self.cur;idx=self.sel
        win=dialog(self.r,'Gaming-Assistent',580,444)
        label(win,'Beste Szenen finden',WHITE,21,True).pack(anchor='w',padx=20,pady=(18,2))
        label(win,'Ausgewählter Ausschnitt   ·   '+stamp(c.dur)+'   ·   '+shorten(Path(c.media.path).name,34),MUTED,12).pack(anchor='w',padx=20)
        pane=box(win);pane.pack(fill='both',expand=True,padx=20,pady=14)
        game=tk.StringVar(value='Battlefield 6');before=tk.StringVar(value='15');after=tk.StringVar(value='8')
        budget=tk.StringVar(value='10');audio=tk.BooleanVar(value=c.media.audio)
        for ix,(t,var,choices) in enumerate([('Spielprofil',game,['Battlefield 6','Bewegung & Ton']),('Vorlauf in Sekunden',before,[0,3,5,8,10,15,20,30,45,60]),
            ('Nachlauf in Sekunden',after,[0,3,5,8,10,15,20,30]),('Höchstdauer in Minuten',budget,[1,3,5,10,15,20,30,60])]):
            label(pane,t).grid(row=ix,column=0,padx=16,pady=6,sticky='w')
            select(pane,var,choices).grid(row=ix,column=1,padx=16,pady=6,sticky='ew')
        pane.columnconfigure(1,weight=1)
        ch=check(pane,'Erste Tonspur auswerten',audio);ch.grid(row=4,column=0,columnspan=2,padx=12,pady=4,sticky='w')
        if not c.media.audio:ch.config(state='disabled')
        label(pane,'Das Battlefield-Profil sucht unter anderem nach Punkten und Beschuss.\nDie Auswahl ist eine Schätzung. Vor dem Übernehmen siehst du die Dauer.',MUTED,12,justify='left').grid(row=5,column=0,columnspan=2,padx=16,pady=7,sticky='w')
        def start():
            pre,post,limit=int(before.get()),int(after.get()),60*int(budget.get())
            bf=game.get()=='Battlefield 6';snd=audio.get();win.destroy()
            def finish(hits):
                parts=highlights.assemble(c,hits,pre,post,limit)
                if not parts:return mb.showinfo(APP,'Keine eindeutigen Treffer. Versuche „Bewegung & Ton“ oder nutze einen längeren Ausschnitt.',parent=self.r)
                summary='\n'.join(f'{stamp(c.start+at,True)}   ·   {why}' for _,at,why in hits[:4])
                if mb.askyesno('Highlight-Schnitt',f'{len(hits)} Hinweise   ·   {len(parts)} Abschnitte   ·   {stamp(sum(p.dur for p in parts),True)}\n\n{summary}\n\nDen gewählten Clip in der Timeline ersetzen? Alle anderen Clips bleiben erhalten. Strg+Z macht den Schnitt rückgängig.',parent=self.r):
                    self.change(self.clips[:idx]+parts+self.clips[idx+1:],idx);self.status.set('Highlights übernommen. Prüfe die Auswahl mit der Filmvorschau.')
            self.startwork('Analysiere Aufnahme …',lambda j:highlights.detect(c,bf,snd,j),finish)
        btn(win,'Analyse starten',start,'go').pack(side='right',padx=20,pady=(0,14))
        btn(win,'Zurück',win.destroy).pack(side='left',padx=20,pady=(0,14))
    def export_dialog(self):
        if self.job or not self.accept_edits():return
        if not self.cur:return mb.showinfo(APP,'Bitte zuerst ein Video importieren oder die Testclips hinzufügen.',parent=self.r)
        win=dialog(self.r,'Smart Encoder',746,464)
        label(win,'Smart Encoder',WHITE,22,True).pack(anchor='w',padx=20,pady=(18,3))
        dur=sum(c.dur for c in self.clips)
        label(win,f'{len(self.clips)} Clips   ·   {stamp(dur,True)}   ·   Lokaler MP4-Export',MUTED,12).pack(anchor='w',padx=20)
        row=box(win,BG);row.pack(fill='both',expand=True,padx=20,pady=14)
        pane=box(row);pane.pack(side='left',fill='both',expand=True)
        summary=box(row,width=271);summary.pack(side='right',fill='y',padx=(10,0));summary.pack_propagate(False)
        label(summary,'Exportübersicht',WHITE,15,True).pack(anchor='w',padx=14,pady=(14,6))
        desc=label(summary,'',AQUA,14,True,justify='left');desc.pack(anchor='w',padx=14,pady=5)
        label(summary,'Die Bildproportionen bleiben erhalten. Freie Flächen werden schwarz gefüllt.',MUTED,12,wraplength=238,justify='left').pack(anchor='w',padx=14,pady=8)
        label(summary,'Die technische Prüfung kontrolliert Dauer, Format, Bildzahl und Tonspur. Kein zweiter Bildvergleich.',MUTED,12,wraplength=236,justify='left').pack(anchor='w',padx=14,pady=4)
        vars=[tk.StringVar(value=v) for v in self.opts]
        values=lambda:[v.get() for v in vars]
        def update(*_):
            opts=values();w,h,r=dimensions(self.clips,opts)
            rate=target_mbps(w,h,r,*opts[2:4])
            desc.config(text=f'{w} × {h}   ·   {r:.2f} fps\n{opts[2]}   ·   {rate:g} Mbit/s\nca. {(rate+.192)*dur/8:.1f} MB'.replace('.',','))
        for i,(txt,choices) in enumerate(zip(['Auflösung','Bildrate','Videocodec','Qualitätsprofil','Encoder'],[SIZES,RATE,TYPES,QUALITY,HW])):
            label(pane,txt).grid(row=i,column=0,padx=14,pady=8,sticky='w')
            select(pane,vars[i],choices).grid(row=i,column=1,padx=12,pady=8,sticky='ew')
            vars[i].trace_add('write',update)
        pane.columnconfigure(1,weight=1);update()
        label(pane,'Automatisch prüft NVENC und VAAPI vor der CPU.\nJe nach Grafikkarte und Treiber ist nur CPU verfügbar.',BLUE,12,justify='left').grid(row=5,column=0,columnspan=2,padx=14,pady=8,sticky='w')
        def advice():
            if mb.askyesno('Lokale Beratung','Clipzahl, Dauer, Auflösung, Bildrate, Codec, Profil und Zielbitrate an LM Studio auf 127.0.0.1:1234 senden?\n\nDateinamen, Pfade, Bilder und Ton bleiben im Studio. Das Modell kann Anfragen protokollieren.',parent=win):
                opts=values();win.destroy()
                self.startwork('Warte auf LM Studio …',lambda j:lm_advice(self.clips,opts),lambda t:mb.showinfo('LM Studio   ·   Empfehlung',t,parent=self.r),False)
        btn(summary,'LM Studio fragen …',advice,'violet').pack(side='bottom',fill='x',padx=12,pady=12)
        def begin(test):
            if test:
                p=self.temps/'probe.mp4';p.unlink(missing_ok=True)
            else:
                name=fd.asksaveasfilename(parent=win,title='Neue MP4 anlegen',initialfile='Mein Highlight.mp4',defaultextension='.mp4',filetypes=[('MP4','*.mp4')])
                if not name:return
                p=Path(name)
                if os.path.lexists(p):return mb.showwarning('Originalschutz','Bitte einen freien Dateinamen wählen.',parent=win)
            opts=values();win.destroy()
            if opts!=self.opts:
                self.opts=opts;self.dirty=True;self.save_auto();self.redraw(self.p)
            clips=subset(self.clips,3) if test else self.clips.copy()
            def completed(result):
                enc,n,elapsed=result
                if test:msg=f'{enc}   ·   {n} Bilder in {elapsed:.1f} s\nGeschätzte Exportdauer  {stamp(dur*elapsed/min(3,dur))}\nDie Zeit hängt von Szenen und Clipanzahl ab.'
                else:msg=f'{enc}   ·   {n} Bilder   ·   {elapsed:.1f} s   ·   {p.stat().st_size/1e6:.2f} MB\n\n{p}\n\nTechnische MP4-Prüfung bestanden.'
                self.status.set('Zeitprobe abgeschlossen.' if test else 'Export abgeschlossen   ·   '+shorten(p.name,38))
                mb.showinfo('Zeitprobe' if test else 'MP4 gespeichert',msg,parent=self.r)
            self.startwork('Bereite Export vor …',lambda j:export(clips,opts,p,j),completed)
        btn(win,'Zurück',win.destroy).pack(side='left',padx=20,pady=(0,15))
        btn(win,'MP4 exportieren …',lambda:begin(False),'go').pack(side='right',padx=20,pady=(0,15))
        btn(win,'3 Sekunden testen',lambda:begin(True)).pack(side='right',pady=(0,15))
    def help(self):
        webbrowser.open((ROOT/'Anleitung.html').as_uri())


def shortcut(state):
    source_file=Path('/usr/share/applications/de.saaross.VideoStudioMint.desktop')
    flag=state/'desktop-v1'
    if flag.exists() or not source_file.is_file():return
    try:
        folder=Path(run(['/usr/bin/xdg-user-dir','DESKTOP'],4).decode().strip())
        if folder.is_absolute() and folder.is_dir() and folder.resolve()!=Path.home().resolve():
            target=folder/source_file.name
            if not os.path.lexists(target):
                with target.open('xb') as f:
                    f.write(source_file.read_bytes())
                    os.fchmod(f.fileno(),0o755)
                sp.run(['/usr/bin/gio','set',str(target),'metadata::trusted','true'],timeout=3,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        flag.touch(exist_ok=True)
    except (OSError,Problem,sp.SubprocessError):pass

def main():
    if '--version' in sys.argv:
        print(APP+' Mint '+VERSION);return
    if '--selbsttest' in sys.argv:
        with tempfile.TemporaryDirectory() as state:
            root=tk.Tk();root.withdraw();app=Studio(root,state)
            def finish():
                try:
                    clips=app.clips
                    dest=Path(state)/'Test.mp4'
                    output=export([replace(clips[0],end=.9),replace(clips[1],end=.8)],app.opts,dest,Job())
                    print('OK',output,probe(dest))
                finally:root.destroy()
            app.error=lambda err:(print(str(err),file=sys.stderr),root.destroy())
            explicit=[]
            def runcheck():
                if app.job:root.after(100,runcheck)
                elif len(app.clips)==2:
                    finish();explicit.append(1)
                else:root.destroy()
            app.demo();root.after(100,runcheck);root.mainloop()
            if not explicit:sys.exit(1)
        return
    root=tk.Tk()
    if hasattr(os,'geteuid') and os.geteuid()==0:
        mb.showerror(APP,'Bitte als normaler Benutzer über das Anwendungsmenü starten.',parent=root)
        root.destroy();return
    app=Studio(root)
    shortcut(app.home)
    root.after(350,app.recover)
    root.mainloop()

if __name__=='__main__':main()

