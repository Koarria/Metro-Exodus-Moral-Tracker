# Metro Exodus Enhanced Edition – Moral Tracker

A **read-only in-game moral tracker** for the Windows x64 Steam Enhanced Edition of Metro Exodus (DirectX 12). No Python, external program, web server or internet connection is required to use it.

**Version 1.0.0 Beta.** German and English builds share the same logic. [Download the beta release](https://github.com/Koarria/Metro-Exodus-Moral-Tracker/releases/tag/v1.0.0-beta.1).

[Deutsch](README.de.md) · [Test builds / GitHub Actions](https://github.com/Koarria/Metro-Exodus-Moral-Tracker/actions) · [Releases](https://github.com/Koarria/Metro-Exodus-Moral-Tracker/releases)

## OBS Edition (for streaming)

[Download the standalone OBS Edition 1.0.0 Beta](https://github.com/Koarria/Metro-Exodus-Moral-Tracker/releases/tag/obs-v1.0.0-beta.1) · [Setup and source](obs/README.md).

The OBS version requires only its portable EXE, not the in-game DLL. It provides two live counters, three editable texts, independent visibility and configurable styling at a fixed local browser-source URL: `http://127.0.0.1:8766/obs`. Settings update live. Both variants can run together.

## In-game mod features

- Live moral points, regional point targets and a spoiler-minimized good-ending forecast.
- Automatic chapter detection. Chapter outcomes are displayed without character names.
- Optional chapter-specific hints: all positive/neutral tasks and negative events in two panels without paging.
- Color-coded completion and deductions wherever the available game data allows identification; unknown, ambiguous or unloaded events may not be marked.
- Adjustable HUD position, size and keys. Rendering recovers from graphics/swapchain changes.

## Install / update

1. Close the game.
2. Download the **English** (EN) or **German** (DE) ZIP from the release (or the matching test artifact in Actions during development). Extract it.
3. Find the Enhanced Edition installation directory using Steam's **Manage → Browse local files**.
4. Back up any existing `dinput8.dll`. Do not overwrite another mod's loader. Copy the tracker DLL and INI next to `MetroExodus.exe`. To upgrade this tracker, replace its DLL; you may keep your INI preferences. Set `Diagnostics=0` in older INIs to disable test logs.
5. Start the game.

Uninstall: close the game and remove only this mod's `dinput8.dll` and `MetroExodusMoralTracker.ini`; restore a backed-up loader if applicable. Optional diagnostic logs can also be deleted. No game save changes are required.

## Controls

| Key | Action |
| --- | --- |
| F10 | Toggle the entire HUD |
| F11 | Toggle chapter hints (spoilers; hidden by default) |
| F9 | Game quickload; reserved for the game |

Edit `MetroExodusMoralTracker.ini` while the game is closed:

- `[Hotkeys]` → `ToggleHUD`, `ToggleHints`: F1–F24 (except F9), letter/number or supported named keys such as PageUp; two distinct keys.
- `[HUD]` → `Position=TopLeft` or `TopRight`; `ScalePercent=100` (80–150).
- `[Development]` → `Diagnostics=0` (default); set to 1 only when troubleshooting. Local logs are not uploaded.
- Restart the game to apply changes. Hints reset to hidden on recognized chapter/player/loading transitions.

## Compatibility and limitations

Only the tested Steam Enhanced Edition executable is supported. SHA-256 of `MetroExodus.exe`:
`4cd2d25479ff0b574e89bcb0351f73028bf3a232762423a5a24a5b206170f572`.

The original edition, other executable builds and DLC are not supported. The mod refuses to interpret an unrecognized executable. Compatibility with other injected DLLs or graphics systems is not guaranteed. Live testing has been on Windows 11 / Steam Enhanced Edition.

The tracker reads the game's signed moral ledger; it does not change points or save files. Task marks are inferred from known script states and points, and may be missing, ambiguous or lost when scripts are unloaded or a checkpoint is reloaded. Green means completed; yellow means likely/unclear; red indicates a detected or likely deduction. An asterisk marks details not fully verified. Point totals do not depend on task attribution. The Caspian target is shown as approximate until the live regional counter is independently verified. Negative chapter outcomes and some event triggers remain incompletely validated. The good-ending forecast is guidance, not a guarantee.

## Build from source

Windows, MSVC x64 and CMake 3.20+ with Git available; internet access only for downloading build dependencies. Pinned release tags: MinHook v1.3.4 and Dear ImGui v1.91.9b. Inter font data is included with its SIL OFL license. Third-party notices are bundled in output packages.

```powershell
cmake -S . -B build-en -A x64 -DMETRO_LANGUAGE=EN
cmake --build build-en --config Release --parallel
ctest --test-dir build-en -C Release --output-on-failure
```

Use `-DMETRO_LANGUAGE=DE` and a separate build directory for German. The DLL is in the build directory's `Release` folder. GitHub Actions builds both languages, runs regression and DX12 WARP smoke tests and creates artifacts with SHA-256 and source commit information. WARP checks are not a substitute for in-game testing. Both language variants passed the automated 1440p Taiga stress layout test, but actual 1440p in-game testing is still outstanding. The public beta ZIPs preserve the exact tested M06 artifacts, including their original candidate documentation.

This is an unofficial fan-made mod and is not affiliated with the game developers or publishers. No game executable, original game assets or saves are distributed. Third-party code and fonts retain their respective licenses. The original project source is publicly viewable; no general redistribution license is granted at this time.
