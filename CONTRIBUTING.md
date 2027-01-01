# Die Linux-Mint-Ausgabe mitgestalten

Für die Mint-Version suchen wir Mitentwicklerinnen und Mitentwickler sowie Menschen, die regelmäßig Pakete testen, Fehler einordnen oder die Betreuung übernehmen möchten. Du kannst mit einem einzelnen Beitrag anfangen.

## Erste Aufgaben

| Bereich | Was hilft als erster Beitrag? | Woran erkennen wir den Erfolg? |
| --- | --- | --- |
| Mint mit Onboard-Grafik | Testclips mit „Automatisch“ und „Nur CPU“ exportieren | Encoder, Dauer, Bild und Ton beider Ausgaben sind dokumentiert |
| Paketinstallation | Auf einem Testsystem Installation und Deinstallation prüfen | Abhängigkeiten, Menü, Symbol und Erhalt eigener Projekte sind geprüft |
| Oberfläche | Cinnamon, MATE oder Xfce mit unterschiedlicher Skalierung testen | Schaltflächen bleiben erreichbar und die Timeline lässt sich bedienen |
| Wiedergabe | Einen stummen Clip mit einem Clip mit Ton kombinieren | Ton und Bild bleiben im Übergang synchron |
| Pflege | Offene Meldungen nachvollziehen, kleine Fehler beheben oder neue Pakete prüfen | Ein reproduzierbarer Test und ein geprüfter Änderungsvorschlag liegen vor |

## So meldest du dich

Öffne ein [Issue im Mint-Projekt](https://github.com/MichaelNicola68/SaarOSS-Video-Studio-Pro-Mint/issues). Wenn du einen Bereich betreuen möchtest, nenne ihn und beschreibe kurz, womit du starten willst. Eine öffentliche Kontaktadresse ist dafür nicht nötig. Beiträge sind auch über einen eigenen Fork und Pull Requests möglich. Eine Rolle im Projekt wird gesondert vereinbart.

Bei einem Fehler helfen uns diese Angaben.

- Mint-Version, Desktop, Grafikkarte, Treiber und Programmversion
- Gewählter Encoder, Auflösung und Bildrate
- Schritte zum Nachstellen mit den integrierten Testclips
- Erwartetes und beobachtetes Verhalten
- Auf Wunsch der zuvor kontrollierte Bericht aus dem Mint-Selbsttest

Bitte keine privaten Aufnahmen, Anmeldedaten, persönlichen Pfade oder ungeprüften Protokolle veröffentlichen. Sicherheitsprobleme bitte vertraulich über die Kontaktmöglichkeiten auf [SaarOSS.de](https://www.saaross.de/) melden.

## Eine Änderung einreichen

1. Erstelle einen Fork und einen eigenen Branch auf Basis von `main`.
2. Beschränke die Änderung auf ein nachvollziehbares Problem. Nenne betroffene Projektdateien und beschreibe den Rückweg bei Änderungen am Datenformat.
3. [Baue das Paket und führe die Tests aus.](BAUEN.md) Nutze einen frischen Ausgabeordner. Installiere Testpakete in einer getrennten Testumgebung.
4. Öffne einen Pull Request. Beschreibe, was du auf welcher Plattform tatsächlich geprüft hast und was offen geblieben ist. Ergänze bei Bedarf die deutsche Hilfe und die Tests.

Der Code steht unter der GPL-3.0. Bitte nur eigene oder kompatibel lizenzierte Beiträge einreichen. Testvideos, erzeugte Pakete und persönliche Einstellungen gehören nicht in die Versionsverwaltung.
