# Oblivion Remastered Windows Modding Reference

## Local paths

Game Pass install root observed in this lane:

- Binary folder: `D:\XboxGames\The Elder Scrolls IV- Oblivion Remastered\Content\OblivionRemastered\Binaries\WinGDK`
- Data folder: `D:\XboxGames\The Elder Scrolls IV- Oblivion Remastered\Content\OblivionRemastered\Content\Dev\ObvData\Data`
- Plugin list: `D:\XboxGames\The Elder Scrolls IV- Oblivion Remastered\Content\OblivionRemastered\Content\Dev\ObvData\Data\Plugins.txt`
- UE4SS mod list: `D:\XboxGames\The Elder Scrolls IV- Oblivion Remastered\Content\OblivionRemastered\Binaries\WinGDK\ue4ss\Mods\mods.txt`
- UE4SS mods folder: `D:\XboxGames\The Elder Scrolls IV- Oblivion Remastered\Content\OblivionRemastered\Binaries\WinGDK\ue4ss\Mods`
- Mod archive store: `H:\Eddie\Downloads\Game Mods\Oblivion Remastered Mods`
- Artifact folder used in this lane: `%USERPROFILE%\Downloads\codex-artifacts\2026-05-04-oblivion-fixes`

## Current learned load-order pattern

Known-good recovery base:

```text
Oblivion.esm
DLCBattlehornCastle.esp
DLCFrostcrag.esp
DLCHorseArmor.esp
DLCMehrunesRazor.esp
DLCOrrery.esp
DLCShiveringIsles.esp
DLCSpellTomes.esp
DLCThievesDen.esp
DLCVileLair.esp
Knights.esp
AltarESPMain.esp
AltarDeluxe.esp
AltarESPLocal.esp
Unofficial Oblivion Remastered Patch.esp
```

All-except-Naiad test profile from the gate-exit CTD lane:

```text
Oblivion.esm
DLCBattlehornCastle.esp
DLCFrostcrag.esp
DLCHorseArmor.esp
DLCMehrunesRazor.esp
DLCOrrery.esp
DLCShiveringIsles.esp
DLCSpellTomes.esp
DLCThievesDen.esp
DLCVileLair.esp
Knights.esp
AltarESPMain.esp
AltarDeluxe.esp
AltarESPLocal.esp
Unofficial Oblivion Remastered Patch.esp
ConfrontKingFix.esp
OC_Maid_Dress.esp
CoSAIOA.esp
```

`NaiadTravelers.esp` remained disabled in that profile because Eddie suspected it and a broad quarantine allowed gate exit.

UE4SS ordered profile used there:

```text
RaceMenuUtilities: 1
NaturalBodyMorph: 1
BFM_AnimFramework: 1
Immersive Movement: 1
TesSyncMapInjector: 1
FemaleLocomotion: 1
```

## Specific lessons from this thread

- Do not call an archive missing until both `%USERPROFILE%\Downloads` and `H:\Eddie\Downloads\Game Mods\Oblivion Remastered Mods` are checked.
- Do not rely on screenshot local paths through the image tool; map `%USERPROFILE%\Videos\Captures` to `<wsl-user-videos>/Captures` only for viewing.
- RMU core can work from in-game terminal while the `H` hotkey still fails; treat those as separate acceptance tests.
- For RMU load order, if using `mods.txt`, remove `enabled.txt` from ordered UE4SS mods when the mod author instructs that.
- Body fixes require avoiding duplicate body presets/replacers; one active body preset at a time.
- Maid outfit availability required both plugin activation and the injector/support path.
- Chameleon on Sneak used `CoSAIOA.esp` and `MagicLoader\MagicLoader.json`; verify the JSON points to the correct ESP.
- Gate/portal CTD isolation should be profile-based: recovery base, then restore groups one at a time.
- In-game frame limiter plus frame generation can produce misleading locked/variable FPS behavior; don't blame mods without proving it.
- Windows GPU preference changes may not hard-pin a game to the intended GPU. Keep GPU routing separate from mod activation unless the mod changes renderer/config files.

## Lydia in Cyrodiil reference

Current Nexus page checked: https://www.nexusmods.com/oblivionremastered/mods/4288

Known current version from Nexus crawl: `1.5`, last updated 2025-06-17.

Install contract from mod page:

- Requires UE4SS TesSyncMapInjector; keep that UE4SS mod installed and updated before enabling Lydia.
- Extract `dk_HousecarlLydia.esp`, `sound`, and `Sync Map` into:
  `D:\XboxGames\The Elder Scrolls IV- Oblivion Remastered\Content\OblivionRemastered\Content\Dev\ObvData\Data`
- Add `dk_HousecarlLydia.esp` to `Plugins.txt` in the same Data folder.
- Start condition: complete Bruma Gate; the recruit quest should begin a short while after.
- Crash note from page/posts: if crashes occur and Deluxe edition is not active, verify `AltarDeluxe.esp` placement according to the author's current guidance before blaming unrelated mods.

Local search note from 2026-05-05:

- Bounded archive search of `H:\Eddie\Downloads\Game Mods\Oblivion Remastered Mods` and `%USERPROFILE%\Downloads` found no local Lydia archive, no `dk_HousecarlLydia.esp`, and no mod id `4288` archive.
- The only local follower-related archive hit was `BetterDarkBrotherHoodFollowers-2525-1-1746657142.7z`, which is not Lydia.
