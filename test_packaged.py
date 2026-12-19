"""Run the actual Windows distribution before uploading it."""

import os
from pathlib import Path
import subprocess
import tempfile

exe = Path(__file__).resolve().parent / "dist" / "Handlanger" / "Handlanger.exe"
env = os.environ.copy()
for name in ("PYTHONPATH", "PYTHONHOME", "QT_PLUGIN_PATH", "QT_QPA_PLATFORM"):
    env.pop(name, None)
with tempfile.TemporaryDirectory() as work:
    subprocess.run(
        [str(exe), "--startup-test"], cwd=work, env=env, timeout=45, check=True
    )
    if not (Path(work) / "startup.ok").is_file():
        raise RuntimeError("Handlanger did not reach the running GUI")
print("Packaged Handlanger.exe started, rendered the main window and exited.")
