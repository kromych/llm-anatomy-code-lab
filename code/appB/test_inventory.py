"""A tool's home directory is never evidence that it belongs to a lab."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    for name in ("wsl/old", "project/.cache", "shared/hub"):
        (home / name).mkdir(parents=True)
    token = home / "shared/token"
    token.write_text("fixture-only-secret")
    before = set(home.rglob("*"))
    lab = home / "new lab"
    lab.mkdir()
    env = dict(os.environ, HOME=tmp, USERPROFILE=tmp, HF_HOME=str(token.parent),
               TORCH_HOME=str(home / "project"), TORCHINDUCTOR_CACHE_DIR=str(lab))
    if shutil.which("bash") and os.name != "nt":
        cmd = ["bash", str(here / "inventory.sh")]
        output = subprocess.check_output(cmd + ["huggingface", "torch"],
                                         text=True, env=env)
        assert "shared/token" in output and token.read_text() not in output
        assert "new lab" in output and "project" in output
        assert subprocess.run(cmd + ["--remove", "torch"], env=env,
                              capture_output=True).returncode == 2
    ps = shutil.which("pwsh") or shutil.which("powershell")
    if ps:
        assert subprocess.run([ps, "-NoProfile", "-File", str(here / "inventory.ps1"),
                               "-Remove", "wsl"], env=env, capture_output=True).returncode == 2
    assert "Remove-Item" not in (here / "inventory.ps1").read_text()
    assert set(home.rglob("*")) - before == {lab}
    assert token.read_text() == "fixture-only-secret"
