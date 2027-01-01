# SPDX-License-Identifier: GPL-3.0-only
"""SaarOSS Video Studio Pro · Linux Mint. Medienverarbeitung ohne Shell."""
import os, re, json, math, shutil, tempfile, subprocess as sp, threading, time, io
from pathlib import Path
from dataclasses import dataclass, asdict, replace
from fractions import Fraction
from contextlib import contextmanager

VERSION = "0.1.0"
APP = "SaarOSS Video Studio Pro"
ROOT = Path(__file__).resolve().parent
FORMATS = {'.mp4','.mkv','.mov','.avi','.webm','.ts','.m4v','.mts','.m2ts','.mpg','.mpeg','.ogv'}
SIZES = {'Wie erster Clip':None,'Full HD · 16:9':(1920,1080),'HD · 16:9':(1280,720),
         'WQHD · 16:9':(2560,1440),'Ultraweit · 32:9':(5120,1440),'Hochformat · 9:16':(1080,1920)}
TYPES = ('H.264','HEVC','AV1')
QUALITY = ('Kompakt','Gaming','Details')
HW = ('Automatisch','Nur CPU','NVIDIA NVENC','Intel / AMD VAAPI')
RATE = ('Wie erster Clip','24','25','30','50','60')
HIDE = getattr(sp,'CREATE_NO_WINDOW',0)
class Stop(Exception): pass
class Problem(Exception): pass

def stamp(s, ms=False):
    v=max(0,round(s*1000))
    h,rem=divmod(v,3600000)
    m,rem=divmod(rem,60000)
    return (f'{h:02d}:' if h else '')+f'{m:02d}:{rem//1000:02d}'+(f',{rem%1000:03d}' if ms else '')

def seconds(t):
    s=t.strip().replace(',','.')
    if not re.fullmatch(r'(\d+:){0,2}\d+(\.\d{1,6})?',s): raise Problem('Zeit als Sekunden oder mm:ss,mmm eingeben.')
    a=s.split(':')
    if any(float(z)>=60 for z in a[1:]):raise Problem('Minuten und Sekunden nach einem Doppelpunkt müssen unter 60 liegen.')
    return sum(float(z)*60**i for i,z in enumerate(reversed(a)))

def canonical(path):
    if not isinstance(path,str) or not path or any(ord(c)<32 for c in path):
        raise Problem('Ungültiger Dateiname.')
    p=Path(path).expanduser().resolve()
    if not p.is_file() or p.suffix.lower() not in FORMATS:raise Problem('Videodatei fehlt oder Format unbekannt.\n'+str(p))
    return str(p)

def binpath(name):
    p=shutil.which(name) if os.name=='nt' else '/usr/bin/'+name
    if not p or not os.path.isfile(p):raise Problem(name+' fehlt. Bitte das Paket ffmpeg über die Anwendungsverwaltung prüfen.')
    return p

def ff(*args):
    return [binpath('ffmpeg'),'-nostdin','-hide_banner','-loglevel','error','-n',*map(str,args)]

def source(filename):
    return ['-protocol_whitelist','file,pipe','-format_whitelist','mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,mpegts,mpeg,mpegvideo,ogg','-i',filename]

def brief(error):
    return error.decode('utf-8','replace').strip()[-1100:] or 'FFmpeg konnte den Vorgang nicht abschließen.'

def run(args,timeout=30,cwd=None):
    try:
        p=sp.run(args,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,timeout=timeout,cwd=cwd,creationflags=HIDE)
    except sp.TimeoutExpired: raise Problem('Zeitüberschreitung bei der Medienprüfung.')
    if p.returncode:raise Problem(brief(p.stderr))
    return p.stdout

class Job:
    def __init__(self,report=lambda f,t:None):
        self.report=report
        self.stop=threading.Event()
        self.process=None
    def check(self):
        if self.stop.is_set():raise Stop()
    def cancel(self):
        self.stop.set()
        p=self.process
        if p and p.poll() is None:
            try:p.kill()
            except OSError:pass
    @contextmanager
    def stream(self,args,cwd=None):
        self.check()
        with tempfile.TemporaryFile() as err:
            p=sp.Popen(args,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=err,cwd=cwd,creationflags=HIDE)
            self.process=p
            try:
                self.check()
                yield p.stdout
                p.wait()
                self.check()
                if p.returncode:
                    err.seek(0)
                    raise Problem(brief(err.read()))
            finally:
                self.process=None
                if p.poll() is None:p.kill()
                p.wait()
                p.stdout.close()
    def encode(self,args,cwd,callback):
        with self.stream(args+['-progress','pipe:1','-nostats'],cwd) as out:
            for line in out:
                if line.startswith(b'out_time_us='):
                    try:sec=int(line.split(b'=')[1])/1e6
                    except ValueError: continue
                    callback(max(0,sec))

@dataclass(frozen=True)
class Media:
    path:str
    duration:float
    w:int
    h:int
    fps:float
    audio:bool
    codec:str
    frames:int=0

def probe(file):
    path=canonical(str(file))
    data=json.loads(run([binpath('ffprobe'),'-v','error','-show_streams','-show_format','-of','json',*source(path)]))
    streams=data['streams']
    v=next((x for x in streams if x['codec_type']=='video' and not x.get('disposition',{}).get('attached_pic')),None)
    if not v:raise Problem('Keine Videospur gefunden.')
    w,h=int(v['width']),int(v['height'])
    if any(int(i.get('rotation',0))%180 for i in v.get('side_data_list',[])):w,h=h,w
    try:fps=float(Fraction(v['avg_frame_rate']))
    except (ValueError,KeyError,ZeroDivisionError):fps=30
    dur=float(v.get('duration') or data['format'].get('duration',0))
    if not .035<dur<86400 or not 1<=w<=16384 or not 1<=h<=16384:raise Problem('Dauer oder Bildgröße ist ungültig.')
    return Media(path,dur,w,h,fps if 1<=fps<=240 else 30,any(a['codec_type']=='audio' for a in streams),
                 v.get('codec_name','?'),int(v.get('nb_frames') or 0))

@dataclass(frozen=True)
class Clip:
    media:Media
    start:float
    end:float
    volume:int=100
    light:int=0
    fade:bool=False
    title:str=''
    @property
    def dur(self):return self.end-self.start
    def validate(self):
        if not (0<=self.start<self.end<=self.media.duration+.001 and self.dur>=.034):
            raise Problem('Der Abschnitt muss im Video liegen und mindestens 34 ms lang sein.')
        if not (0<=self.volume<=200 and -50<=self.light<=50 and type(self.fade)==bool):
            raise Problem('Ungültige Clip-Einstellungen.')
        if not isinstance(self.title,str) or len(self.title)>100 or any(ord(x)<32 for x in self.title):raise Problem('Titel mit bis zu 100 Zeichen eingeben.')
        return self
    def split(self,at):
        return [replace(self,end=at).validate(),replace(self,start=at).validate()]

def project(clips,options):
    return json.dumps({'format':'saaross-mint-1','export':options,'clips':[
        dict(asdict(c),media=c.media.path) for c in clips]},ensure_ascii=False,indent=2,allow_nan=False)

def restore(data):
    src=json.loads(data)
    if src.get('format')!='saaross-mint-1' or not isinstance(src.get('clips'),list) or len(src['clips'])>5000:
        raise Problem('Kein kompatibles Mint-Projekt.')
    opts=src['export']
    if not isinstance(opts,list) or len(opts)!=5 or any(k not in choices for k,choices in zip(opts,[SIZES,RATE,TYPES,QUALITY,HW])):
        raise Problem('Unbekannte Exporteinstellungen.')
    found={};clips=[]
    for row in src['clips']:
        path=canonical(row.pop('media'))
        if path not in found: found[path]=probe(path)
        clips.append(Clip(found[path],**row).validate())
    return clips,opts

def safe_text(path,text):
    p=Path(path)
    with tempfile.NamedTemporaryFile('w',dir=p.parent,encoding='utf-8',delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close();tmp.unlink(missing_ok=True);raise
    try:os.replace(tmp,p)
    finally:tmp.unlink(missing_ok=True)

def dimensions(clips,settings):
    m=clips[0].media
    w,h=SIZES[settings[0]] or (m.w+m.w%2,m.h+m.h%2)
    fps=round(m.fps,5) if settings[1]==RATE[0] else float(settings[1])
    return w,h,fps

def target_mbps(w,h,fps,codec,profile):
    n=(w*h/2073600)**.76*(fps/30)**.63
    return max(1,round(n*[8.5,6.6,5.6][TYPES.index(codec)]*[.72,1,1.35][QUALITY.index(profile)],1))

def scale(w,h):
    return f'scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=bicubic,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1'

def effects(c,duration,height):
    v=[];a=[f'volume={c.volume/100}']
    if c.light:v.append(f'eq=brightness={c.light/150:.4f}')
    if c.title:
        font='font.ttf' if os.name=='nt' else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
        v.append(f"drawtext=fontfile={font}:textfile=titel.txt:expansion=none:fontsize={max(14,height//19)}:fontcolor=white:box=1:boxcolor=black@0.64:boxborderw=8:x=(w-tw)/2:y=h*0.78:enable='lt(t,4)'")
    if c.fade:
        d=min(.3,duration/3)
        for typ,s in [('in',0),('out',duration-d)]:
            v.append(f'fade=t={typ}:st={s:.6f}:d={d:.6f}')
            a.append(f'afade=t={typ}:st={s:.6f}:d={d:.6f}')
    return v,a

def still(c,at,w,h):
    with tempfile.TemporaryDirectory() as td:
        if c.title and os.name=='nt':shutil.copyfile(Path(os.environ['WINDIR'])/'Fonts/arial.ttf',Path(td)/'font.ttf')
        if c.title:(Path(td)/'titel.txt').write_text(c.title,encoding='utf-8')
        vf,_=effects(replace(c,fade=False,title=c.title if at-c.start<4 else ''),c.dur,h)
        for pos in [min(at,c.media.duration-1/c.media.fps),max(0,at-.35)]:
            img=run(ff('-ss',max(0,pos),*source(c.media.path),'-map','0:V:0','-frames:v',1,'-vf',','.join([scale(w,h)]+vf),'-f','image2pipe','-vcodec','png','-'),15,td)
            if img:return img
        raise Problem('Kein Vorschaubild.')

def candidates(hw,codec):
    stem=['h264','hevc','av1'][TYPES.index(codec)]
    cpu=['libx264','libx265','libsvtav1'][TYPES.index(codec)]
    if hw in (HW[0],HW[2]):yield stem+'_nvenc',[],['-preset','p4']
    if hw in (HW[0],HW[3]):
        for device in sorted(Path('/dev/dri').glob('renderD*')):
            if os.access(device,os.R_OK|os.W_OK):yield stem+'_vaapi',['-vaapi_device',str(device)],[]
    if hw in (HW[0],HW[1]):
        yield cpu,[],['-preset','veryfast' if codec!='AV1' else '10']
        if codec=='AV1':yield 'libaom-av1',[],['-cpu-used','7','-row-mt','1']

def encoding(name,extra,mbps):
    return ['-c:v',name,*extra,'-b:v',f'{round(mbps*1000)}k','-maxrate',f'{round(mbps*1500)}k',
            '-bufsize',f'{round(mbps*2500)}k']+([] if name.startswith('av1') or name in ('libaom-av1','libsvtav1') else ['-bf','0'])

def outfmt(name):return 'format=nv12,hwupload' if name.endswith('_vaapi') else 'format=yuv420p'

def pick(hw,codec,w,h,fps,mbps,job):
    error=''
    for name,pre,extra in candidates(hw,codec):
        job.check()
        try:
            run(ff(*pre,'-f','lavfi','-i',f'color=s={w}x{h}:r={fps}','-frames:v',3,'-vf',outfmt(name),*encoding(name,extra,mbps),'-f','null','-'),20)
            return name,pre,extra
        except Problem as ex:error=str(ex)
    raise Problem('Kein passender Encoder verfügbar. Probiere H.264 und „Nur CPU“.\n'+error)

def subset(clips,duration):
    result=[]
    for c in clips:
        if duration<.035:break
        result.append(replace(c,end=min(c.end,c.start+duration)))
        duration-=result[-1].dur
    return result


def export(clips,opts,dest,job,preview=False):
    """Jeden Ausschnitt einzeln kodieren. Begrenzter Speicherbedarf auch bei langen Schnittlisten."""
    if not clips:raise Problem('Die Timeline ist leer.')
    for c in clips:c.validate()
    dest=Path(dest).absolute()
    if dest.suffix.lower()!='.mp4' or os.path.lexists(dest):raise Problem('Bitte einen neuen MP4-Dateinamen wählen. Bestehende Dateien bleiben erhalten.')
    w,h,fps=dimensions(clips,opts)
    codec,quality,hw=opts[2:]
    if preview:
        w,h,fps=960,540,min(fps,30)
        codec,hw='H.264',HW[1]
    mbps=target_mbps(w,h,fps,codec,quality)
    total=sum(c.dur for c in clips)
    job.report(.005,'Prüfe Encoder und Auflösung …')
    name,pre,extra=pick(hw,codec,w,h,fps,mbps,job)
    if preview:extra=['-preset','ultrafast']
    audio=any(c.media.audio for c in clips)
    need=(mbps*1e6/8*2.15+(220000 if audio else 0))*total
    if shutil.disk_usage(dest.parent).free<need:
        raise Problem(f'Für den Export bitte etwa {need/1e9:.2f} GB im Zielordner freihalten.')
    t0=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='.saaross-',dir=dest.parent) as td:
        tmp=Path(td)
        if os.name=="nt" and any(c.title for c in clips):shutil.copyfile(Path(os.environ["WINDIR"])/"Fonts/arial.ttf",tmp/"font.ttf")
        done=0
        framecount=0
        entries=['ffconcat version 1.0']
        for i,c in enumerate(clips):
            job.check()
            label=f'{name}   ·   Clip {i+1} von {len(clips)}'
            job.report(.01+.90*done/total,label)
            frames=max(1,round((done+c.dur)*fps)-framecount)
            framecount+=frames
            length=frames/fps
            vf,af=effects(c,length,h)
            if c.title:(tmp/'titel.txt').write_text(c.title,encoding='utf-8')
            vf=['setpts=PTS-STARTPTS',scale(w,h),f'fps={fps}',f'tpad=stop_mode=clone:stop_duration={min(2,length+1):.6f}',
                f'trim=end_frame={frames}',*vf,outfmt(name)]
            cmd=ff(*pre,'-ss',f'{c.start:.6f}','-t',f'{c.dur:.6f}',*source(c.media.path))
            if audio and not c.media.audio:
                cmd+=['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
            cmd+=['-map','0:V:0','-vf',','.join(vf),*encoding(name,extra,mbps)]
            if audio:
                af=['aresample=48000','asetpts=PTS-STARTPTS',*af,'apad',f'atrim=end_sample={round(length*48000)}']
                cmd+=['-map','0:a:0' if c.media.audio else '1:a:0','-af',','.join(af),'-ac','2','-ar','48000','-c:a','pcm_s16le']
            fname=f'clip{i:05}.mkv'
            cmd+=[fname]
            job.encode(cmd,td,lambda s:job.report(.01+.90*(done+min(s,c.dur))/total,label))
            entries.extend(['file '+fname,f'duration {length:.9f}'])
            done+=c.dur
        (tmp/'liste.txt').write_text('\n'.join(entries)+'\n',encoding='ascii')
        cmd=ff('-f','concat','-safe',1,'-i','liste.txt','-map','0:v:0','-c:v','copy')
        if audio:cmd+=['-map','0:a:0','-c:a','aac','-b:a','192k']
        if codec=='HEVC':cmd+=['-tag:v','hvc1']
        cmd+=['-movflags','+faststart','fertig.mp4']
        job.encode(cmd,td,lambda s:job.report(.91+.07*min(1,s/total),'MP4 und Ton zusammenfügen …'))
        result=tmp/'fertig.mp4'
        job.report(.985,'Prüfe MP4, Bildzahl, Dauer und Ton …')
        info=probe(result)
        if ((info.w,info.h)!=(w,h) or info.frames!=framecount or abs(info.duration-framecount/fps)>max(.15,2/fps)
                or info.audio!=audio or info.codec!=['h264','hevc','av1'][TYPES.index(codec)]):
            raise Problem(f'MP4-Prüfung fehlgeschlagen. {info.frames} von {framecount} Bildern. Keine Zieldatei angelegt.')
        job.check()
        try:
            os.link(result,dest)
        except FileExistsError:raise Problem('Ziel existiert bereits.')
        except OSError:
            # Auch FAT/exFAT unterstützen. Exclusiv anlegen und bei Abbruch nur die eigene Kopie entfernen.
            with result.open('rb') as src, dest.open('xb') as out:
                try:
                    while True:
                        job.check()
                        block=src.read(1024*1024)
                        if not block:break
                        out.write(block)
                    out.flush();os.fsync(out.fileno())
                except BaseException:
                    out.close()
                    dest.unlink(missing_ok=True)
                    raise
    job.report(1,'MP4 fertig')
    return name,info.frames,time.monotonic()-t0

def chapters(clips):
    lines=[]
    pos=0
    for i,c in enumerate(clips):
        lines.append(stamp(pos)+'  '+(c.title or ('Start' if not i else f'Szene {i+1}')))
        pos+=c.dur
    return '\n'.join(lines)+'\n'

def lm_advice(clips,opts):
    import http.client
    w,h,fps=dimensions(clips,opts)
    msg=(f'Du berätst zum MP4-Export. {len(clips)} Clips, {sum(c.dur for c in clips):.1f} Sekunden, '
         f'{w}x{h} mit {fps} fps, {opts[2]}, Profil {opts[3]}, Ziel {target_mbps(w,h,fps,*opts[2:4])} Mbit/s. '
         'Antworte auf Deutsch mit drei kurzen Tipps zu Qualität, Dateigröße und Kompatibilität. Kein Code.')
    def request(method,url,blob=None):
        con=http.client.HTTPConnection('127.0.0.1',1234,timeout=45)
        try:
            con.request(method,url,json.dumps(blob) if blob else None,{'Content-Type':'application/json'})
            response=con.getresponse()
            if response.status!=200:raise Problem(f'LM Studio meldet HTTP {response.status}.')
            return json.loads(response.read(1024*1024))
        finally:con.close()
    try:
        # Nur ein schon geladenes lokales Sprachmodell ansprechen.
        models=request('GET','/api/v1/models')['models']
        ready=[m for m in models if m.get('loaded_instances') and m.get('type')=='llm']
        if not ready:raise Problem('Bitte zuerst ein Sprachmodell in LM Studio laden.')
        model=ready[0]['loaded_instances'][0]['id']
        ans=request('POST','/v1/chat/completions',{'model':model,'messages':[{'role':'user','content':msg}],'max_tokens':380})
        return model+'\n\n'+ans['choices'][0]['message']['content'][:4000]
    except (OSError,ValueError,TypeError,KeyError,IndexError,http.client.HTTPException):
        raise Problem('LM Studio antwortet nicht wie erwartet. Lokalen Server auf Port 1234 und geladenes Sprachmodell prüfen.')


def mint_test(job):
    """Prüft die installierten Programme mit generierten Daten, ohne das offene Projekt zu lesen."""
    lines=[f'{APP} · Mint {VERSION}', 'Lokaler Funktionstest', '']
    for tool in ('ffmpeg','ffprobe','ffplay'):
        job.check()
        if os.name=='nt' and tool=='ffplay' and not shutil.which(tool):
            lines.append('ffplay · im Windows-Test ausgelassen')
            continue
        version=run([binpath(tool),'-version'],10).decode('utf-8','replace').splitlines()[0].split()
        lines.append(tool+'   '+version[2][:35])
    with tempfile.TemporaryDirectory(prefix='saaross-test-') as td:
        src=Path(td)/'quelle.mp4'
        job.report(.03,'Erzeuge Prüfbild mit Testton …')
        job.encode(ff('-f','lavfi','-i','testsrc2=s=1280x720:r=30:d=2',
                      '-f','lavfi','-i','sine=frequency=340:duration=2','-af','volume=0.1',
                      '-c:v','libx264','-preset','veryfast','-c:a','aac',src),td,lambda a:None)
        m=probe(src)
        one=Clip(m,0,.8,fade=True,title='SaarOSS')
        two=Clip(m,1,1.9,volume=80,light=3)
        opts=[next(iter(SIZES)),RATE[0],TYPES[0],QUALITY[1],HW[0]]
        if not still(one,.4,320,180).startswith(b'\x89PNG'):raise Problem('Vorschaubild fehlt.')
        restored,options=restore(project([one,two],opts))
        if restored!=[one,two] or options!=opts:raise Problem('Fehler beim Öffnen der Schnittliste.')
        lines.append('Vorschau und Projektwiederherstellung   OK')
        dest=Path(td)/'film.mp4'
        name,count,_=export(restored,opts,dest,job)
        out=probe(dest)
        if count!=51 or not out.audio or out.codec!='h264':raise Problem('Bild- oder Tonprüfung fehlgeschlagen.')
        run(ff('-xerror',*source(str(dest)),'-f','null','-'))
        lines.extend([f'Encoder   {name}', 'MP4 mit Ton, 1280 × 720, 30 fps   OK','Zwei Schnitte, 51 Bilder dekodiert   OK'])
        job.check()
    return '\n'.join(lines+['','Temporäre Testdateien entfernt.'])

