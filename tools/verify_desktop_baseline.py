"""Optional local verification of baseline mappings without importing the app."""
import argparse
import ast
from pathlib import Path
from build_catalog import ROOT,read,require
def module(root,name):
    return ast.parse((root/(name.replace(".","/")+".py")).read_text(encoding="utf-8-sig"))
def assignment(root,mod,name):
    for n in module(root,mod).body:
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets):
            return n.value
    raise ValueError(f"{mod}.{name} missing")
def symbol_exists(root,mod,name,seen=None):
    seen=set() if seen is None else seen
    if (mod,name) in seen:return False
    seen.add((mod,name))
    for node in module(root,mod).body:
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and node.name==name:return True
        if isinstance(node,ast.ImportFrom) and node.module and node.module.startswith("core."):
            for alias in node.names:
                if (alias.asname or alias.name)==name and symbol_exists(root,node.module,alias.name,seen):return True
    return False
def verify_baseline(root):
    entries={x["id"]:x for x in read(ROOT/"generated/catalog_full.json")["items"]}
    fallback=ast.literal_eval(assignment(root,"core.install_center","FALLBACK_ITEMS"))
    dbs=ast.literal_eval(assignment(root,"core.install_center","DOWNLOADER_HANDLER_DATABASES"))
    aliases=read(ROOT/"schemas/capabilities.json")["entry_aliases"]
    require({x[0] for x in fallback}<=entries.keys(),"Missing current fallback item")
    for item_id,db_id in dbs.items():
        id=aliases.get(item_id,item_id)
        require(entries[id]["backend"]["database"]["id"]==db_id,f"Database ID changed: {id}")
    count=0
    for d in entries.values():
        for ref in d["backend"]["compatibility"]["source_refs"].values():
            mod,name=ref.split(":")
            require(symbol_exists(root,mod,name),f"Unknown baseline symbol: {ref}")
            count+=1
    print(f"Verified {len(dbs)} original database-handler mappings (including alias), all fallback IDs and {count} local adapter symbol references.")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("baseline",type=Path,help="Extracted desktop source directory")
    verify_baseline(p.parse_args().baseline.resolve())
