# SaarOSS Video Studio Pro für Linux Mint

Der Quellcode steht unter GPL-3.0. Der Lizenztext liegt in app/LICENSE. Die gemeinsame Programmlogik nutzt Python 3.10 oder neuer. FFmpeg einschließlich ffprobe und ffplay, Tk, die Schrift DejaVu Sans und die XDG-Werkzeuge stellt die Distribution bereit. Für die grafischen Tests ist eine aktive Desktopsitzung nötig.

## Lokaler Nachbau

Im Projektstamm (im Download-ZIP im Ordner Quellcode) ohne Administratorrechte ausführen.

    python3 build.py

Das DEB entsteht in diesem Verzeichnis. Ein vorhandener, abweichender Build wird nicht überschrieben. Das Programm selbst wird über das DEB installiert.

## Entwicklerprüfungen

    python3 tests/functional.py
    python3 tests/desktop.py

Die Tests verwenden temporäre Medien und benötigen für die Codec-Prüfungen eine FFmpeg-Ausgabe mit H.264, HEVC und AV1. Für einen Test der installierten App den Knopf „Mint-Selbsttest“ verwenden.
