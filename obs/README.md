# Metro Exodus – OBS (O01 test)

Standalone Windows x64 browser-source utility for **Metro Exodus Enhanced Edition (Steam)**, for the game build supported by the Ingame Mod. Python is bundled in the portable EXE. No game files are changed; the game process is read only. The Ingame Mod is not required and may run separately.

## Einrichtung / Setup

1. ZIP entpacken und `Metro_Exodus_OBS.exe` starten. Das Programm während des Streams geöffnet lassen.
2. In OBS eine neue **Browserquelle** anlegen. „Lokale Datei“ nicht aktivieren.
3. URL: **http://127.0.0.1:8766/obs**. Als Startwert Breite 1280, Höhe 160 verwenden (bei langen Texten/großer Schrift anpassen).
4. Texte, Häkchen und Gestaltung in der EXE ändern. Die OBS-Quelle aktualisiert sich automatisch. Dieselbe URL bleibt gültig. Keine neue URL kopieren und kein manuelles Aktualisieren nötig.
5. Die Einstellungen werden automatisch in `%LOCALAPPDATA%/MetroExodusMoralTracker/obs-settings.json` gespeichert.

Die fünf unabhängig ein-/ausblendbaren Felder: Text 1 | aktuelle Moralpunkte / Gebietsziel | Text 2 | positive Kapitel-Ausgänge / 3 | Text 3. Leere Texte belegen keinen Platz. Schriftart, Größe, Farbe, Fett, Kontur (Farbe/Stärke), Schatten, Abstand und horizontale Ausrichtung sind konfigurierbar. Transparenter Hintergrund. „Im Browser öffnen“ zeigt die echte Browserquelle; die kleine Vorschau in der EXE verwendet Beispielwerte und eine vereinfachte Darstellung.

Die Zielwerte entsprechen der bisherigen Analyse: Wolga 1, Kaspische Wüste ca. 70 (noch nicht endgültig validiert), Taiga 16. Außerhalb dieser drei Gebiete wird —/— angezeigt. Der zweite Zähler verwendet positive Kapitel-Marker aus dem aktuellen Spielstand, nicht Steam-Profil-Erfolge. Unlesbare Werte werden als Striche dargestellt. Beim Laden wird kurz gewartet, um alte Werte nicht dem neuen Gebiet zuzuordnen. Optional bleibt der Browserinhalt ohne Spielverbindung komplett unsichtbar.

Die Quelle lauscht ausschließlich auf IPv4-Loopback (127.0.0.1), nicht im LAN/Internet. Keine externen Anfragen und keine Änderung von Spiele-/Speicherständen durch den Tracker. Die EXE muss bereits laufen, wenn OBS die Quelle erstmals öffnet. Bei einem Neustart des Programms aktualisiert sich eine bereits geladene Quelle wieder, sobald der Server erreichbar ist.

## Build from source

On a Windows x64 system with Python 3.13:
```powershell
cd obs
python -m pip install --only-binary=:all: pyinstaller==6.22.3
python -m unittest -v test_obs
python obs_app.py --self-test
python build_obs.py
```
The resulting portable EXE is in `obs/dist`. The GitHub Actions workflow runs the tests, builds the EXE, runs its frozen self-test, and uploads the ZIP artifact. An additional browser smoke test uses Playwright and Microsoft Edge, neither of which is a runtime dependency of the EXE.
