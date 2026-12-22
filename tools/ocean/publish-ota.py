#!/usr/bin/env python3
"""Prepare or publish an already validated Ocean full OTA, updating discovery last."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

REPO = "Project-Izumi/manifest"
BRANCH = "izumi-11"
FEED = "updates/ocean.json"
API = f"repos/{REPO}/contents/{FEED}"
# Ocean's official release signer (izumi-11-ocean), distinct from older ROMs.
SIGNER = "7d34b4b634ffe9e1168f49ad55f8cf8a536b3e085edfc688d55a2ec43633aaef"
BILLO_DATE = 1797939140
BILLO_SHA = "9e97c9fdda0fbf71e84fad392cb1dd6c6304c97dd28f154fa9d75525df706bd4"


def run(*args, data=None):
    return subprocess.check_output(args, input=data)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify_signature(ota):
    with tempfile.TemporaryDirectory() as directory, ota.open("rb") as f:
        tmp = Path(directory)
        f.seek(-6, os.SEEK_END)
        footer = f.read(6)
        size = int.from_bytes(footer[:2], "little")
        comment = int.from_bytes(footer[4:], "little")
        require(footer[2:4] == b"\xff\xff" and 6 < size <= comment, "Missing signed OTA footer")
        f.seek(-size, os.SEEK_END)
        (tmp/"signature").write_bytes(f.read(size-6))
        f.seek(0)
        remaining = ota.stat().st_size - comment - 2
        with (tmp/"content").open("wb") as out:
            while remaining > 0:
                chunk = f.read(min(1024 * 1024, remaining))
                require(chunk, "Truncated OTA")
                out.write(chunk)
                remaining -= len(chunk)
        run("openssl", "cms", "-verify", "-binary", "-inform", "DER", "-in", tmp/"signature",
            "-content", tmp/"content", "-noverify", "-signer", tmp/"signer", "-out", os.devnull)
        require((tmp/"signer").read_bytes().count(b"BEGIN CERTIFICATE") == 1, "Expected one OTA signer")
        der = run("openssl", "x509", "-in", tmp/"signer", "-outform", "DER")
        require(hashlib.sha256(der).hexdigest() == SIGNER, "Unexpected Ocean release signer")


def describe(ota):
    match = re.fullmatch(r"Izumi-([0-9]+(?:\.[0-9]+)+)-[\w.-]+-([0-9]{8})-OFFICIAL-ocean\.zip", ota.name)
    require(match, "Use the original official Ocean OTA filename")
    require(0 < ota.stat().st_size < 2**31, "Unexpected release asset size")
    verify_signature(ota)
    with ZipFile(ota) as z:
        meta = dict(row.split("=", 1) for row in z.read("META-INF/com/android/metadata").decode().splitlines() if row)
        require(meta.get("ota-type") == "AB" and meta.get("pre-device") == "ocean" and
                "pre-build" not in meta and "pre-build-incremental" not in meta, "Expected full Ocean A/B OTA")
        z.getinfo("payload.bin")
    with ota.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    timestamp = int(meta["post-timestamp"])
    require(timestamp > BILLO_DATE or (timestamp == BILLO_DATE and digest == BILLO_SHA),
            "Build must advance the installed 1.0 baseline timestamp")
    version, date = match.groups()
    tag = f"ocean-{version}-{date}-{digest[:12]}"
    return tag, dict(datetime=timestamp, filename=ota.name, id=digest, romtype="OFFICIAL",
                     size=ota.stat().st_size, url=f"https://github.com/{REPO}/releases/download/{tag}/{ota.name}",
                     version=version)


def check_feed(feed, entry):
    rows = feed["response"]
    require(isinstance(rows, list), "Malformed Ocean feed")
    if rows == [entry]:
        return
    require(all(row["datetime"] < entry["datetime"] for row in rows),
            "Refusing to replace a newer or equal-timestamp feed entry")


def live_feed():
    blob = json.loads(run("gh", "api", f"{API}?ref={BRANCH}"))
    return blob["sha"], json.loads(base64.b64decode(blob["content"]))


def publish(ota, tag, entry):
    sha, feed = live_feed()
    check_feed(feed, entry)
    gh = ["gh", "release"]
    repo = ["--repo", REPO]
    view = [*gh, "view", tag, *repo, "--json", "isDraft,assets"]
    result = subprocess.run(view, capture_output=True)
    if result.returncode:
        require(b"release not found" in result.stderr.lower() or b"404" in result.stderr,
                result.stderr.decode().strip())
        run(*gh, "create", tag, *repo, "--draft", "--target", BRANCH, "--title",
            ota.stem, "--notes", f"Official Ocean full OTA. SHA-256: `{entry['id']}`")
    release = json.loads(run(*view))
    if not any(asset["name"] == ota.name for asset in release["assets"]):
        require(release["isDraft"], "Published release is missing its expected asset")
        run(*gh, "upload", tag, *repo, ota)
    if release["isDraft"]:
        with tempfile.TemporaryDirectory() as tmp:
            run(*gh, "download", tag, *repo, "--pattern", ota.name, "--dir", tmp)
            with (Path(tmp)/ota.name).open("rb") as f:
                require(hashlib.file_digest(f, "sha256").hexdigest() == entry["id"], "Draft asset mismatch")
        run(*gh, "edit", tag, *repo, "--draft=false")
    with urlopen(entry["url"], timeout=120) as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == entry["id"], "Public asset mismatch")
    if feed["response"] != [entry]:
        content = (json.dumps({"response": [entry]}, indent=2) + "\n").encode()
        payload = dict(branch=BRANCH, sha=sha, content=base64.b64encode(content).decode(),
                       message=f"Offer {tag} through Ocean Updater",
                       author=dict(name="Project Izumi", email="izumi@kozume.moe"))
        run("gh", "api", "--method", "PUT", API, "--input", "-", data=json.dumps(payload).encode())
    require(live_feed()[1]["response"] == [entry], "Live feed changed during publication")
    print("Verified published asset and live Ocean feed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ota", type=Path)
    parser.add_argument("--publish", action="store_true", help="Publish the release, then advance the feed")
    args = parser.parse_args()
    tag, entry = describe(args.ota)
    print(json.dumps({"response": [entry]}, indent=2), flush=True)
    if args.publish:
        publish(args.ota, tag, entry)
    else:
        check_feed(json.loads((Path(__file__).resolve().parents[2]/FEED).read_text()), entry)
