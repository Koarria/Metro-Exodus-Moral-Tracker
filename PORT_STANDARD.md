# Standard Edition port — P03 (development)

Status: 2027-01-02. Based on the existing M06 Enhanced Edition branch. Not a public release or a claim of live compatibility. One separate Standard-only Ingame build per language. The public Enhanced DLL and OBS Edition stay untouched.

## Verified static findings

- Both supplied executables independently match their respective signed-ledger/level/achievement access layouts. Standard vs. Enhanced RVAs: level root 0x175fa28 / 0x1696ce0, string pool 0x175f140 / 0x1696410, achievement root 0x175f9d0 / 0x1696cd0; player getter vtable slots +0x848 / +0x860, ledger +0x3298 / +0x3668. The signed int32 points + uint32 string handle record has stride 8 in both editions.
- The four supplied effective patch_04 records were extracted and checked. Volga (32,048,224 bytes) and Taiga (27,244,205 bytes) have the same final point checks as Enhanced: >=1 and >=16. The Caspian (36,353,736 bytes) has the same 87-node / 117-edge central moral graph and reference counter starting at 70, compared against zero; base-level value 80 does not apply to the patched level. The Finale record (3,344,111 bytes) contains the companion outcome / ending logic.
- The 26 existing regional task graph fingerprints were individually compared against the effective Standard level files. 20 have matching structural sequences; six were adapted (farm, three camps, trap, bandit rescue). The removed farm edge leads to an activity-end signal; the death receiver to locker and independent objective route remain present in both versions. The Caspian shared counter/award graph was separately compared.
- Standard graph registry RVA 0x1634d30, with independent vtables and callback mapping. Graph membership, named signals, field layouts, edge targets and callbacks are checked. The Enhanced rules and registry remain separate. The task reader requires stable successive observations and matching points before emitting task marks.

## Runtime scope and uncertainty

- Standard uses the same HUD, F10/F11, signed ledger, chapter targets and task list as Enhanced. Regional task marks remain conservative (likely rather than confirmed); Caspian requires exact reconciliation with the actual regional counter and event ledger. The established Enhanced marks are unchanged.
- Standard companion outcome access uses the independently verified memory layout. Short marker names and state lifetimes still need live confirmation; absence of a marker for a prior chapter is therefore treated as unknown, not failure. This does not claim that every end-of-chapter marker is validated.
- No whole-executable hash or exact version-string lock. Structural code and pointer checks select the correct layout and reject unknown/ambiguous layouts. An update that leaves these structures intact may work without a mod update.
- No runtime diagnostics, log file output, or diagnostic option in the regular DLL. No original game executables or game data are bundled.
- DX12 only in this stage. DirectX 11, other storefronts and DLC are not validated.

## Verification before public release

Automated tests cover both profiles, signed ledger rollover/rollback, chapter targets, stale/mismatched graph states, malformed data, wrong-edition rejection, and regional task attribution with independently separated synthetic fixtures. Windows CI builds both Standard-only language variants and runs DX12 WARP HUD tests (including Standard hints, nested/repeated resize and shared renderer regression). Static and synthetic tests cannot replace a live engine check.

Recommended minimal real-game test: repeat the same Taiga intro through the rescue cutscene with the isolated P03 Standard DLL. If it succeeds, verify the HUD is still visible and, if convenient, a nearby moral event. No new Enhanced test is required because its published DLL is unchanged. If P03 crashes, retry that scene once without the mod to distinguish a vanilla crash before making a targeted diagnostic build.

## P03 crash investigation

User report: Taiga loads and the P02 display looks correct; the game crashes during the rescue cutscene following the train crash. The supplied dump matches the Standard executable's PE image size and timestamp. Exception 0xC0000005 at game RVA 0x2A1877 reads address zero: an output pointer for IDXGISwapChain::GetBuffer is null. The caller at RVA 0x2AF74A obtains the backbuffer and subsequently dereferences it; enclosing renderer rebuild RVA 0x2AEE40 calls ResizeBuffers via RVA 0x2AED8A before the GetBuffer loop. The dump does not contain the HRESULT or proof of the cause of the null pointer. Steam overlay is loaded, but no causal attribution follows from that.

P03 adds a guarded hook to the verified original renderer rebuild entry, Standard only. The original game function is called unchanged with the same argument. The outer transition suspends HUD submissions, retires GPU work (bounded wait, no per-frame blocking), and drops the mod's backend before the game rebuilds the buffers; nested DXGI transitions retain the suspension. After the outer transition, a short cooldown prevents early HUD recreation. Failure to install the verified guard leaves rendering disabled; if GPU work cannot retire within five seconds, further HUD drawing is suspended rather than reusing unsafe resources. The hook is not a game-code bugfix or proof that the crash will not recur. No diagnostics/logging in this regular DLL.
