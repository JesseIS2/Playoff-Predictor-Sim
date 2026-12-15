"""Build the Windows exe and its update manifest.

    python build.py

Produces dist/QBSim.exe and dist/latest.json. To ship an update: bump VERSION in
nflsim/version.py, run this, and upload both files to where UPDATE_URL / DOWNLOAD_URL
point (for GitHub Releases: a new release tagged v<version> with both files attached).
Every installed copy offers the update the next time it starts.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
from nflsim.version import VERSION, UPDATE_URL, DOWNLOAD_URL  # noqa: E402


def main():
    sep = ";"   # PyInstaller's data separator on Windows
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--console",
           "--name", "QBSim",
           "--add-data", f"{ROOT / 'nflsim' / 'dashboard_template.html'}{sep}nflsim"]
    seed = ROOT / "pools" / "historical_extra.json"
    if seed.exists():
        cmd += ["--add-data", f"{seed}{sep}seed_pools"]
    cmd += [str(ROOT / "serve.py")]
    subprocess.run(cmd, check=True, cwd=ROOT)
    exe = ROOT / "dist" / "QBSim.exe"
    digest = hashlib.sha256(exe.read_bytes()).hexdigest()
    notes = input("Release notes (one line, optional): ").strip() if sys.stdin.isatty() else ""
    manifest = {"version": VERSION, "url": DOWNLOAD_URL.format(version=VERSION), "sha256": digest, "notes": notes}
    (ROOT / "dist" / "latest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print(f"\nBuilt {exe} ({exe.stat().st_size // 1024 // 1024} MB), version {VERSION}")
    print(f"sha256 {digest}")
    if not UPDATE_URL or not DOWNLOAD_URL:
        print("Note: UPDATE_URL / DOWNLOAD_URL in nflsim/version.py are empty, so this build won't check for updates.")


if __name__ == "__main__":
    main()
