import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("refresh_xconnect_catalog", Path(__file__).resolve().parents[1] / "tools/refresh_xconnect_catalog.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class CatalogRefreshTests(unittest.TestCase):
    def setUp(self):
        self.index = {"schemaVersion": 1, "products": {"xconnect": {"latest": {}}, "other": {"keep": True}}}
        platforms = [{"id": p, "packages": [{"format": "dmg", "path": "/releases/xconnect/build-1/app", "sha256": "a" * 64}]} for p in ("macos", "windows", "android", "ios")]
        platforms.append({"id": "linux", "packages": [{"format": f, "path": "/releases/xconnect/build-1/app", "sha256": "a" * 64} for f in ("deb", "rpm", "tar.gz")]})
        self.matrix = {"schemaVersion": 1, "product": "xconnect", "channels": {"latest": {"tag": "build-1", "version": "1.1.3", "publishedAt": "2026-12-05T00:00:00Z", "mirrors": {"cn": {"synced": True}, "global": {"synced": True}}, "platforms": platforms}}}

    def test_refresh_preserves_other_products_and_rejects_inconsistent_mirrors(self):
        indexes = [copy.deepcopy(self.index), copy.deepcopy(self.index)]
        self.assertEqual(module.refresh(indexes, [copy.deepcopy(self.matrix), copy.deepcopy(self.matrix)]), [True, True])
        self.assertEqual(indexes[0]["products"]["other"], {"keep": True})
        self.assertEqual(indexes[0]["products"]["xconnect"]["latest"]["version"], "1.1.3")
        bad = copy.deepcopy(self.matrix)
        bad["channels"]["latest"]["tag"] = "different"
        with self.assertRaises(ValueError):
            module.refresh([copy.deepcopy(self.index), copy.deepcopy(self.index)], [self.matrix, bad])

    def test_rejects_unsynced_mirror_and_wrong_tag_path(self):
        bad = copy.deepcopy(self.matrix)
        bad["channels"]["latest"]["mirrors"]["cn"]["synced"] = False
        with self.assertRaises(ValueError):
            module.refresh([copy.deepcopy(self.index), copy.deepcopy(self.index)], [bad, bad])
        bad = copy.deepcopy(self.matrix)
        bad["channels"]["latest"]["platforms"][0]["packages"][0]["path"] = "/releases/xconnect/old/app"
        with self.assertRaises(ValueError):
            module.refresh([copy.deepcopy(self.index), copy.deepcopy(self.index)], [bad, bad])

    def test_rejects_incomplete_release_and_downgrade(self):
        bad = copy.deepcopy(self.matrix)
        bad["channels"]["latest"]["platforms"].pop()
        with self.assertRaises(ValueError):
            module.refresh([copy.deepcopy(self.index), copy.deepcopy(self.index)], [bad, bad])
        index = copy.deepcopy(self.index)
        index["products"]["xconnect"]["latest"] = {"publishedAt": "2027-01-01T00:00:00Z"}
        with self.assertRaises(ValueError):
            module.refresh([index, copy.deepcopy(self.index)], [self.matrix, self.matrix])


if __name__ == "__main__":
    unittest.main()
