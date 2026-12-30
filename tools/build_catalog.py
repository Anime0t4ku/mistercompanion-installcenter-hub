#!/usr/bin/env python3
"""Validate source entries and produce deterministic, complete client catalogs."""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
def read(path):
    def pairs(xs):
        result = {}
        for k, v in xs:
            if k in result:
                raise ValueError(f"{path}: duplicate JSON key {k!r}")
            result[k] = v
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs)

def encoded(value, compact=False):
    return (json.dumps(value, ensure_ascii=False, indent=None if compact else 2,
                       separators=(",", ":") if compact else None) + "\n").encode()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def schema_validate(root, data, name):
    schema = read(root / "schemas" / name)
    Draft202012Validator.check_schema(schema)
    errors = sorted(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(data),
                    key=lambda error: str(list(error.absolute_path)))
    if errors:
        err = errors[0]
        raise ValueError(f"{name}: {list(err.absolute_path)}: {err.message}")

def safe_url(value):
    u = urlsplit(value)
    require(u.scheme == "https" and bool(u.hostname) and not u.username and not u.password
            and not any(c.isspace() for c in value) and not u.fragment,
            f"Unsafe download URL: {value!r}")

def safe_rel(value):
    require(isinstance(value, str) and value and not value.startswith("/")
            and "\\" not in value and ":" not in value
            and all(x not in {"", ".", ".."} for x in value.split("/"))
            and not any(ord(c) < 32 or ord(c) == 127 for c in value),
            f"Unsafe relative path: {value!r}")

def safe_target(path):
    require(path.startswith("/media/fat/"), f"Outside SD root: {path}")
    safe_rel(path[len("/media/fat/"):])

def check_asset(root, value, *, optional=False):
    if value is None and optional:
        return
    require(isinstance(value, str), f"Invalid asset: {value!r}")
    if value.startswith("https://"):
        safe_url(value)
        return
    safe_rel(value)
    require(value.startswith("assets/"), f"Asset must be in assets/: {value}")
    path = root / value
    require(path.is_file() and path.resolve().is_relative_to((root / "assets").resolve()),
            f"Missing/unsafe asset: {value}")

def resolve_assets(root, entry):
    """Preserve existing explicit metadata and default to old naming conventions."""
    category, item_id = entry["category"], entry["id"]
    if not entry.get("thumbnail"):
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            candidate = f"assets/thumbnails/{category}/{item_id}{ext}"
            if (root / candidate).is_file():
                entry["thumbnail"] = candidate
                break
        else:
            entry["thumbnail"] = f"assets/defaults/{category}.png"
    entry["resolved_thumbnail"] = entry.get("resolved_thumbnail") or entry["thumbnail"]
    if "gallery" not in entry:
        folder = root / "assets" / "gallery" / category
        entry["gallery"] = [f.relative_to(root).as_posix() for f in sorted(folder.glob(item_id + "_*"))
                            if f.is_file() and f.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]
    return entry

def validate_entry(root, entry, registry, *, template=False):
    schema_validate(root, entry, "entry.schema.json")
    b = entry["backend"]
    kind = b["kind"]
    require("install-center.v2" in b["requires"] and kind+".v1" in b["requires"],
            "Missing required capability")
    require("ini.v1" in b["requires"] or not b["ini"], "Missing INI capability")
    if b["execution"] == "builtin":
        adapter = b["compatibility"]["adapter_id"]
        require(adapter == b["legacy_handler"] == entry["handler"] and adapter in registry["builtin_adapters"],
                "Unknown/mismatched built-in adapter")
        require("builtin."+adapter in b["requires"], "Missing adapter capability")
        require(b["compatibility"]["execution_scope"] == "all_operations", "Built-in operations must be exclusive")
    elif "compatibility" in b:
        require(b["compatibility"]["adapter_id"] == b.get("legacy_handler") == entry["handler"]
                and b["legacy_handler"] in registry["legacy_adapters"], "Unknown legacy adapter")
        require(b["compatibility"]["execution_scope"] == "fallback_until_parity_verified",
                "Declarative migration must keep fallback until parity")
    else:
        require(entry["handler"] == "declarative" and "legacy_handler" not in b,
                "New declarative entries must not name a local handler")
    require(set(b["actions"]) <= set(registry["actions"]), "Unknown action ID")
    for action in b["actions"]:
        allowed=registry["actions"][action]
        require(allowed == ["*"] or entry["id"] in allowed,
                f"Action {action} isn't available for {entry['id']}")
    if "database" in b:
        db=b["database"]
        safe_url(db["url"]); safe_url(db["presence_url"])
        require(not db["id"].startswith("/") and ".." not in db["id"].split("/")
                and all(part not in {"", ".", ".."} for part in db["id"].split("/")),
                "Invalid database ID")
        require(db["scope"]=="named_only", "Full Update All fallback is forbidden")
        if "shared_with" in db:
            require(b["execution"]=="builtin", "Shared DB requires built-in ownership adapter")
    for f in b.get("files", []):
        safe_target(f["path"])
        if f["source"]["kind"] == "url":
            safe_url(f["source"]["url"])
    if "archive" in b:
        a=b["archive"]
        if a["source"]["kind"]=="url":safe_url(a["source"]["url"])
        for f in a["members"]:
            safe_rel(f["member"]);safe_target(f["path"])
        require(len({x["path"] for x in a["members"]})==len(a["members"]), "Duplicate archive target")
    require(len({x["path"] for x in b.get("files",[])})==len(b.get("files",[])), "Duplicate file target")
    if "wallpaper" in b:
        w=b["wallpaper"]
        safe_url(w["database_url"]);safe_url(w["raw_base"]);safe_target(w["target"])
        require(w["target"]=="/media/fat/wallpapers", "Unexpected wallpaper target")
        require(bool(w["variants"])==bool(w["variant_43_tokens"]), "Variant configuration incomplete")
    for rule in b["ini"]:
        safe_target(rule["file"])
        # Deliberately separate application INI state from Downloader registration.
        path=rule["file"]
        require(path=="/media/fat/MiSTer.ini" or
                (path.startswith("/media/fat/Scripts/.config/") and path.lower().endswith(".ini")),
                "INI file not allowed; Downloader registration uses database object")
        require(not rule["required"] or "repair" in rule["apply_on"], "Required INI rule needs repair")
        require(rule["uninstall"]!="remove_matching_section" or b["execution"]=="builtin",
                "Only approved legacy adapters can remove whole sections")
        require(all(x["section"]!=rule["section"] for x in rule["legacy_sections"]),
                "Legacy section matches current section")
    keys=[(r["file"],r["section"].casefold(),k.casefold()) for r in b["ini"] for k in r["values"]]
    require(len(set(keys))==len(keys), "Conflicting INI rules")
    detection=b["detection"]
    for p in detection.get("paths",[]):safe_target(p)
    if detection["method"]=="file_exists" or detection.get("marker_selection")=="explicit":
        require(bool(detection.get("paths")) and "match" in detection,"Detection needs explicit paths and match")
    if b["update"]["method"]=="script_version":
        safe_url(b["update"]["source_url"]);safe_target(b["update"]["version_path"])
    require((b["update"]["method"]!="none")==b["update"]["enabled"], "Invalid update policy")
    if b["execution"]=="declarative":
        if b["update"]["method"]=="manifest_version":
            require(bool(entry.get("version")), "Manifest update method requires project version")
        expected={"downloader":("database_markers","named_database","named_database"),
                  "rom":("rom_manifest","rom_manifest_version","rom_manifest"),
                  "wallpaper_pack":("wallpaper_inventory","wallpaper_missing","wallpaper_inventory")}
        if kind in expected:
            require((detection["method"],b["update"]["method"],b["uninstall"]["method"])==expected[kind],
                    "Incompatible declarative engine policies")
        if kind in {"file","script","archive"}:
            require(detection["method"]=="file_exists" and b["uninstall"]["method"]=="tracked_files"
                    and b["update"]["method"] in {"none","manifest_version","script_version"},
                    "Incompatible file policy")
            targets={f["path"] for f in b.get("files",[]) + b.get("archive",{}).get("members",[])}
            require(set(detection["paths"]) <= targets, "Detection path not produced by recipe")
    if entry["type"]=="rom":
        require(kind=="rom","ROM category requires ROM engine")
        safe_url(entry["download"]["url"])
        p=entry["default_install_path"]
        require(p.startswith("/") and p!="/", "Missing ROM install path")
        safe_rel(p[1:])
        if "filename" in entry["download"]:
            name=entry["download"]["filename"];safe_rel(name);require("/" not in name,"ROM filename must be a basename")
        require(entry["redistribution_status"] in {"license","public_domain","permission","official_source_only"},
                "ROM redistribution basis missing")
        if entry["redistribution_status"]=="license":
            require(bool(entry.get("license_name") and entry.get("license_url")), "Licensed ROM needs license details")
    if not template:
        def check_placeholder(value):
            if isinstance(value, dict):
                for sub in value.values():
                    check_placeholder(sub)
            elif isinstance(value,list):
                for sub in value:
                    check_placeholder(sub)
            elif isinstance(value,str) and value.startswith("https://"):
                host=urlsplit(value).hostname or ""
                require(not host.endswith(".invalid"), "Draft URL must be replaced before publication")
        check_placeholder(b)
        check_placeholder(entry.get("download",{}))
        for field in ("thumbnail","resolved_thumbnail"):
            check_asset(root,entry.get(field),optional=True)
        for asset in entry.get("gallery",[]):
            check_asset(root,asset)
    return entry

def build(root=ROOT, check=False):
    config=read(root/"catalog.json")
    categories_document=read(root/"categories.json")
    schema_validate(root,categories_document,"categories.schema.json")
    cats=categories_document["categories"]
    cat_ids=[c["id"] for c in cats]
    require(len(set(cat_ids))==len(cat_ids),"Duplicate category")
    registry=read(root/"schemas"/"capabilities.json")
    items=[]; paths=[]; seen=set(); db_owners={}
    for path in sorted((root/"entries").glob("*/*.json")):
        d=read(path)
        try:
            validate_entry(root,d,registry)
            d=resolve_assets(root,d)
            validate_entry(root,d,registry)
            require(path.parent.name==d["category"] and path.stem==d["id"], "ID/category must match filename")
            require(d["category"] in cat_ids, "Unknown category")
            require(d["visibility"] != "template", "Templates belong in templates/")
            require(d["id"] not in seen,"Duplicate ID")
            seen.add(d["id"])
            if d["visibility"]!="public":continue
            db=d["backend"].get("database")
            if db is not None:db_owners.setdefault(db["id"],[]).append((d["id"],db.get("shared_with")))
            paths.append(path.relative_to(root).as_posix());items.append(d)
        except (ValueError, KeyError) as err:
            raise ValueError(f"{path.relative_to(root)}: {err}") from err
    for db,owners in db_owners.items():
        primaries=[id for id,shared in owners if not shared]
        require(len(primaries)==1 and all(shared is None or shared==primaries[0] for _,shared in owners),
                f"Duplicate/orphan database ownership: {db} {owners}")
    for path in sorted((root/"templates").glob("*.json")):
        validate_entry(root,read(path),registry,template=True)
    require(items,"No published entries")
    for alias, canonical in registry.get("entry_aliases", {}).items():
        require(alias not in seen and canonical in seen, "Broken legacy alias")
    config["items"]=paths
    schema_validate(root,config,"catalog.schema.json")
    categories=sorted(cats,key=lambda c:c["sort_order"])
    items.sort(key=lambda d:(d["category"],d["sort_order"],d["name"]))
    counts=Counter(x["category"] for x in items)
    full={k:v for k,v in config.items() if k not in {"items","categories_file"}}
    full.update(categories=categories,items=items)
    # Full and compact carry identical operational definitions. No stripped fallback.
    full_bytes=encoded(full)
    min_bytes=encoded(full,compact=True)
    manifest={"schema_version":2,"catalog_version":config["catalog_version"],"entries":len(items),
              "category_counts":dict(counts),
              "files":{name:{"sha256":hashlib.sha256(data).hexdigest(),"size":len(data)}
                       for name,data in {"catalog_full.json":full_bytes,"catalog_min.json":min_bytes}.items()}}
    outputs={"catalog.json":encoded(config),"generated/catalog_full.json":full_bytes,
             "generated/catalog_min.json":min_bytes,"generated/manifest.json":encoded(manifest),
             "generated/categories_with_counts.json":encoded({"schema_version":2,"categories":[dict(c,item_count=counts[c["id"]]) for c in categories]}),
             "generated/known_handlers.json":encoded({"schema_version":2,"handlers":sorted({d["handler"] for d in items}),"aliases":registry.get("entry_aliases",{})})}
    for path,data in outputs.items():
        dest=root/path
        if check:
            require(dest.is_file() and dest.read_bytes()==data,f"Stale generated file: {path}")
        else:
            dest.parent.mkdir(parents=True,exist_ok=True)
            tmp=dest.with_suffix(dest.suffix+".tmp")
            tmp.write_bytes(data);tmp.replace(dest)
    print(f"Validated {len(items)} public entries, {len(categories)} categories, {len(db_owners)} unique databases.")
    return full

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true",help="Validate and compare generated files without writing")
    try:
        build(check=parser.parse_args().check)
    except (ValueError,KeyError,OSError) as exc:
        print(f"Catalog validation failed: {exc}",file=sys.stderr)
        sys.exit(1)
