# Metro Exodus OBS Edition 1.0.0 Beta (O01)

A standalone browser-source utility for OBS Studio and Metro Exodus Enhanced Edition (Steam, Windows x64, supported game build).

- Five independently visible fields: three custom texts, regional moral points / target, and positive chapter outcomes / 3.
- Live text, visibility and style changes without changing the OBS URL.
- Adjustable font, size, color, outline, weight, shadow, spacing and alignment. Transparent background.
- Settings persist locally. Read-only game access; no game files or saves are modified.
- Portable EXE with bundled Python. The in-game mod is optional and remains a separate download.

## Setup / Einrichtung

1. Extract the ZIP and run `Metro_Exodus_OBS.exe`.
2. Add a Browser source in OBS (not a local file).
3. URL: **http://127.0.0.1:8766/obs**. Start with width **1280**, height **160**; adjust for long text / large fonts.
4. Keep the EXE running during the stream. Change the configuration in the EXE; OBS updates automatically.

Die URL bleibt bei jeder Änderung gleich. Der Server lauscht ausschließlich auf 127.0.0.1. Die Ingame-Mod ist für diese Variante nicht erforderlich. Alle Einstellungen bleiben nach einem Programmneustart erhalten. 

Outside the three moral regions the first counter displays dashes. The Caspian target is approximate; the tracker reads positive chapter markers from the current save, not account-wide Steam stats. Unrecognized or unstable game data displays placeholders. Only the tested Steam Enhanced Edition executable is supported. The configuration UI is German; all three overlay texts are freely editable.

## Verification

This ZIP is byte-for-byte the O01 test artifact the project owner successfully tested in-game and with OBS. No rebuild or binary modification was performed.
- [Windows build and automated tests](https://github.com/Koarria/Metro-Exodus-Moral-Tracker/actions/runs/52527427890)
- [Exact source revision](https://github.com/Koarria/Metro-Exodus-Moral-Tracker/tree/f7b4cb0be99a6a4b49ce21b56e70f79a760ff097/obs)
- SHA-256 of the ZIP: `4bc1c4c6b632509c060cd462bee56695719e8980b073b7217fec9a94074047ba`
- The archive includes the original O01 build metadata, documentation and EXE checksum.

An unofficial fan-made tool. No original game assets are distributed. Unsigned executable; a security warning is possible.
