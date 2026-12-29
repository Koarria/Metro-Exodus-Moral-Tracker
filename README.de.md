# Metro Exodus Enhanced Edition – Moral Tracker

**Version 1.0.0 Beta.** [Beta herunterladen](https://github.com/Koarria/Metro-Exodus-Moral-Tracker/releases/tag/v1.0.0-beta.1). Ein Ingame-HUD für die getestete Steam Enhanced Edition unter Windows x64 (DirectX 12). Kein Python, Zusatzprogramm, Webserver oder Internet während des Spielens nötig.

[English](README.md) · [Testversionen / GitHub Actions](https://github.com/Koarria/Metro-Exodus-Moral-Tracker/actions) · [Veröffentlichungen](https://github.com/Koarria/Metro-Exodus-Moral-Tracker/releases)

## OBS Edition (für Streamer)

[Eigenständige OBS Edition 1.0.0 Beta herunterladen](https://github.com/Koarria/Metro-Exodus-Moral-Tracker/releases/tag/obs-v1.0.0-beta.1) · [Anleitung und Quellcode](obs/README.md).

Für OBS ist nur die portable EXE nötig, nicht die Ingame-DLL. Zwei Live-Zähler und drei Textfelder sind einzeln ein-/ausblendbar und frei gestaltbar. Die lokale Browserquelle `http://127.0.0.1:8766/obs` übernimmt Änderungen automatisch. Beide Varianten können parallel laufen.

## Funktionen der Ingame-Mod

- Live-Moralpunkte, Gebietsziel und spoilerarme Prognose zum guten Ende.
- Automatische Kapitelerkennung; Kapitel-Ausgänge ohne Begleiternamen.
- Optional alle positiven, neutralen und negativen Aufgaben des aktuellen Moralgebiets in zwei Fenstern ohne Blättern.
- Farbige Aufgabenmarkierungen, soweit der Spielzustand eine Zuordnung ermöglicht.
- HUD-Position, Größe und Tasten einstellbar. Wiederherstellung des HUDs bei Änderungen der Grafikeinstellungen.

## Installation und Aktualisierung

1. Spiel vollständig schließen.
2. Deutsches (DE) oder englisches (EN) ZIP aus Releases bzw. während der Entwicklung aus den Actions-Testversionen laden und entpacken.
3. In Steam bei der Enhanced Edition über Verwalten → Lokale Dateien durchsuchen den Spielordner öffnen.
4. Vorhandene `dinput8.dll` sichern. Keine DLL einer anderen Mod überschreiben. Die Tracker-DLL und INI neben `MetroExodus.exe` kopieren. Beim Update die eigene alte Tracker-DLL ersetzen. Bestehende INI-Einstellungen können bleiben; bei älteren Testversionen `Diagnostics=0` setzen.
5. Spiel starten.

Deinstallation: Spiel schließen, ausschließlich die eigene `dinput8.dll` und `MetroExodusMoralTracker.ini` entfernen, ggf. den zuvor gesicherten Loader wiederherstellen. Optionale Diagnoseprotokolle können gelöscht werden. Spielstände müssen nicht verändert werden.

## Bedienung

| Taste | Funktion |
| --- | --- |
| F10 | Gesamtes HUD ein-/ausblenden |
| F11 | Hinweise ein-/ausblenden (Spoiler, standardmäßig verborgen) |
| F9 | Schnellladen im Spiel; bleibt frei |

Die `MetroExodusMoralTracker.ini` erlaubt unter `[Hotkeys]` zwei verschiedene Tasten (`ToggleHUD`, `ToggleHints`, z. B. F1–F24 außer F9, Buchstaben, Ziffern, PageUp). Unter `[HUD]` `Position=TopLeft` oder `TopRight` und `ScalePercent=100` (80–150). Änderungen werden nach Spielneustart wirksam. Die Hinweise werden bei erkannten Kapitel-/Spieler-/Ladewechseln verborgen.

## Kompatibilität und Einschränkungen

Unterstützt wird ausschließlich die geprüfte Steam Enhanced Edition mit SHA-256 der `MetroExodus.exe`:
`4cd2d25479ff0b574e89bcb0351f73028bf3a232762423a5a24a5b206170f572`.

Andere EXE-Versionen, die Original-Ausgabe und DLCs werden nicht unterstützt. Bei unbekannter EXE werden keine Moralwerte ausgewertet. Andere injizierte DLLs und Grafikkonfigurationen sind nicht garantiert kompatibel. Spieltests bisher unter Windows 11. Der automatische DX12-Test bei 1440p mit allen Taiga-Aufgaben ist in beiden Sprachvarianten bestanden; ein tatsächlicher 1440p-Spieltest steht noch aus. Die Beta-ZIPs sind die unveränderten M06-Testpakete einschließlich ihrer ursprünglichen Kandidaten-Dokumentation.

Der Punktestand wird aus dem Spiel ausgelesen; Punkte und Spielstände werden nicht verändert. Aufgabenmarkierungen können vereinzelt fehlen, uneindeutig sein oder beim Entladen von Skripten bzw. Neuladen verloren gehen. Grün: erledigt. Gelb: vermutlich/unklar. Rot: erkannter oder vermuteter Abzug. Stern: Details noch nicht vollständig bestätigt. Die Punktesumme ist unabhängig von der Aufgabenzuordnung. Das Ziel der Kaspischen Wüste ist als ungefähr gekennzeichnet, bis der Live-Zähler unabhängig bestätigt ist. Negative Kapitelausgänge und einzelne Auslöser sind noch nicht vollständig praktisch bestätigt. Die Enden-Prognose ist keine Garantie.

Die optionale lokale Diagnose ist mit `Diagnostics=0` standardmäßig deaktiviert. Keine Daten werden hochgeladen.

## Quellcode

Windows, MSVC x64, CMake 3.20+ und Git. Internet nur für Build-Abhängigkeiten MinHook v1.3.4 und Dear ImGui v1.91.9b. Der Inter-Font ist mitsamt Lizenz enthalten. Build-Anleitung siehe [englische README](README.md#build-from-source). GitHub Actions baut und testet beide Varianten und legt Build-Informationen und SHA-256-Prüfsummen bei.

Inoffizielle Fan-Mod, nicht mit den Spieleentwicklern oder Publishern verbunden. Keine Original-Spieldateien oder Spielstände werden mitgeliefert. Die jeweiligen Fremdkomponenten-Lizenzen bleiben gültig. Der Projektquellcode ist öffentlich einsehbar; eine allgemeine Weiterverbreitungslizenz wurde derzeit nicht erteilt.
