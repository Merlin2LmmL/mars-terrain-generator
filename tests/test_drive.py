import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_rover_of_the_test_drive():
    r = subprocess.run(["node", Path(__file__).parent / "drive_check.js"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
