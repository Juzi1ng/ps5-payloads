#!/usr/bin/env python3
"""Rebuild payloads.json from sources.json by querying the latest GitHub release
of each configured repository. Run in CI with GH_TOKEN available (gh CLI)."""

import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SOURCES = os.path.join(ROOT, "sources.json")
OUTPUT = os.path.join(ROOT, "payloads.json")


def load_json(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def fetch_latest_release(repo):
    """Use gh api (authenticated -> no rate limit). Fall back to public API."""
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    url = "https://api.github.com/repos/%s/releases/latest" % repo
    if token:
        try:
            out = subprocess.check_output(
                ["gh", "api", "repos/%s/releases/latest" % repo],
                env=dict(os.environ, GH_TOKEN=token),
            )
            return json.loads(out)
        except Exception as exc:  # noqa: BLE001
            print("gh api failed for %s: %s" % (repo, exc), file=sys.stderr)
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "ps5-payload-catalog",
        },
    )
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def pick_asset(release, pattern):
    rx = re.compile(pattern)
    for asset in release.get("assets", []):
        if rx.search(asset.get("name", "")):
            return asset
    return None


def sha256_of_download(download_url):
    """Stream the asset and hash it locally (more reliable than parsing release notes)."""
    h = hashlib_sha256()
    req = urllib.request.Request(
        download_url, headers={"User-Agent": "ps5-payload-catalog"}
    )
    with urllib.request.urlopen(req, timeout=180) as resp, tempfile.NamedTemporaryFile(
        delete=False
    ) as tmp:
        digest, size, cap = h, 0, 512 * 1024 * 1024
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            digest.update(chunk)
            tmp.write(chunk)
            size += len(chunk)
            if size > cap:
                raise RuntimeError("asset exceeds 512 MiB cap")
        os.unlink(tmp.name)
        return digest.hexdigest()


def hashlib_sha256():
    import hashlib
    return hashlib.sha256()


def date_only(iso):
    return iso.split("T")[0] if iso else ""


def clean_version(tag, transforms):
    """Apply optional ordered [pattern, replacement] regex rules to a release tag
    to derive the display version (e.g. v1.04-p2k.4 -> 1.04.4)."""
    version = tag or ""
    for pattern, repl in transforms or []:
        version = re.sub(pattern, repl, version)
    return version


def build():
    sources = load_json(SOURCES)
    existing = {}
    if os.path.exists(OUTPUT):
        try:
            for entry in load_json(OUTPUT).get("payloads", []):
                existing[entry.get("id")] = entry
        except Exception:  # noqa: BLE001
            existing = {}

    catalog = {
        "name": sources.get("catalog_name", "Custom Payloads"),
        "icons_url": sources.get("icons_url", "icons.json"),
        "payloads": [],
    }

    for src in sources["payloads"]:
        sid = src["id"]
        repo = src["repo"]
        try:
            release = fetch_latest_release(repo)
            asset = pick_asset(release, src["asset_match"])
            if not asset:
                raise RuntimeError("no asset matched '%s'" % src["asset_match"])
            download_url = asset["browser_download_url"]
            try:
                checksum = sha256_of_download(download_url)
            except Exception as exc:  # noqa: BLE001
                print("checksum failed for %s: %s" % (repo, exc), file=sys.stderr)
                checksum = ""
            entry = {
                "id": sid,
                "name": src.get("name", sid),
                "filename": asset["name"],
                "url": download_url,
                "description": src.get("description", ""),
                "version": clean_version(release.get("tag_name", ""), src.get("version_transform")),
                "last_update": date_only(release.get("published_at", "")),
                "category": src.get("category", "Uncategorized"),
                "author": src.get("author", ""),
                "checksum": checksum,
                "icon_key": src.get("icon_key", ""),
                "details_url": src.get("details_url", ""),
                "source": src.get("source", ""),
            }
        except Exception as exc:  # noqa: BLE001
            print("ERROR updating %s: %s" % (repo, exc), file=sys.stderr)
            if sid in existing:
                print("  keeping previous entry", file=sys.stderr)
                entry = existing[sid]
            else:
                continue
        catalog["payloads"].append(entry)

    with open(OUTPUT, "w", encoding="utf-8") as fh:
        json.dump(catalog, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("wrote %s with %d payloads" % (OUTPUT, len(catalog["payloads"])))


if __name__ == "__main__":
    build()
