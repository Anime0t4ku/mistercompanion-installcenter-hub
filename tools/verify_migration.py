"""One-time v1→v2 migration audit; no network or device access needed."""
import json
import hashlib
from pathlib import Path
from build_catalog import ROOT, read, require

def verify(root=ROOT):
    legacy=read(root/"tests/legacy-catalog.json")
    contract=read(root/"tests/migration-contract.json")["items"]
    current=read(root/"generated/catalog_full.json")
    original={x["id"]:x for x in legacy["items"]}
    now={x["id"]:x for x in current["items"]}
    require(len(original)==38 and original.keys()==now.keys()==contract.keys(),"Entry set mismatch")
    require(current["categories"]==legacy["categories"],"Category metadata changed")
    for item_id, previous in original.items():
        new=now[item_id]
        require({k:v for k,v in new.items() if k not in {"backend","schema_version"}} ==
                {k:v for k,v in previous.items() if k!="schema_version"},f"Metadata changed: {item_id}")
        b=new["backend"]; expected=contract[item_id]
        for field in ("kind","execution","actions","ini","database"):
            require(b.get(field)==expected[field],f"{item_id}: {field} changed")
        require(b["legacy_handler"]==expected["original_handler"],f"Handler lost: {item_id}")
        require(b["compatibility"]["source_refs"]==expected["source_refs"],f"Adapter references changed: {item_id}")
        require(set(b["modes"])=={"online","sd_card"},f"Mode lost: {item_id}")
    files=read(root/"tests/legacy-assets.json")
    for path,sha in files.items():
        require(hashlib.sha256((root/path).read_bytes()).hexdigest()==sha,f"Asset changed: {path}")
    print(f"Migration verified: {len(original)} entries, {len(current['categories'])} categories, {len(files)} original asset files, all original UI metadata and adapter references.")
if __name__=="__main__":
    verify()
