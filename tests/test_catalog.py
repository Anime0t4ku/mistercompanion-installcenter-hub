import copy
import hashlib
import json
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from build_catalog import ROOT, read, validate_entry, resolve_assets

class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry=read(ROOT/"schemas/capabilities.json")
        cls.full=read(ROOT/"generated/catalog_full.json")
        cls.items={x["id"]:x for x in cls.full["items"]}
    def test_compact_is_lossless(self):
        self.assertEqual(self.full,read(ROOT/"generated/catalog_min.json"))
    def test_manifest(self):
        m=read(ROOT/"generated/manifest.json")
        self.assertEqual(m["entries"],len(self.items))
        for name,expected in m["files"].items():
            data=(ROOT/"generated"/name).read_bytes()
            self.assertEqual(expected["sha256"],hashlib.sha256(data).hexdigest())
            self.assertEqual(expected["size"],len(data))
    def test_legacy_ids_present(self):
        expected=read(ROOT/"tests/migration-contract.json")["items"]
        for id,prior in expected.items():
            self.assertIn(id,self.items)
            self.assertEqual(prior["original_handler"],self.items[id]["backend"]["legacy_handler"])
    def test_ini_preserved(self):
        for id,expected in [
            ("sonic_mania_mister",{"Sonic Mania":{"main":"MiSTer_SonicMania"},"Sonic Mania (4:3)":{"main":"MiSTer_SonicMania"}}),
            ("physical_disc_cores",{"A0CD-*":{"main":"MiSTer_Physical-CD"}}),
            ("mister_quake",{"Quake":{"main":"MiSTer_Quake","vga_scaler":"0"},"MiSTer_Quake":{"main":"MiSTer_Quake","vga_scaler":"0"}}),
            ("mister_duke3d",{"DUKE3D":{"main":"Mister_duke3d","vga_scaler":"0"},"Mister_duke3d":{"main":"Mister_duke3d","vga_scaler":"0"}}),
            ("3s_arm",{"3S-ARM":{"main":"MiSTer_3S-ARM"}}),
            ("mister_dvd",{"DVD":{"main":"MiSTer_DVDcss"}}),
            ("dvd_player",{"DVD-Player":{"main":"MiSTer_DVD"}}),
            ("retroachievement_cores",{"RA_*":{"main":"MiSTer_RA"}}),
            ("zaparoo_frontend",{"MiSTer":{"main":"zaparoo/MiSTer_Zaparoo"}}),
        ]:
            rules=self.items[id]["backend"]["ini"]
            self.assertEqual({r["section"]:r["values"] for r in rules},expected)
            self.assertTrue(all(r["file"]=="/media/fat/MiSTer.ini" for r in rules))
        rule=self.items["physical_disc_cores"]["backend"]["ini"][0]
        self.assertEqual(rule["legacy_sections"][0]["section"],"CD-*")
        self.assertTrue(rule["reboot"])
        self.assertIn("repair",rule["apply_on"])
    def test_downloader_contract(self):
        for item in self.items.values():
            if "database" in item["backend"]:
                self.assertEqual(item["backend"]["database"]["scope"],"named_only")
        b=self.items["misterzine_frontend"]["backend"]
        self.assertEqual(b["database"]["filter"],"")
        self.assertNotEqual(self.items["misterfin"]["backend"]["database"]["url"],
                            self.items["misterfin"]["backend"]["database"]["presence_url"])
        self.assertEqual(self.items["zaparoo_frontend"]["backend"]["database"]["shared_with"],"zaparoo")
        self.assertNotIn("uninstall",self.items["zaparoo_frontend"]["backend"]["actions"])
    def test_templates_valid(self):
        for path in (ROOT/"templates").glob("*.json"):
            self.assertEqual(read(path)["visibility"],"template")
            validate_entry(ROOT,read(path),self.registry,template=True)
    def test_new_ini_entry_no_legacy_adapter(self):
        d=read(ROOT/"templates/downloader_with_ini.json")
        d.update(id="new_database",visibility="public")
        d["backend"]["database"].update(url="https://example.com/db.json",presence_url="https://example.com/db.json")
        validate_entry(ROOT,d,self.registry)
        self.assertNotIn("legacy_handler",d["backend"])
        self.assertNotIn("compatibility",d["backend"])
        self.assertEqual(resolve_assets(ROOT,d)["thumbnail"],"assets/defaults/cores.png")
    def test_invalid_operation(self):
        d=read(ROOT/"templates/downloader.json")
        d["backend"]["database"]["scope"]="all"
        with self.assertRaises(ValueError):validate_entry(ROOT,d,self.registry,template=True)
    def test_invalid_path(self):
        d=read(ROOT/"templates/script.json")
        d["backend"]["files"][0]["path"]="/media/fat/../etc/passwd"
        with self.assertRaises(ValueError):validate_entry(ROOT,d,self.registry,template=True)
    def test_invalid_ini_file(self):
        d=read(ROOT/"templates/downloader_with_ini.json")
        d["backend"]["ini"][0]["file"]="/media/fat/downloader.ini"
        with self.assertRaises(ValueError):validate_entry(ROOT,d,self.registry,template=True)
    def test_invalid_ini_injection(self):
        d=read(ROOT/"templates/downloader_with_ini.json")
        d["backend"]["ini"][0]["values"]["main"]="a\n[MiSTer]\nmain=b"
        with self.assertRaises(ValueError):validate_entry(ROOT,d,self.registry,template=True)
    def test_invalid_action(self):
        d=read(ROOT/"templates/script.json")
        d["backend"]["actions"].append("execute_shell")
        with self.assertRaises(ValueError):validate_entry(ROOT,d,self.registry,template=True)
    def test_missing_uri_security(self):
        d=read(ROOT/"templates/downloader.json")
        d["backend"]["database"]["url"]="http://example.org/db.json"
        with self.assertRaises(ValueError):validate_entry(ROOT,d,self.registry,template=True)
    def test_invalid_adapter(self):
        d=copy.deepcopy(self.items["physical_disc_cores"])
        d["backend"]["compatibility"]["adapter_id"]="unknown"
        with self.assertRaises(ValueError):validate_entry(ROOT,d,self.registry)
    def test_unsafe_removal(self):
        d=read(ROOT/"templates/downloader_with_ini.json")
        d["backend"]["ini"][0]["uninstall"]="remove_matching_section"
        with self.assertRaises(ValueError):validate_entry(ROOT,d,self.registry,template=True)

if __name__=="__main__":
    unittest.main()
