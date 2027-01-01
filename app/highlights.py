# SPDX-License-Identifier: GPL-3.0-only
"""Übertragung der RC4-Erkennung aus Battle4.cs. Keine Online-Dienste."""
from engine import Clip, Problem, ff, source, replace
import array, statistics, math, sys

def picture(buf,aspect,prev):
    # Beobachtungspunkte aus dem Standard-HUD, bezogen auf 360 Pixel Bildhöhe.
    scale=1280/360/min(4,max(aspect,1.3))
    def pos(x,y):return (y*1280+640+round((x-640)*scale))*3
    def lum(x,y):
        j=pos(x,y)
        return (buf[j]+2*buf[j+1]+buf[j+2])//4
    def edge(a,b,y,c):
        n=0
        for x in range(a,b):
            j=pos(x,y)
            if buf[j]>=130 and buf[j+2]+12>=buf[j] and abs(buf[j]-buf[j+1])<=42:
                n+=lum(x,y)-min(lum(x-1,y),lum(x+1,y))>c
        return n
    digits=sum(edge(580,600,y,35) for y in range(232,239))-3*(edge(580,600,229,35)+edge(580,600,241,35))
    skull=False
    for x in (562,563,564):
        for y in (233,234,235):
            cap=(lum(x-1,y-1)+lum(x+1,y-1)+lum(x,y)+lum(x-2,y)+lum(x+2,y))//5
            eyes=(lum(x-2,y+2)+lum(x+2,y+2))//2
            bg=(lum(x-5,y)+lum(x+5,y)+lum(x,y-5)+lum(x,y+6))//4
            jaw=(lum(x-2,y+3)+lum(x+2,y+3)+lum(x,y+1))//3
            j=pos(x,y)
            if cap>=134 and abs(buf[j]-buf[j+1])<35 and buf[j+2]>=buf[j]-12:
                skull|=min(cap-bg,cap-eyes,jaw-eyes+20)>=38 and digits>=8
    title=0
    for y in (55,58,62,65,68,71):
        n=sum(lum(x,y)>max(lum(x,y-1),lum(x,y+1))+12 for x in range(559,721))
        title+=n>=(42 if y==55 else 16)
    damage=0
    for y in range(114,133):
        for x in range(610,671):
            j=pos(x,y)
            damage+=buf[j]>67 and buf[j]>max(buf[j+1],buf[j+2])*2 and buf[j]-buf[j-19200]>35
    down=sum(edge(499,614,y,31)+edge(667,766,y,31) for y in range(280,286))
    down-=sum(edge(500,610,y,31) for y in range(271,295,2) if y<279 or y>286)
    squad=0
    for y in range(297,352,2):
        for x in range(114,178,2):
            j=(y*1280+round(x*scale))*3
            squad+=buf[j+1]>max(132,buf[j]+24,buf[j+2]+40)
    area=b''.join(buf[(y*1280+280)*3+1:(y*1280+1000)*3:24] for y in range(60,300,6))
    movement=sum(abs(a-b) for a,b in zip(area,prev))/len(area) if prev else 0
    return (title>=5,skull,digits>=15,damage>=10,down>=80,squad>=12,movement),area

def sound(buf):
    a=array.array('h',buf)
    if sys.byteorder=='big':a.byteswap()
    levels=[math.sqrt(sum(v*v for v in a[i:i+80])/80)/32768 for i in range(0,len(a)-79,80)]
    return max(levels,default=0),max((b-a for a,b in zip(levels,levels[1:])),default=0)

def detect(c,game,audio,job):
    sounds=[];frames=[];prev=None
    args=['-ss',c.start,'-t',c.dur,*source(c.media.path)]
    if c.media.audio and audio:
        with job.stream(ff(*args,'-map','0:a:0','-ac',1,'-ar',8000,'-f','s16le','-')) as pipe:
            while True:
                job.check()
                b=pipe.read(8000)
                if not b:break
                sounds.append(sound(b))
                if len(sounds)%10==1:job.report(min(.14,.07*len(sounds)/c.dur),'Analysiere Spielton …')
    with job.stream(ff(*args,'-map','0:V:0','-vf','fps=2,scale=1280:360:flags=fast_bilinear,format=rgb24','-f','rawvideo','-')) as pipe:
        while True:
            job.check()
            buf=pipe.read(1280*360*3)
            if not buf:break
            if len(buf)!=1280*360*3:raise Problem('Unvollständiges Analysebild.')
            frame,prev=picture(buf,c.media.w/c.media.h,prev)
            frames.append(frame)
            if len(frames)%4==1:job.report(min(.99,.14+.43*len(frames)/c.dur),'Suche Gefechte und Bewegung …')
    return score(frames,sounds,game)

def score(frames,sounds,game):
    hits=[]
    hud=game and sum(f[5] for f in frames)>=max(6,len(frames)//12)
    for i,f in enumerate(frames):
        if game and not f[0] and not f[5] and (f[4] or hud and not f[1]):continue
        nearby=frames[max(0,i-3):i+4]
        flags=[f[j] and sum(a[j] for a in nearby)>=2 for j in range(4)]
        movement=sum(min(1,a[6]/45) for a in nearby)
        floor=max(.004,statistics.median([s[0] for s in sounds[max(0,i-20):i+21]] or [0]))
        pulses=sum(x>1.35*floor and y>.76*floor for x,y in sounds[max(0,i-3):i+4])
        value=min(pulses,3)*5+movement
        reason='Spielton' if pulses else 'Bewegung'
        if game:
            if not any(flags) and not (pulses>=2 and movement>1.6):continue
            value+=sum(p for ok,p in zip(flags,[110,66,19,23]) if ok)
            if any(flags):reason=['Rangaufstieg','Abschusssymbol','Punkte','Beschuss'][flags.index(True)]
        elif f[6]<10 and not pulses:continue
        hits.append((value,i*.5+.25,reason))
    out=[];taken=set()
    for hit in sorted(hits,key=lambda x:-x[0]):
        i=int(hit[1]*2)
        if i not in taken:
            out.append(hit)
            taken.update(range(i-9,i+10))
    return out

def assemble(c,hits,before,after,budget):
    # Prüfe die Gesamtdauer nach dem Zusammenfassen von Überlappungen.
    parts=[]
    for weight,t,reason in sorted(hits,key=lambda a:-a[0]):
        start=max(0,t-before-.5)
        end=min(c.dur,t+after+.5)
        if end-start>budget:
            start=max(start,min(end-budget,t-before*budget/(before+after+1)))
            end=start+budget
        if end-start<.1:continue
        joined=[]
        for a,b in sorted(parts+[(start,end)]):
            if joined and a<=joined[-1][1]+.5:
                joined[-1]=(joined[-1][0],max(joined[-1][1],b))
            else:joined.append((a,b))
        if sum(b-a for a,b in joined)<=budget+1e-6:parts=joined
    return [replace(c,start=c.start+a,end=c.start+b).validate() for a,b in parts]

