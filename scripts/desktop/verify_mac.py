"""Check the tested bundle and the actual contents of both macOS downloads."""
from __future__ import annotations

import hashlib
import json
import os
import plistlib
import re
import subprocess
import tempfile
from pathlib import Path


def run(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT)


def check_bundle(app, version, team=None):
    with (app / "Contents/Info.plist").open("rb") as stream:
        metadata = plistlib.load(stream)
    if (metadata["CFBundleIdentifier"] != "ai.pantheon.desktop"
            or metadata["CFBundleShortVersionString"] != version):
        raise ValueError(f"Wrong Pantheon bundle or version in {app}")
    run("codesign", "--verify", "--deep", "--strict", app)
    details = run("codesign", "-dv", "--verbose=4", app)
    digest = re.search(r"^CDHash=([0-9a-f]{40})$", details, re.M)
    if not digest or "Identifier=ai.pantheon.desktop" not in details.splitlines():
        raise ValueError(f"Missing Pantheon signature in {app}")
    if team is None:
        return digest[1]
    if (f"TeamIdentifier={team}" not in details.splitlines()
            or "Authority=Developer ID Application:" not in details):
        raise ValueError(f"Expected a Developer ID Application signature for {app}")
    run("xcrun", "stapler", "validate", app)
    run("spctl", "--assess", "--type", "execute", app)
    return digest[1]


def check_contents(dmg, archive, verify):
    with tempfile.TemporaryDirectory() as tmp:
        mount = Path(tmp) / "image"
        mount.mkdir()
        run("hdiutil", "attach", "-readonly", "-nobrowse", "-mountpoint", mount, dmg)
        try:
            verify(mount / "Pantheon.app")
        finally:
            run("hdiutil", "detach", mount)
        extracted = Path(tmp) / "archive"
        run("ditto", "-x", "-k", archive, extracted)
        verify(extracted / "Pantheon.app")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    evidence = Path("dist/desktop-evidence/mac-verification.json")
    evidence.unlink(missing_ok=True)
    team = os.environ["APPLE_TEAM_ID"]
    if not re.fullmatch(r"[A-Z0-9]{10}", team):
        raise ValueError("Invalid APPLE_TEAM_ID")
    version = json.loads(Path("desktop/package.json").read_text())["version"]
    root = Path("dist/desktop")
    dmg, archive = [root / f"Pantheon-{version}-mac-arm64.{ext}" for ext in ("dmg", "zip")]
    tested = check_bundle(root / "mac-arm64/Pantheon.app", version, team)
    run("codesign", "--verify", "--strict", dmg)
    run("xcrun", "stapler", "validate", dmg)
    run("spctl", "--assess", "--type", "open", "--context", "context:primary-signature", dmg)

    def verify(app):
        if check_bundle(app, version, team) != tested:
            raise ValueError(f"Installer contains a different app from the tested build in {app}")

    check_contents(dmg, archive, verify)
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(json.dumps({
        "developer_id": True, "notarized": True, "gatekeeper": True, "cdhash": tested,
        "sha256": {file.name: sha256(file) for file in (dmg, archive)},
    }, indent=2))


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        print(error.output)
        raise
