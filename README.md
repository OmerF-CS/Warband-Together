# Mount & Blade: Warband — Warband Together (Co-op Campaign Mod)

A cooperative multiplayer campaign mod for **Mount & Blade: Warband** powered by **WSE2** — featuring a shared Calradia world map, persistent player characters, a dedicated battle/siege server pool, and a privacy-first Steam SDR relay launcher.

> **Creator:** OmerF-CS  
> **License:** [CC BY-NC-SA 4.0](LICENSE) — Free to use, share, and adapt for non-commercial projects and mods as long as you credit **OmerF-CS** and link back to this repository. Commercial use requires prior written permission.

---

## Features

- **Shared Calradia Campaign Map:** All players roam the same live world map simultaneously with their own persistent parties, inventories, companions, enterprises, fiefs, and kingdoms.
- **Dedicated Battle & Siege Server Pool:** Field battles, sieges, bandit lairs, arenas/tournaments, tavern scenes, and lord's halls run concurrently on background WSE2 scene servers coordinated via SQLite IPC (`module_files/lua/`).
- **IP-Hidden Steam SDR Networking:** The pure-Go launcher (`golauncher/`) connects players over Steam Lobbies and Steam Networking Messages (SDR relay) — no port forwarding required and no player IP exposure.
- **Native Campaign Parity:** Quests, dialogs, town/village menus, trading, captivity & ransoms, feasts & marriage, player kingdoms, mercenary/vassal gameplay, and multi-language support (`EN`, `TR`, `DE`, `ES`, `FR`, `PL`, `RU`, `ZH`).
- **Configurable World Rules:** Per-world settings in the launcher for battle size, combat speed, player damage, friendly fire, lord battle-joining rules, loot multiplier, and continue-as-soldier on knockdown.

---

## Repository Layout

| Directory | Contents |
|---|---|
| `module_system/` | Warband Module System + `module_coop_*.py` co-op campaign & battle scripts, plus the `variables.txt` savegame compatibility seed |
| `module_files/` | WSE2 Lua IPC & text modules (`lua/`), multi-language CSVs (`languages/`), `module.ini`, social animation/sound assets, and server config templates |
| `golauncher/` | Pure-Go (`go 1.24`, stdlib-only) desktop launcher, Steam SDR tunnel, and web UI (`ui/`) |
| `tools/` | Build, packaging, localization generator (`make_languages.py`), and automated verification/test scripts |
| `docs/` | Protocol specification (`PROTOCOL.md`), changelog (`CHANGELOG.md`), Native feature matrix, and combat architecture docs |

*(Compiled module `.txt` outputs, WSE2 executables, `CoopCampaignLauncher.exe`, saves, and logs are excluded from Git — playable packages are distributed via Steam Workshop / GitHub Releases.)*

---

## Building from Source

### Requirements
- Mount & Blade: Warband (`v1.174`) + WSE2
- Python 2.7 (for the Warband Module System compiler) + Python 3.10+ (for build/test tools)
- Go 1.24+ (for `golauncher/`)

### Steps
1. Set `export_dir` in `module_system/module_info.py` to your Warband `Modules/CoopCampaign/` directory.
2. Compile the Module System:
   ```bat
   cd module_system
   build_module.bat
   ```
3. Build the Go launcher:
   ```bat
   cd golauncher
   go build -ldflags="-H windowsgui" -o CoopCampaignLauncher.exe .
   ```
4. Copy `module_files/` into your target module directory (or use the packaging/validation scripts in `tools/`).

---

## Porting to Other Mods

> **Note for players:** You cannot drag-and-drop this mod onto another mod's folder (such as Gekokujo, Diplomacy, Floris, etc.). Warband mods ship standalone compiled files and do not stack.

**Mod developers** are welcome to use this repository as a foundation to bring co-op campaign support to their own mods or other open-source Warband mods:

- **Reusable core infrastructure:**
  - `golauncher/` — IP-hidden Steam SDR relay tunnel, lobby handling, world rules, and battle server pool management
  - `module_files/lua/` — WSE2 campaign ↔ scene server SQLite IPC bridge
  - Player party pool (`p_coop_player_00..15`), network message protocol, synchronization, captivity/trading, and shared battle flow architecture
- **Per-mod porting work required:**
  - You must have the target mod's **Module System (`.py`) source code**.
  - The target mod's map, faction/center/troop/item ranges, custom menus, dialogs, and custom mechanics must be integrated with `module_coop_*.py`.

---

## License & Attribution

Original co-op scripts, Go launcher, Lua IPC modules, localization tooling, and custom assets are created by **OmerF-CS** and licensed under **[CC BY-NC-SA 4.0](LICENSE)**.

Third-party components (Mount & Blade: Warband Native Module System, WSE2, Steamworks SDK, Go standard library) retain their respective licenses; see [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
