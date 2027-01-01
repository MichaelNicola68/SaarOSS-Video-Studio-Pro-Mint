<img src="app/logo.png" width="100" align="right" alt="SaarOSS Video Studio Pro">

# SaarOSS Video Studio Pro für Linux Mint

**0.1.0 Alpha 1 · Linux Mint x64 · Deutsch · GPL-3.0**

Schneide Spielaufnahmen auf deinem Linux-Mint-PC und exportiere sie als MP4. Das Studio verarbeitet die Videos lokal. Für den Einstieg reichen die beiden integrierten Testclips.

[Zur Vorabversion mit DEB und ZIP](https://github.com/MichaelNicola68/SaarOSS-Video-Studio-Pro-Mint/releases/tag/v0.1.0-alpha.1) · [Mitmachen](CONTRIBUTING.md) · [Selbst bauen](BAUEN.md) · [Prüfbericht](Pruefbericht.txt)

## Wer möchte die Mint-Ausgabe betreuen?

Wir suchen Menschen, die die Linux-Version langfristig pflegen möchten. Besonders hilfreich sind Erfahrungen mit Python und Tk, FFmpeg oder Debian-Paketen. Auch ein einzelner Test auf einem Mint-PC hilft weiter.

**Dein erster Beitrag kann fünf Minuten dauern.** Starte den Mint-Selbsttest, probiere die Filmvorschau mit Ton und melde über [Issues](https://github.com/MichaelNicola68/SaarOSS-Video-Studio-Pro-Mint/issues), welche Mint-Version, Desktopumgebung und Grafik du verwendest. Wer einen Bereich übernehmen möchte, kann sich dort ebenfalls vorstellen. [Hier stehen die ersten Aufgaben.](CONTRIBUTING.md)

Derzeit ist die laufende Betreuung offen. Es gibt keinen festen Zeitplan für Updates. Die [Windows-Ausgabe](https://github.com/MichaelNicola68/SaarOSS-Video-Studio-Pro) wird getrennt entwickelt.

## Installation ohne Terminal

1. Lade unter **Releases → Assets** die einzelne DEB-Datei oder das vollständige ZIP für Linux Mint x64 herunter. Das ZIP enthält zusätzlich Anleitung, Quellen, Bauanleitung, Tests und Prüfbericht. Entpacke es vollständig. Die automatisch erzeugten GitHub-Quellarchive enthalten keinen Installer.
2. Vergleiche die SHA-256-Prüfsumme mit der zum Download gehörenden Prüfsummendatei. Das Paket ist unsigniert. Bei einer Abweichung die Installation abbrechen.
3. Öffne das DEB per Doppelklick und bestätige **Paket installieren**. Für fehlende Abhängigkeiten wie FFmpeg und Tk braucht die Paketverwaltung Zugriff auf die eingerichteten Paketquellen.
4. Öffne im Mint-Menü **SaarOSS Video Studio Pro**. Beim ersten Start versucht das Programm, eine Desktop-Verknüpfung anzulegen. Wähle **Mint-Selbsttest** und dann **Testclips hinzufügen**. Die Anleitung erreichst du mit **F1**.

Zielsystem ist Linux Mint 22.x mit grafischer Sitzung auf Intel- oder AMD-Rechnern. Eine separate Grafikkarte ist optional. Wähle bei Treiberproblemen **H.264 → Nur CPU**. Grafikkartentreiber und das optionale LM Studio werden separat eingerichtet.

## Vom langen Spiel zum Highlight

- **Schneiden** – Anfang mit **I**, Ende mit **O** markieren und die Änderungen übernehmen. **S** teilt den Clip. **Strg+Z** macht einen Schnitt rückgängig.
- **Highlights finden** – Wähle eine Aufnahme aus und probiere 15 Sekunden Vorlauf, 8 Sekunden Nachlauf und eine Obergrenze von 10 Minuten. Das Battlefield-6-Profil sucht unter anderem nach Punkten und Beschuss. Alternativ gibt es „Bewegung & Ton“. Kontrolliere die Auswahl mit der Filmvorschau.
- **Exportieren** – Der Smart Encoder bietet H.264, HEVC und AV1. Automatisch prüft er NVENC, VAAPI und CPU. Die Verfügbarkeit hängt vom Rechner ab. Die technische Prüfung kontrolliert die Ausgabedatei. Es findet kein automatischer Upload statt.

## Stand der Alpha

Es gibt eine erste positive Rückmeldung zum Start unter Linux Mint. Ein vollständiger Test auf verschiedenen Mint-Desktops einschließlich Ton, Hardwarebeschleunigung, Aktualisierung und Deinstallation steht noch aus. Die [technischen Prüfungen](Pruefbericht.txt) dokumentieren den Stand vor dieser Rückmeldung.

Diese eigenständige Ausgabe verwendet eine Videospur mit zugehörigem Ton und ein eigenes Projektformat `.svmint`. Die Originaldateien müssen an ihrem Speicherort bleiben. Mehrspurschnitt, Windows-Projektimport, Bildschirmaufnahme, Whisper-Untertitel, H.266 und YouTube-Direktupload sind noch nicht enthalten. Verwende zunächst Kopien und sichere deine Projekte.

## Datenschutz und Rückweg

Die optionale LM-Studio-Beratung übermittelt erst nach Bestätigung technische Exportdaten an einen lokal laufenden Server auf Port 1234. Der Server kann Anfragen protokollieren. Bilder, Ton, Dateinamen und Pfade werden für diese Beratung nicht gesendet.

Zum Entfernen in der Anwendungsverwaltung nach `saaross-video-studio-pro-mint` suchen. Persönliche Projekte, Wiederherstellungsdaten, Testclips und eine eventuell erzeugte Verknüpfung bleiben im Benutzerkonto. Für den Rückweg eine zuvor gesicherte, geprüfte DEB-Version verwenden.

[SaarOSS.de](https://www.saaross.de/) – Michael Nicola · Programmiert von ChatGPT (OpenAI) · [GPL-3.0](LICENSE)
