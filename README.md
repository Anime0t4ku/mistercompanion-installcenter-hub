# MiSTer Companion Install Center Hub

The shared, data-driven Install Center catalogue for MiSTer Companion desktop and, after its backend integration, MiSTer Companion Mobile.

This repository is the **schema v2 hub** for the v9.0.0 overhaul. It contains all 38 published entries migrated from the original hub, all original artwork, plus installation definitions, a validator, templates and generated catalogues. It is not a replacement binary and cannot install anything by itself.

## Categories (unchanged)

- Scripts
- Cores
- Extras
- ROMs
- Wallpaper Packs

## Repository layout

- `entries/<category>/<id>.json`: source of truth for each entry.
- `categories.json`: category metadata and ordering.
- `assets/`: original thumbnails, gallery images, defaults and authoring template.
- `templates/`: seven schema v2 examples, including Downloader + INI; original ROM examples are retained for reference under `legacy-rom/`.
- `schemas/`: JSON schemas and supported action/adapter registry.
- `tools/`: build, validation and one-time migration audit.
- `generated/`: compiled single-fetch catalogue, lossless compact copy, category counts and digest manifest.
- `tests/`: regression tests and original migration snapshots.
- `docs/`: client contract and migration notes.

## Client URL

```
https://raw.githubusercontent.com/Anime0t4ku/mistercompanion-installcenter-hub/main/generated/catalog_full.json
```

This URL applies after you publish the repository. Desktop and mobile clients must be updated to consume schema v2; old versions continue to use their existing hub.

## Adding an entry

1. Copy the appropriate JSON from `templates/` into `entries/<category>/`.
2. Set its permanent ID, names, author, source URLs, installation settings and `visibility: "public"`. Name the file after the ID.
3. Add a 640×480 thumbnail at `assets/thumbnails/<category>/<id>.png` if desired. Gallery images use `assets/gallery/<category>/<id>_01.png`, etc. Default thumbnail assets are used when none is specified.
4. Update `catalog_version` and `updated` in the root `catalog.json` for a release (not the generated files).
5. Validate/build:

```bash
python -m pip install -r requirements.txt
python tools/build_catalog.py
python -m unittest discover -s tests -v
python tools/build_catalog.py --check
```

The GitHub workflow validates each PR and builds/commits generated files on main. If branch protection blocks the workflow's commit, generate and include the files in the PR instead. No personal access token is required when the repository permits standard Actions write permissions.

## Compatibility

Standard database, script, file, archive, ROM and wallpaper definitions are intended to require no new Companion release once the corresponding engines are implemented. Complex existing entries deliberately reference trusted built-in adapters until their specialized semantics can be ported and tested. Custom dialogs and service-management actions remain client-side. No scripts or Python from the hub are evaluated as installer logic.

See [the client contract](docs/CLIENT_CONTRACT.md) and [migration report](docs/MIGRATION.md) before integrating the new hub into either application.
