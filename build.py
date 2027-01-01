#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Reproduzierbarer DEB-Bau ohne Rootrechte. Python 3.10+."""
from pathlib import Path
import tarfile, hashlib, io, os, sys, lzma, math, ast
ROOT=Path(__file__).resolve().parent
NAME='saaross-video-studio-pro-mint'
VER='0.1.0~alpha1-1'
ID='de.saaross.VideoStudioMint'
OUTPUT=f'{NAME}_{VER}_amd64.deb'
TIME=1798761600
def digest(b):return hashlib.sha256(b).hexdigest()
def btxt(txt):return txt.replace('\r\n','\n').encode('utf-8')
def archive(files):
    stream=io.BytesIO()
    with tarfile.open(fileobj=stream,mode='w',format=tarfile.GNU_FORMAT) as tar:
        dirs={'.'}
        for name in files:
            parts=name.split('/')
            for n in range(1,len(parts)):dirs.add('./'+'/'.join(parts[:n]))
        for folder in sorted(dirs):
            entry=tarfile.TarInfo(folder+'/');entry.type=tarfile.DIRTYPE;entry.mode=0o755
            entry.uid=entry.gid=0;entry.uname=entry.gname='root';entry.mtime=TIME;tar.addfile(entry)
        for name,(mode,content) in sorted(files.items()):
            entry=tarfile.TarInfo('./'+name);entry.size=len(content);entry.mode=mode
            entry.uid=entry.gid=0;entry.uname=entry.gname='root';entry.mtime=TIME;tar.addfile(entry,io.BytesIO(content))
    return lzma.compress(stream.getvalue(),preset=6)

def arblock(name,data):
    head=f'{name+"/":<16}{TIME:<12}{0:<6}{0:<6}{"100644":<8}{len(data):<10}'+chr(96)+'\n'
    assert len(head)==60
    return head.encode('ascii')+data+b'\n'*(len(data)%2)

def build(dst):
    app=ROOT/'app'
    payload={}
    def add(name,data,mode=0o644):
        assert name not in payload and not name.startswith('/') and '..' not in name
        payload[name]=(mode,btxt(data) if isinstance(data,str) else data)
    for f in ('engine.py','highlights.py','studio.py','Anleitung.html','icon.png'):
        raw=(app/f).read_bytes()
        if f.endswith('.py'):ast.parse(raw,feature_version=(3,10))
        if f.endswith(('.py','.html')):raw=raw.replace(b'\r\n',b'\n')
        add('usr/lib/'+NAME+'/'+f,raw)
    add('usr/bin/'+NAME,'''#!/bin/sh
exec /usr/bin/python3 -I -B -c "import sys; sys.path.insert(0, '/usr/lib/saaross-video-studio-pro-mint'); import studio; studio.main()" "$@"
''',0o755)
    add('usr/share/icons/hicolor/512x512/apps/'+ID+'.png',(app/'logo.png').read_bytes())
    add('usr/share/applications/'+ID+'.desktop',f'''[Desktop Entry]
Type=Application
Name=SaarOSS Video Studio Pro
GenericName=Videoeditor
Comment=Spielaufnahmen schneiden und als MP4 exportieren
Exec=/usr/bin/{NAME}
TryExec=/usr/bin/{NAME}
Icon={ID}
Terminal=false
StartupNotify=false
Categories=AudioVideo;Video;AudioVideoEditing;
Keywords=Videoschnitt;Gaming;Highlights;Encoder;FFmpeg;MP4;
''')
    add('usr/share/doc/'+NAME+'/copyright','''SaarOSS Video Studio Pro – Linux Mint Edition
Copyright © 2027 SaarOSS.de – Michael Nicola
Programmiert von ChatGPT (OpenAI)
Lizenz GPL-3.0-only
Die Bilder und Programmsymbole stammen aus SaarOSS Video Studio Pro RC4.
Der installierte Python-Quellcode enthält eine Übertragung der Gefechtserkennung aus Battle4.cs.
FFmpeg, Tk und Systemschriften werden separat durch die Paketverwaltung bezogen.

'''+(app/'LICENSE').read_text(encoding='utf-8-sig'))
    add('usr/share/doc/'+NAME+'/README.de',f'''SaarOSS Video Studio Pro für Linux Mint x64. Vorabversion 0.1.0 Alpha 1.
Hilfe über F1 oder /usr/lib/{NAME}/Anleitung.html
Installierter Quellcode unter /usr/lib/{NAME}/
Die App startet im normalen Benutzerkonto. Der Menüeintrag steht unter Multimedia.
''')
    size=sum(math.ceil(len(x[1])/1024) for x in payload.values())+24
    control=f'''Package: {NAME}
Version: {VER}
Architecture: amd64
Maintainer: Michael Nicola <MichaelNicola68@users.noreply.github.com>
Section: video
Priority: optional
Installed-Size: {size}
Depends: python3 (>= 3.10), python3-tk, ffmpeg (>= 7:4.4), fonts-dejavu-core, xdg-user-dirs, libglib2.0-bin, xdg-utils
Homepage: https://www.saaross.de/
Description: SaarOSS Video Studio Pro für Linux Mint (Alpha)
 Deutschsprachiger Videoeditor für lokale Aufnahmen mit Schnittliste,
 Highlight-Suche, Vorlauf, Nachlauf, Titel, Ton und MP4-Export.
 Die optionale Beratung kommuniziert nur mit lokalem LM Studio.
'''
    # Nur die drei Mint-Desktopvarianten und kompatible Linux-Mint-Ausgaben.
    pre='''#!/bin/sh
set -eu
case "$1" in
  install|upgrade)
    if [ ! -r /etc/os-release ] || ! grep -Eq '^ID="?linuxmint"?$' /etc/os-release; then
      echo "SaarOSS Video Studio Pro ist für Linux Mint x64 vorgesehen. Installation abgebrochen." >&2
      exit 1
    fi
    ;;
esac
exit 0
'''
    sums=''.join(hashlib.md5(data,usedforsecurity=False).hexdigest()+'  '+name+'\n' for name,(mode,data) in sorted(payload.items()))
    maint={'control':(0o644,btxt(control)),'preinst':(0o755,btxt(pre)),'md5sums':(0o644,btxt(sums))}
    out=b'!<arch>\n'+arblock('debian-binary',b'2.0\n')+arblock('control.tar.xz',archive(maint))+arblock('data.tar.xz',archive(payload))
    dest=Path(dst)/OUTPUT
    if dest.exists() and dest.read_bytes()!=out:raise FileExistsError('Für einen neuen Build ein leeres Zielverzeichnis angeben.')
    if not dest.exists():dest.write_bytes(out)
    print(dest,digest(out),len(out))
    return dest

if __name__=='__main__':build(sys.argv[1] if len(sys.argv)>1 else '.')

