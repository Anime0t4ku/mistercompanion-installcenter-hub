# Contributing to the Install Center Hub

- Use the appropriate v2 template; do not edit generated files manually.
- Keep IDs, existing database IDs and install paths stable. Do not remove published entries without a migration/deprecation plan.
- Describe installation sources and detection rules accurately. Do not use a project's display version/date as an update signal for Downloader-managed software.
- Explicitly define needed INI sections and keys, repair and uninstall policy. Use the database registration object for Downloader INIs.
- Do not use arbitrary shell commands, imported module names, executable snippets, user credentials or unsafe paths as installation instructions.
- UI layout, button order, dynamic labels and dialogs remain local. The action list declares existing capabilities, not a new layout or event implementation.
- Use only authorized project download locations. ROMs must be legal homebrew, demos, public-domain releases or developer-approved releases with the applicable license or permission metadata. Never include copyrighted game data without permission.
- Prefer source-specific thumbnails with attribution and permission; fall back to the existing category artwork.
- If an entry needs a new installer capability or genuinely new dialog, coordinate a client update first. Existing built-in actions are restricted to their supported entries until the clients advertise a reusable equivalent.
- Run the commands in README. Changes to specialized adapters, ownership, INI behaviour or existing IDs need explicit review and device parity tests.

The migration snapshot is a one-time audit of the initial v2 release. It is not an immutable requirement that descriptions and URLs can never change. Do not rewrite the snapshot to hide migration regressions.
