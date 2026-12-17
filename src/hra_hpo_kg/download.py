"""Download every source listed in config/sources.yaml into data/raw/<source>/ and record a manifest.

Versions given as "latest" are resolved first (GitHub release tags, the HRA DO catalog, HTTP validators) so a
source is only downloaded again when it actually changed. The manifest (data/raw/manifest.json) records the
resolved version, URL, size and SHA-256 of every file; later steps read versions from it, never from the web.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

import requests

from .config import MANIFEST, RAW_DIR, sources

log = logging.getLogger(__name__)

TIMEOUT = 120
CHUNK = 1 << 20
USER_AGENT = "hra-hpo-kg-builder/0.1 (+https://github.com/cns-iu/hra-hpo-kg)"


# --------------------------------------------------------------------------------------------------- helpers
def _session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    return s


SESSION = _session()


def _github(path: str) -> Any:
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = SESSION.get(f"https://api.github.com/{path}", headers=headers, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def _head_validator(url: str, headers: dict[str, str] | None = None) -> str:
    """A cheap fingerprint of a remote file (ETag or Last-Modified + length) used to detect changes."""
    r = SESSION.head(url, headers=headers or {}, allow_redirects=True, timeout=TIMEOUT)
    r.raise_for_status()
    parts = [r.headers.get("ETag", ""), r.headers.get("Last-Modified", ""), r.headers.get("Content-Length", "")]
    return "|".join(parts)


def fetch(url: str, dest: Path, headers: dict[str, str] | None = None) -> dict[str, Any]:
    """Stream `url` to `dest` (atomically) and return url, size and sha256."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    sha = hashlib.sha256()
    size = 0
    log.info("GET %s -> %s", url, dest)
    with SESSION.get(url, headers=headers or {}, stream=True, allow_redirects=True, timeout=TIMEOUT) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(CHUNK):
                f.write(chunk)
                sha.update(chunk)
                size += len(chunk)
        last_modified = r.headers.get("Last-Modified")
    tmp.replace(dest)
    return {"url": url, "size": size, "sha256": sha.hexdigest(), "last_modified": last_modified}


# ----------------------------------------------------------------------------------------------- resolvers
# Each resolver returns (version, resolution key, {file name: (url, extra request headers)}).
Plan = tuple[str, str, dict[str, tuple[str, dict[str, str]]]]


def _hra_do(cfg: dict[str, Any], cdn: str) -> Plan:
    """An HRA digital object: resolve "latest" through the DO catalog (<cdn>/<type>/<name>/metadata.json)."""
    purl: str = cfg["purl"]
    do_path = purl.removeprefix("https://purl.humanatlas.io/")
    version = str(cfg["version"])
    names: list[str] = cfg.get("files", ["graph.ttl"])
    if version == "latest":
        try:
            meta = SESSION.get(f"{cdn}/{do_path}/metadata.json", timeout=TIMEOUT).json()
            version = next(d["title"] for d in meta["@graph"] if "latest" in d)
        except Exception as e:  # noqa: BLE001 - fall back to content negotiation on the purl
            log.warning("Could not resolve latest %s from the DO catalog (%s); using the purl", do_path, e)
            files = {"graph.ttl": (purl, {"Accept": "text/turtle"})}
            files.update({n: (f"{cdn}/{do_path}/latest/{n}", {}) for n in names if n != "graph.ttl"})
            return "latest", _head_validator(purl, {"Accept": "text/turtle"}), files
    return version, version, {n: (f"{cdn}/{do_path}/{version}/{n}", {}) for n in names}


def _hpo(cfg: dict[str, Any]) -> Plan:
    rel = _github(f"repos/{cfg['repo']}/releases/" + ("latest" if cfg["version"] == "latest" else
                                                        f"tags/{cfg['version']}"))
    tag = rel["tag_name"]
    base = f"https://github.com/{cfg['repo']}/releases/download/{tag}"
    return tag, tag, {f: (f"{base}/{f}", {}) for f in cfg["files"]}


def _github_files(cfg: dict[str, Any]) -> Plan:
    """Files from a GitHub repository at a branch/tag/commit (version = commit date + short SHA)."""
    commits = _github(f"repos/{cfg['repo']}/commits?sha={cfg['ref']}&path={cfg['path']}&per_page=1")
    sha = commits[0]["sha"]
    date = commits[0]["commit"]["committer"]["date"][:10]
    base = f"https://raw.githubusercontent.com/{cfg['repo']}/{sha}/{cfg['path']}"
    return f"{date}+{sha[:10]}", sha, {f: (f"{base}/{f}", {}) for f in cfg["files"]}


def _mondo(cfg: dict[str, Any]) -> Plan:
    rel = _github(f"repos/{cfg['repo']}/releases/" + ("latest" if cfg["version"] == "latest" else
                                                        f"tags/{cfg['version']}"))
    tag = rel["tag_name"]
    files = {f: (f"https://github.com/{cfg['repo']}/releases/download/{tag}/{f}", {}) for f in cfg["release_files"]}
    for path in cfg["repo_files"]:
        files[Path(path).name] = (f"https://raw.githubusercontent.com/{cfg['repo']}/{tag}/{path}", {})
    return tag, tag, files


def _dated(cfg: dict[str, Any], name: str, pinned_key: str) -> Plan:
    """Files with a 'latest' URL and dated release URLs (HGNC, UBERON, CL)."""
    version = str(cfg["version"])
    if version == "latest":
        return "latest", _head_validator(cfg["url"]), {name: (cfg["url"], {})}
    return version, version, {name: (cfg[pinned_key].format(version=version), {})}


def _biolink(cfg: dict[str, Any]) -> Plan:
    v = str(cfg["version"])
    return v, v, {"biolink-model.yaml": (cfg["url"].format(version=v), {})}


def plans() -> dict[str, Plan]:
    cfg = sources()
    hra = cfg["hra"]
    return {
        "hra": _hra_do(hra["collection"], hra["cdn"]),
        "hra-pop": _hra_do(hra["hra_pop"], hra["cdn"]),
        "ds-graphs": _hra_do(hra["ds_graphs"], hra["cdn"]),
        "hpo": _hpo(cfg["hpo"]),
        "sssom": _github_files(cfg["sssom"]),
        "paper": _github_files(cfg["paper"]),
        "mondo": _mondo(cfg["mondo"]),
        "hgnc": _dated(cfg["hgnc"], "hgnc_complete_set.txt", "archive_url"),
        "uberon": _dated(cfg["uberon"], "uberon-base.json", "release_url"),
        "cl": _dated(cfg["cl"], "cl-base.json", "release_url"),
        "biolink": _biolink(cfg["biolink"]),
    }


# ------------------------------------------------------------------------------------- version detection
def _detect_version(source: str, files: dict[str, Path], entries: dict[str, Any], fallback: str) -> str:
    """Replace a 'latest' version with the version recorded inside the downloaded file when possible."""
    if fallback != "latest":
        return fallback
    if source in ("uberon", "cl"):
        path = next(iter(files.values()))
        with open(path) as f:
            head = f.read(1_000_000)
        m = re.search(r'"version" : "[^"]*releases/(\d{4}-\d{2}-\d{2})/', head)
        if m:
            return m.group(1)
    if source == "hgnc":
        last_modified = next(iter(entries.values())).get("last_modified")
        if last_modified:
            return parsedate_to_datetime(last_modified).strftime("%Y-%m-%d")
    if source in ("hra", "hra-pop", "ds-graphs"):
        path = next(iter(files.values()))
        with open(path) as f:
            head = f.read(200_000)
        m = re.search(r'schema:version\s+"(v[\d.]+)"', head)
        if m:
            return m.group(1)
    return fallback


# ---------------------------------------------------------------------------------------------------- main
def download(only: list[str] | None = None, force: bool = False) -> dict[str, Any]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    for source, (version, key, files) in plans().items():
        if only and source not in only:
            continue
        folder = RAW_DIR / source
        old = manifest.get(source, {})
        present = all((folder / name).exists() for name in files)
        same_files = sorted(old.get("files", {})) == sorted(files)
        if not force and present and same_files and old.get("resolution_key") == key:
            log.info("%s %s is up to date", source, old.get("version"))
            continue
        if folder.exists():
            shutil.rmtree(folder)
        entries = {name: fetch(url, folder / name, headers) for name, (url, headers) in files.items()}
        version = _detect_version(source, {n: folder / n for n in files}, entries, version)
        manifest[source] = {
            "version": version,
            "resolution_key": key,
            "downloaded": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "files": entries,
        }
        MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        log.info("%s %s downloaded (%d files)", source, version, len(entries))
    return manifest


def check_updates() -> list[tuple[str, str, str]]:
    """Return (source, version in manifest, newest available version) for every source."""
    manifest: dict[str, Any] = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    cfg = sources()
    latest_cfg = json.loads(json.dumps(cfg))
    for key in ("hpo", "mondo", "hgnc", "uberon", "cl"):
        latest_cfg[key]["version"] = "latest"
    for key in ("collection", "hra_pop", "ds_graphs"):
        latest_cfg["hra"][key]["version"] = "latest"
    latest_cfg["sssom"]["ref"] = "main"
    latest_cfg["paper"]["ref"] = "main"
    hra = latest_cfg["hra"]
    newest = {
        "hra": _hra_do(hra["collection"], hra["cdn"])[0],
        "hra-pop": _hra_do(hra["hra_pop"], hra["cdn"])[0],
        "ds-graphs": _hra_do(hra["ds_graphs"], hra["cdn"])[0],
        "hpo": _hpo(latest_cfg["hpo"])[0],
        "sssom": _github_files(latest_cfg["sssom"])[0],
        "paper": _github_files(latest_cfg["paper"])[0],
        "mondo": _mondo(latest_cfg["mondo"])[0],
        "hgnc": "latest",
        "uberon": "latest",
        "cl": "latest",
        "biolink": _github("repos/biolink/biolink-model/releases/latest")["tag_name"],
    }
    return [(s, manifest.get(s, {}).get("version", "-"), v) for s, v in newest.items()]
