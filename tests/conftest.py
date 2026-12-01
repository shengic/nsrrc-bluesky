import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["EPICS_CA_ADDR_LIST"] = "127.0.0.1"
os.environ["EPICS_CA_AUTO_ADDR_LIST"] = "NO"


@pytest.fixture(scope="session")
def sim_ioc():
    if shutil.which("softIoc") is None:
        pytest.skip("softIoc not on PATH")
    # keep stdin open: softIoc exits when it reads EOF
    proc = subprocess.Popen(["softIoc", "-d", str(ROOT / "config" / "sim_ioc.db")],
                            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    yield proc
    proc.terminate()
    proc.wait(5)
