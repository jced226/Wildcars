"""Regression check for the setuptools step used by colcon symlink installs."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(importlib.util.find_spec("setuptools"), "setuptools is required for packaging checks")
class EditablePackagingTests(unittest.TestCase):
    def test_editable_install_from_separate_build_directory(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temporary:
            build = Path(temporary) / "build"
            prefix = Path(temporary) / "install"
            site = prefix / "site-packages"
            build.mkdir()
            site.mkdir(parents=True)
            # Mirror the files colcon links into its build directory. Copies
            # let Windows exercise setuptools without symlink privileges.
            for folder in ("config", "control", "subsystems", "wildcars_ros", "resource", "launch"):
                shutil.copytree(root / folder, build / folder,
                                ignore=shutil.ignore_patterns("__pycache__"))
            for name in ("setup.py", "setup.cfg", "package.xml"):
                shutil.copy2(root / name, build / name)
            environment = dict(os.environ)
            environment["PYTHONPATH"] = str(site)
            result = subprocess.run([
                sys.executable, "setup.py", "develop", "--editable", "--no-deps",
                "--build-directory", str(build / "compiled"),
                "--prefix", str(prefix), "--install-dir", str(site),
                "--script-dir", str(prefix / "scripts"),
            ], cwd=build, env=environment, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
