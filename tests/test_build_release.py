import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile
import hashlib

ROOT = Path(__file__).resolve().parents[1]

class ReleaseTest(unittest.TestCase):
    def test_release_manifest_and_repeatability(self):
        with tempfile.TemporaryDirectory() as directory:
            args = [sys.executable, "-B", str(ROOT / "scripts/build_release.py"), "--output-dir", directory]
            subprocess.run(args, check=True, capture_output=True)
            archive = next(Path(directory).glob("*.zip"))
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            with zipfile.ZipFile(archive) as bundle:
                expected = json.loads((ROOT / "release_manifest.json").read_text(encoding="utf-8"))
                self.assertEqual(set(bundle.namelist()), {"t18d-8255-debug/" + p for p in expected})
            subprocess.run(args, check=True, capture_output=True)
            self.assertEqual(digest, hashlib.sha256(archive.read_bytes()).hexdigest())
