# Initial migration report

Source: original hub commit `57a57c1ea0148398e278dbc168764e923b3e9c13` (catalogue 2026.10.24); current local desktop v9.0.0 development r5 (Install Center derived from 8.13.0). No application files or remote repositories were changed.

| Category | Migrated |
|---|---:|
| Scripts | 17 |
| Cores | 5 |
| Extras | 11 |
| ROMs | 1 |
| Wallpaper Packs | 4 |
| Total | 38 |

All 38 published IDs, exact original display metadata, category order, thumbnail references, gallery references and original asset files are retained. The categories file and artwork naming convention remain compatible. The 3sx_mister handler alias is recorded without adding a duplicate entry. All fallback entries from the desktop baseline are present. There are 22 unique database IDs; Zaparoo Frontend shares the Zaparoo database.

15 declarative candidates: seven straightforward Downloader projects, three simple script installs, four wallpaper packs and one ROM. Each keeps an explicit current-handler compatibility reference. 23 complex projects have their original built-in adapter selected. The existing INI-dependent projects have source-defined INI rules as well as adapter references. This is intentionally conservative: no unknown local command or partial reimplementation may replace an existing installer. Later client integration may extract specific local hooks and switch more entries to declarative execution after verification.

Special exceptions:
- MiSTerFin registration URL is db.json.zip, presence scan uses db.json.
- MiSTerZine explicitly registers an empty filter, and retains existing startup/menu handling.
- Zaparoo Frontend shares database ownership, does not have a separate uninstall button, and excludes per-entry update check.
- Physical Disc recognizes CD-* as legacy and A0CD-* as current, requires existing reboot handling and retains auto detection/overrides.
- Sonic Mania, 3S-ARM, Quake, Duke3D, DVD, DVD-Player and RA preserve INI repair and their particular migration/config/upload actions.
- All existing custom button capabilities remain represented; detailed enablement and order remain in the application, unchanged by this package.

Run `python tools/verify_migration.py` against the original migration snapshot before initial publication. It validates metadata, categories, IDs, rule records and byte-for-byte asset hashes. This is a one-time initial migration audit; normal later catalogue edits use the schema/CI checks. Tests do not install software on a device.

The new hub is complete as a repository package. It does not activate schema v2 clients by itself. Desktop/mobile engine integration, real hardware/SD tests, online error handling and mobile parity still have to be completed. Do not switch a released client to this endpoint until its parser and compatibility routes support v2.

## Verification results at delivery

- 38/38 published entries; no missing desktop fallback IDs.
- 5/5 categories and exact original entry metadata.
- 57/57 original asset files byte-identical to the source repository.
- 23/23 desktop Downloader handler mappings validated, including the 3sx_mister alias.
- 179/179 referenced local adapter symbols resolved in the supplied desktop baseline.
- 15/15 catalogue validation tests passed.
- Full and compact catalogues equivalent; manifest hashes and deterministic regeneration verified.
- No MiSTer device or mobile runtime execution in this hub-only phase.
