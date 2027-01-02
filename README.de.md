# Metro Exodus – Moral Tracker

**Version 1.0.0 Beta.** [Beta herunterladen](https://github.com/Koarria/Metro-Exodus-Moral-Tracker/releases/tag/v1.0.0-beta.1). Ein Ingame-HUD für Metro Exodus unter Windows x64 (DirectX 12). Die veröffentlichte Beta unterstützt die Steam Enhanced Edition; dieser Entwicklungszweig baut eine separate Test-DLL ausschließlich für die normale Edition. Kein Python, Zusatzprogramm, Webserver oder Internet während des Spielens nötig.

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
3. In Steam bei der normalen Edition über Verwalten → Lokale Dateien durchsuchen den Spielordner öffnen.
4. Vorhandene `dinput8.dll` sichern. Keine DLL einer anderen Mod überschreiben. Die Tracker-DLL und INI neben `MetroExodus.exe` kopieren. Beim Update die eigene alte Tracker-DLL ersetzen. Bestehende INI-Einstellungen können bleiben.
5. In der normalen Edition DirectX 12 auswählen und das Spiel starten.

Deinstallation: Spiel schließen, ausschließlich die eigene `dinput8.dll` und `MetroExodusMoralTracker.ini` entfernen, ggf. den zuvor gesicherten Loader wiederherstellen. Spielstände müssen nicht verändert werden.

## Bedienung

| Taste | Funktion |
| --- | --- |
| F10 | Gesamtes HUD ein-/ausblenden |
| F11 | Hinweise ein-/ausblenden (Spoiler, standardmäßig verborgen) |
| F9 | Schnellladen im Spiel; bleibt frei |

Die `MetroExodusMoralTracker.ini` erlaubt unter `[Hotkeys]` zwei verschiedene Tasten (`ToggleHUD`, `ToggleHints`, z. B. F1–F24 außer F9, Buchstaben, Ziffern, PageUp). Unter `[HUD]` `Position=TopLeft` oder `TopRight` und `ScalePercent=100` (80–150). Änderungen werden nach Spielneustart wirksam. Die Hinweise werden bei erkannten Kapitel-/Spieler-/Ladewechseln verborgen.

## Kompatibilität und Einschränkungen

**Entwicklungsstand P03 – ausschließlich normale Edition, keine öffentliche Veröffentlichung.** Die Enhanced-DLL aus der bisherigen Veröffentlichung bleibt unverändert. P02 zeigte beim ersten Taiga-Test die korrekten Werte; während der Zwischensequenz trat ein Absturz beim Neuaufbau der DirectX-12-Bildpuffer auf. P03 schützt den gesamten bekannten Grafik-Neuaufbau vor parallelen HUD-Zugriffen und wartet beim Übergang auf bereits eingereichte HUD-Arbeit. Der Fix ist im Spiel noch nicht bestätigt. Die aktuellen Patch-04-Skripte der normalen Edition bestätigen die Kapitelziele: Wolga 1, Wüste 70, Taiga 16. Aufgabenmarkierungen bleiben konservativ; fehlende Begleitermarker gelten nicht als Fehlschlag. DirectX 12 ist erforderlich. DirectX 11, andere Shop-Versionen und DLCs sind nicht geprüft. Die OBS Edition bleibt unverändert.

Die normale DLL verwendet nur das Standard-Speicherprofil. Kein fester SHA-256-Hash der EXE. Sicherheitsprüfungen schützen Speicherzugriffe und den spezifischen Grafik-Übergang; wenn ein Update diese Strukturen ändert, wird kein unsicheres HUD aktiviert. Die reguläre Mod enthält keine Laufzeit-Diagnoseprotokollierung. Siehe [Portierungsstand](PORT_STANDARD.md).

Der Punktestand wird aus dem Spiel ausgelesen; Punkte und Spielstände werden nicht verändert. Aufgabenmarkierungen können vereinzelt fehlen, uneindeutig sein oder beim Entladen von Skripten bzw. Neuladen verloren gehen. Grün: erledigt. Gelb: vermutlich/unklar. Rot: erkannter oder vermuteter Abzug. Stern: Details noch nicht vollständig bestätigt. Die Punktesumme ist unabhängig von der Aufgabenzuordnung. Das Ziel der Kaspischen Wüste ist als ungefähr gekennzeichnet, bis der Live-Zähler unabhängig bestätigt ist. Negative Kapitelausgänge und einzelne Auslöser sind noch nicht vollständig praktisch bestätigt. Die Enden-Prognose ist keine Garantie.

## Quellcode

Windows, MSVC x64, CMake 3.20+ und Git. Internet nur für Build-Abhängigkeiten MinHook v1.3.4 und Dear ImGui v1.91.9b. Der Inter-Font ist mitsamt Lizenz enthalten. Build-Anleitung siehe [englische README](README.md#build-from-source). GitHub Actions baut und testet beide Varianten und legt Build-Informationen und SHA-256-Prüfsummen bei.

Inoffizielle Fan-Mod, nicht mit den Spieleentwicklern oder Publishern verbunden. Keine Original-Spieldateien oder Spielstände werden mitgeliefert. Die jeweiligen Fremdkomponenten-Lizenzen bleiben gültig. Der Projektquellcode ist öffentlich einsehbar; eine allgemeine Weiterverbreitungslizenz wurde derzeit nicht erteilt.
