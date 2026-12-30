# Client contract — catalogue schema v2

## Scope and compatibility

This hub defines the data contract; it does not include a desktop or mobile interpreter. Use the current desktop implementation as the authoritative baseline for migrated entries. Retain the old hub for 8.x/older mobile releases. A v2 client must understand schema 2 and advertise each entry's `backend.requires` capability before enabling its operations. Root `minimum_app_version` refers to desktop (9.0.0); mobile must independently check supported schema and capabilities. An unsupported or unrecognized entry must be read-only or hidden, never guessed at or run with a different installer.

Each entry keeps the original display `category`, `type`, `handler`, and `id`; executable behavior is selected by `backend.kind` and `backend.execution`, not by category. New declarative entries use `handler: "declarative"` and do not require local per-project handlers. Resolve aliases (3sx_mister → 3s_arm) without listing duplicate entries.

Run either the entire approved built-in adapter OR the declarative recipe, never both. `compatibility.source_refs` are documentation/test traceability, not dynamic import paths. Use a compiled local allowlist for adapters and actions. Migrated declarative candidates have a legacy adapter for the transition: choose it before an operation when parity has not yet been verified. Do not retry by changing engines after a partially failed installation. Entries marked builtin keep the current complete state/installation/uninstallation implementation; their source, INI and detection data document the target of later extraction, not a second set of operations. Built-in config changes only take effect once the adapter consumes those definitions.

## Fetch and cache

- Prefer one HTTPS retrieval of generated/catalog_full.json; compact catalog_min.json is lossless.
- Resolve relative artwork paths against the **new** hub URL. No external network request is required per entry.
- Validate the catalogue and its required capabilities before switching it into use. Use the digest manifest, ETag/content digest or a commit-pinned retrieval to identify revisions; do not rely solely on the editable catalog_version. A manifest and catalogue must refer to the same revision. The digest is for integrity/cache validation, not a digital signature.
- Cache the last validated catalogue atomically, retaining a bundled snapshot and cached thumbnails; fall back only to a compatible, known-good snapshot. No TLS verification bypass. Do not run instructions from an invalid/partial response.
- Capture the entry/version at the beginning of each operation. Serialize writes to device config and Downloader state; re-read state immediately before changes. A cached catalogue is not proof that downloads work without Internet.
- Removing an entry from the network catalogue does not uninstall it. Preserve enough installed-item information for future cleanup; prefer an explicit deprecation path.
- Source archives/scripts must be obtained from declared project sources. Do not evaluate remote text as install commands. Check declared SHA-256 if present, bound downloads/extraction, validate paths after resolution (including symlinks), and reject path traversal/unsafe archive members. Preserve the existing ability to install/run actual authorized MiSTer scripts as software via existing UI actions.

## Data fields

`backend.modes`: online means SSH/SFTP; sd_card means mounted local SD-card access. Translate /media/fat-relative paths into the selected SD root in SD-card mode. Validate relative paths, including user-selected ROM folders. Preserve legacy /media/usbN ROM folder support online (user choice only).

`backend.actions`: supported existing action IDs; use local presentation and availability rules. No layout changes. `check_updates` means a per-entry button, not the global update check. `requires` lists capability tokens. `result` optionally describes a soft-reboot result; do not force reboot without the existing prompt. Preserve connection-loss/reconnect logic.

### Downloader engine (downloader.v1)

- `database.id` is the exact section ID/Downloader ID; `url` is registration URL and `presence_url` is the original source for marker detection (can differ — MiSTerFin is intentionally preserved). `filter: null` omits filter; empty string is an explicit blank filter (MiSTerZine), not null.
- Scan downloader.ini and downloader_*.ini files, refuse duplicate sections, write in the existing file or default /media/fat/downloader.ini. Preserve unrelated sections; retain the old selected-section replacement semantics for legacy operations. Snapshot affected config and restore on failure according to the existing backend. Never overwrite Update All's configuration wholesale.
- Run named database only (existing --run-only path) for an individual install/update; never fall back to running full Update All. If installed Downloader lacks a required command, report the existing error instead.
- Detection `legacy_top3_any` uses files and archive summary paths, excluding documentation/template markers, sorted by depth, length and lowercase path, selects three, treats any existing as present. Reuse shared scans/caches; if markers cannot be recognized, use the known compatibility adapter when provided, otherwise return unknown, not falsely "Not installed". For `explicit`, use specified paths and any/all match. Registration alone does not establish installed state; installed but unregistered is Manual install found / Migrate / Update. Preserve legacy repair and partial-file handling.
- Only inspect installed/registered relevant databases when checking for updates; use existing Downloader output parser, version checks and filtered checks. `batch` preserves existing grouping eligibility, including exclusions in the original UI. Batch only selected database IDs, do not include others; respect per-entry before/after steps, reboot handling and errors. The shared Zaparoo frontend is not an independently uninstalled database.
- Uninstall using native named uninstall with the current missing-drive confirmation and force retry path. For legacy Downloader without native uninstall, set filter=!all, run only the named DB, remove its section. Preserve the current native removal rules and entry-specific cleanup through adapters. Never delete unowned files.
- Keep update_all configuration/custom source listing compatible; register new dynamic database IDs without duplicating them in the custom-source list. Full Update All is only the existing explicit Run action for update_all.

### File, script and archive engines (file.v1, script.v1, archive.v1)

- Files describe source (HTTPS URL or latest GitHub release with matching suffix), target and executable bit. Download before replacing; preserve local permissions where supported. No shell command from metadata.
- Archive members are an explicit source→target list; extract only listed regular members and reject absolute paths, traversal, links, duplicate targets, conflicting names and size limits. ZIP/tar.gz capability needs tests in the clients.
- Detect specified paths with any/all; use existing status semantics. Script version check reads installed and upstream VERSION/SCRIPT_VERSION, compares numeric tuples, offers update on missing installed marker as before. If no version check supported, keep install detection without inventing one.
- Manifest version comparisons for file/archive recipes use the declared entry version and a local install record, never the hub catalog version. Track paths written; uninstall only recorded recipe-owned files, leaving user configuration/data untouched. Complex bootstrap, setup, config removal and services remain built-in adapters.

### INI engine (ini.v1)

INI rules are distinct from Downloader registrations. `file`, exact literal `section`, and key/value map `values` specify the required entries. Asterisks in MiSTer section names are literal (not regex). Supported targets are MiSTer.ini and approved app-specific INIs under Scripts/.config. Preserve CRLF/LF, comments, other sections, other keys and user settings. Do not reserialize the whole file through a lossy generic parser.

- `write: upsert`: ensure specified keys and values in that section; `if_absent`: only add absent keys. Required rules must be verified by section/key/value, not substring presence somewhere else.
- `phase` controls before/after install/update order; `apply_on` includes the permitted operations. If installed files are healthy but required INI entries are missing, surface the existing **Add INI Entry** repair state, suppress irrelevant download update and execute INI-only repair. If a legacy section is present, follow migration/update semantics instead as appropriate.
- `legacy_sections` contains exact old section names and matching values. Migrate only owned/matching keys, preserve unrelated values; never treat arbitrary wildcard sections as a regex. If both old/current exist, verify conflicts instead of blindly overwriting. No duplicate keys/sections or unrelated deletes. Built-in compatibility may intentionally retain a previous app-specific whole-section behavior (e.g. Physical Disc); that is never allowed for new declarative entries.
- `uninstall: remove_matching_keys`: remove only the values the recipe owns and only if still the installed value, drop an empty recipe-created section if safe. `keep` retains it. `remove_matching_section` requires a known legacy adapter, never generic.
- Write atomically and snapshot before mutation; rollback newly added config on failure as appropriate, preserving unrelated concurrent changes. Keep user-owned INI values intact. For rules marked reboot, use existing soft reboot prompt.
- Original project-specific INI logic (Menu overrides, RA config defaults, shared Zaparoo frontend, legacy manual migrations) stays authoritative until behavioral parity is proven. Data is still recorded now to guide the later refactor.

### ROM and wallpaper engines

ROM metadata is unchanged: `download.url`, `download.type` (file/archive), optional basename and install_extensions, default path, optional custom folder, license/permission, version. Preserve the /media/fat/Scripts/.config/mister_companion/install_center/installed_roms.json manifest semantics and use its recorded paths for uninstallation. Do not bundle proprietary game files.

Wallpaper packs use the original database URLs, raw bases, target /media/fat/wallpapers and existing inventory matching. Ranny has independent 16:9/4:3 variants; split 4:3 by 4x3, 4:3 or 4-3 in names, preserving original per-variant buttons/status. Check missing members for updates, install missing items, remove only pack-owned assets, retain open-folder behaviour. Do not invoke Downloader for wallpaper pack installs.

## Integration checklist

1. Read v2 catalogue + validate known capability tokens; keep previous v1 hub fallback separate.
2. Route all existing projects through local compatibility adapters initially; compare state outputs and device operations before enabling migrated generic recipes.
3. Implement safe generic Downloader and INI engines, then simple files, ROMs and wallpapers; retain specialized pre/post operations and custom actions, and explicit full Update All only for update_all.
4. Test disconnected, manual, partial, missing INI, legacy INI, old Downloader, duplicate DB, missing drive, download failure, install, update, uninstall, batch update, reboot and custom-dialog state in online and SD mode.
5. Verify identical presentation, buttons and state labels in desktop; derive mobile capability support from its current source rather than assume UI parity.

The hub build tests verify data and schema, not actual device execution. This checklist must be completed before shipping the client overhaul.
