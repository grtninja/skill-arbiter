---
name: game-modding-windows
description: Install, update, troubleshoot, and profile Windows PC game mods with Nexus-style archives, load-order files, UE4SS/OBSE/ASI loaders, Unity/Unreal engine tooling, character/body/hair/armor mods, crash isolation, and Windows-first game path handling. Use for Oblivion Remastered, Skyrim, Space Engineers, Unity/Unreal modding, mod packs, companion mods, RaceMenu, NBO/body presets, plugins.txt, mods.txt, Engine.ini, GPU/performance interactions, or downloaded game mod archives.
---

# Game Modding Windows

Use this skill for local Windows game modding work. It exists because game modding is not generic file copying: it mixes mod-loader contracts, game-engine paths, load order, body/preset layering, live-process safety, current mod pages, and crash/performance validation.

## Authority and path contract

1. Eddie's explicit request and live game behavior are the acceptance gate.
2. Windows game installs and Windows user folders are canonical. WSL may inspect or script, but final writes must target Windows-visible paths like `D:\...`, `H:\...`, or `%USERPROFILE%\...`.
3. Never install, update, or reorder mods while the game process is running unless Eddie explicitly asks for a live-console-only operation.
4. Never broad-scan from `C:\` or the safe-root sentinel. Use the exact game install, download folder, mod archive folder, or artifact folder.
5. Preserve backups before changing load-order files, ini files, loader config, DLL/ASI loader files, body presets, save-adjacent presets, or generated manifests.
6. Keep private/adult/local reference material inside Eddie's system boundaries. Do not upload mod files, screenshots, saves, or private character references to outside services unless Eddie explicitly scopes that action.

## Standard workflow

1. **Confirm target and process state**
   - Locate the exact game executable and install root.
   - Check that the game process is closed before file writes.
   - If the user is actively playing, switch to read-only diagnosis, log review, or live console instructions.
2. **Find candidate mod archives**
   - Prefer the user's canonical mod archive folder, for Oblivion Remastered: `H:\Eddie\Downloads\Game Mods\Oblivion Remastered Mods`.
   - Search only bounded roots such as `H:\Eddie\Downloads\Game Mods\...` and `%USERPROFILE%\Downloads`.
   - If several versions exist, inspect names, timestamps, and manifest/version markers; install only the newest compatible version unless Eddie chooses otherwise.
3. **Inspect before extracting**
   - Use 7-Zip or equivalent to list archive contents first.
   - Classify the archive before copying:
     - loose game data: meshes/textures/sounds/config under a Data/Content tree,
     - plugin: `.esp`, `.esm`, `.esl`, `.pak`, `.utoc`, `.ucas`, or equivalent,
     - script extender or loader: OBSE, SKSE, UE4SS, ASI, DLL, proxy DLL,
     - UE4SS mod: folder under `Binaries\Win64|WinGDK\ue4ss\Mods`,
     - config preset: `Engine.ini`, renderer profile, RMU/NBO preset,
     - body/hair/armor/preset pack,
     - mod manager metadata only.
4. **Install narrowly**
   - Extract to a staging folder first for unknown archives.
   - Copy only the intended payload into the exact Windows game path.
   - Do not overwrite loader/runtime files blindly; snapshot before replacing DLLs, ASI loaders, or UE4SS configs.
5. **Update load order and activation files**
   - Add plugin files to the correct load-order file only when the mod ships a plugin that must be activated.
   - For UE4SS ordered mods, prefer `mods.txt`; if using `mods.txt`, remove or avoid per-mod `enabled.txt` files when the mod's instructions say they bypass ordered loading.
   - Keep framework/helper mods before dependent keybind, body, or injector mods when the mod author says so.
6. **Layer character/body/hair/armor mods deliberately**
   - Use one body base, one active morph framework, and one chosen body preset at a time.
   - Treat multiple body presets or duplicate replacers as conflict suspects.
   - Hair/face/armor mods should be verified separately from body preset changes so mesh clipping and crash causes remain isolatable.
7. **Validate with evidence**
   - Record changed files, backups, active load order, archive source, and installed version in a manifest.
   - Launch only after the written profile is coherent.
   - Verify in game: item/shop availability, console command, hotkey, character appearance, companion spawn, quest transition, and frame behavior as applicable.
8. **Crash isolation rule**
   - If the game crashes, do not guess. Revert to the last known-good profile, then restore one suspect group at a time.
   - Read bounded logs and dumps: game logs, loader logs, UE4SS logs, Windows event entries, crash dumps, and fresh screenshots.
   - Keep a culprit map: confirmed culprit, active suspects, cleared mods, and untested mods.

## Windows PowerShell probes

Use scripts or PowerShell rather than shell expansion for Windows paths.

Check game closed:

```powershell
Get-Process -Name 'OblivionRemastered-WinGDK-Shipping','SpaceEngineers','SkyrimSE' -ErrorAction SilentlyContinue |
  Select-Object Id,ProcessName,StartTime,MainWindowTitle
```

List archives in a bounded mod folder:

```powershell
Get-ChildItem -LiteralPath 'H:\Eddie\Downloads\Game Mods\Oblivion Remastered Mods' -File -Recurse |
  Where-Object { $_.Extension -in '.zip','.7z','.rar' } |
  Sort-Object LastWriteTime -Descending |
  Select-Object FullName,Length,LastWriteTime
```

Inspect archive before extraction:

```powershell
& 'C:\Program Files\7-Zip\7z.exe' l -- 'H:\Eddie\Downloads\Game Mods\Oblivion Remastered Mods\SomeMod.7z'
```

Snapshot load-order files:

```powershell
Copy-Item -LiteralPath $PluginsTxt -Destination "$ArtifactDir\Plugins.txt.bak_$(Get-Date -Format yyyyMMdd_HHmmss)" -Force
Copy-Item -LiteralPath $ModsTxt -Destination "$ArtifactDir\mods.txt.bak_$(Get-Date -Format yyyyMMdd_HHmmss)" -Force
```

## Oblivion Remastered notes

For current local Oblivion Remastered specifics, read `references/oblivion-remastered.md` before editing.

Core reminders from the live lane:
- Game Pass path uses `WinGDK`, not Steam `Win64`.
- `Plugins.txt` lives under the game's `Content\Dev\ObvData\Data` tree.
- UE4SS mods live under `Binaries\WinGDK\ue4ss\Mods`.
- RaceMenu Utilities must be placed in UE4SS Mods and can be ordered through `mods.txt`; remove `enabled.txt` if ordered loading is required.
- NBO/body morph work must avoid multiple competing body presets/replacers.
- Gate-exit CTDs must be isolated through profiles, not guessed.

## Unity and Unreal AI-agent research

When the user asks about Unity/Unreal AI agents, current docs matter. Browse first, then update local guidance if it changed. Current reference snapshot lives in `references/engine-ai-agents.md`.

Practical routing from the latest check:
- Unity has first-party Unity AI, AI Assistant, AI Gateway, and Official MCP Server surfaces. Treat those as current but subscription/version-gated.
- Unreal has mature AI/NPC systems and UEFN conversation/NPC tooling in Epic docs; third-party Unreal MCP/editor-agent bridges also exist. Treat third-party MCPs as candidates to vet before installing.

## Output contract

Every modding pass should leave a Windows-visible artifact under `%USERPROFILE%\Downloads\codex-artifacts\...` containing:

- exact game path,
- source archive path,
- archive contents summary,
- files copied or changed,
- load-order changes,
- backups created,
- active profile name,
- validation performed,
- remaining suspects or next test.

If this evidence is missing, the modding pass is not complete.
