# Standard Edition port — P01 (development)

Status: 2027-01-02. Based on the existing M06 Enhanced Edition branch. Not a public release or a claim of in-game compatibility.

## Scope

- Same DE/EN Ingame DLL, independent memory layouts; no change to the standalone OBS Edition.
- Runtime whole-executable SHA-256 lock removed. Exact code checks distinguish the layouts. Unknown/ambiguous layouts fail closed; an update that changes the checked code/addresses may still require a new profile.
- Standard Edition: raw signed moral ledger, chapter name, gained/lost totals only. Existing Enhanced thresholds, graph reader, task displays and ending forecast remain unchanged. No Standard task/ending predictions until current patched scripts and live observations have been checked.
- The production DLL has no diagnostic logger, diagnostic INI option or log file output.
- DX12 only in this stage. DirectX 11 is separate future work.

## Static analysis

The two provided executable samples independently matched all 17 signatures of their respective profiles (zero matches for the other profile). Signed int32 points + uint32 string handle, 8-byte stride in both; vector header capacity/count at +8/+10.
Standard vs. Enhanced RVAs: root 0x175fa28 / 0x1696ce0, string pool 0x175f140 / 0x1696410, achievement root 0x175f9d0 / 0x1696cd0; player getter vtable slots +0x848 / +0x860, ledger +0x3298 / +0x3668. The Standard signed sum/check and string/achievement access paths were independently examined.

The provided base-level scripts decompress successfully. Volga and Taiga base versions contain final checks at 1 and 16 respectively; Caspian's base central graph contains a different counter class with serialized value 80 instead of the Enhanced remaining-points counter starting at 70. This is not a verified target for the installed game: the patch indexes show all four relevant levels are replaced by patch_04. The graph structures and offsets also differ from EE; reusing EE graph offsets is unsafe.

## Remaining verification

1. Extract the four effective level.bin records from patch_04 (Volga, Caspian, Taiga, Finale).
2. Compare the patched moral award, outcome and achievement graphs; derive Standard graph runtime layout and matching fingerprints independently.
3. Build and run the Windows x64 tests in both languages; existing portable regressions (including the new fixture tests) passed locally. The Windows WARP test includes a Standard HUD smoke test but was not run locally.
4. Actual DX12 game test of each edition: startup, chapter detection, points, reload, transition, F10; afterward validate Standard goal/hints, positive and negative outcomes. DX11 and other storefronts remain untested.

No game executables or game data are included.
