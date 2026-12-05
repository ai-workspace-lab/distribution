#!/usr/bin/env python3
"""Update only XConnect metadata in two existing distribution indexes."""
import argparse
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen


def refresh(indexes, matrices):
    entries = []
    for matrix in matrices:
        if matrix.get("schemaVersion") != 1 or matrix.get("product") != "xconnect":
            raise ValueError("invalid XConnect matrix")
        latest = (matrix.get("channels") or {}).get("latest")
        if not isinstance(latest, dict) or not all(latest.get(k) for k in ("tag", "version", "publishedAt")):
            raise ValueError("latest XConnect release is missing")
        tag = latest["tag"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", tag):
            raise ValueError("invalid release tag")
        mirrors = latest.get("mirrors") or {}
        if not all((mirrors.get(region) or {}).get("synced") is True for region in ("global", "cn")):
            raise ValueError("both release mirrors must be synchronized")
        platforms = {p.get("id"): p for p in latest.get("platforms", [])}
        required = {"macos", "windows", "linux", "android", "ios"}
        if not all(platforms.get(k, {}).get("packages") for k in required):
            raise ValueError("latest release does not contain all supported platforms")
        for platform in required:
            for package in platforms[platform]["packages"]:
                if not package.get("path", "").startswith(f"/releases/xconnect/{tag}/") or not re.fullmatch(r"[0-9a-fA-F]{64}", package.get("sha256", "")):
                    raise ValueError("release package path or checksum is invalid")
        linux = {p.get("format", "").lower() for p in platforms["linux"]["packages"] if p.get("audience", "end_user") == "end_user"}
        if linux != {"deb", "rpm", "tar.gz"}:
            raise ValueError("Linux release formats do not match the supported downloads")
        entries.append(latest)
    if matrices[0].get("channels") != matrices[1].get("channels"):
        raise ValueError("regional release matrices disagree")
    latest = entries[0]
    summary = {"version": latest["version"], "channel": latest.get("channel", "latest"),
               "tag": latest["tag"], "publishedAt": latest["publishedAt"],
               "platforms": [p["id"] for p in latest["platforms"] if p.get("packages")]}
    stable = (matrices[0].get("channels") or {}).get("stable")
    stable_summary = None
    if isinstance(stable, dict) and all(stable.get(k) for k in ("tag", "version", "publishedAt")):
        stable_summary = {"version": stable["version"], "channel": "stable", "tag": stable["tag"],
                          "publishedAt": stable["publishedAt"],
                          "platforms": [p["id"] for p in stable.get("platforms", []) if p.get("packages")]}
    updated = []
    for index in indexes:
        product = (index.get("products") or {}).get("xconnect")
        if index.get("schemaVersion") != 1 or not isinstance(product, dict):
            raise ValueError("invalid distribution index")
        current = product.get("latest") or {}
        if current.get("publishedAt") and current["publishedAt"] > summary["publishedAt"]:
            raise ValueError("refusing to downgrade distribution index")
        changed = current != summary or product.get("stable") != stable_summary
        product["latest"] = summary
        product["stable"] = stable_summary
        updated.append(changed)
    return updated


def verify_packages(matrix, mirror_base):
    latest = matrix["channels"]["latest"]
    for platform in latest["platforms"]:
        for package in platform.get("packages", []):
            request = Request(mirror_base + package["path"], method="HEAD", headers={"User-Agent": "svc-plus-distribution/1.0"})
            with urlopen(request, timeout=20) as response:
                if response.status != 200:
                    raise ValueError("release package is unavailable")
                length = response.headers.get("Content-Length")
                if length is not None and package.get("size") is not None and int(length) != package["size"]:
                    raise ValueError("release package size does not match matrix")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    indexes = [json.loads((args.directory / f"{region}-index.json").read_text()) for region in ("global", "cn")]
    matrices = [json.loads((args.directory / f"{region}-matrix.json").read_text()) for region in ("global", "cn")]
    changed = refresh(indexes, matrices)
    if any(changed):
        verify_packages(matrices[0], "https://dl.svc.plus")
        verify_packages(matrices[1], "https://cn-dl.svc.plus")
    for region, index in zip(("global", "cn"), indexes):
        (args.directory / f"{region}-output.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n")
    print(f"changed={'true' if any(changed) else 'false'}")
    print(f"tag={indexes[0]['products']['xconnect']['latest']['tag']}")


if __name__ == "__main__":
    main()
