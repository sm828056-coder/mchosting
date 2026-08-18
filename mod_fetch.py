#!/usr/bin/env python3
"""
mod_fetch.py

Download a mod and its dependencies from Modrinth (and CurseForge when configured).

Usage:
  python3 mod_fetch.py <mod-slug-or-url> [--dest ./mods] [--mc-version 1.19.4] [--loader fabric|forge|quilt|fabric-api]

Notes:
- Modrinth support works without any API key.
- CurseForge support requires an API key in the environment variable CURSEFORGE_API_KEY and a numeric mod id if you want to fetch from CurseForge.
- The script will attempt to download the matching version for the requested Minecraft version and loader; if none match it will pick the newest version.
"""

from __future__ import annotations
import argparse
import json
import os
import sys
import urllib.request
import urllib.parse
import shutil
import time
from typing import Optional, List, Dict, Set

MODRINTH_API = "https://api.modrinth.com/v2"
CURSEFORGE_API = "https://api.curseforge.com"


def http_get_json(url: str, headers: Optional[Dict[str,str]] = None):
    req = urllib.request.Request(url)
    if headers:
        for k,v in headers.items():
            req.add_header(k, v)
    with urllib.request.urlopen(req) as resp:
        data = resp.read()
        return json.loads(data.decode())


def download_url(url: str, out_path: str):
    print(f"Downloading {url} -> {out_path}")
    req = urllib.request.Request(url)
    # follow redirects
    with urllib.request.urlopen(req) as resp, open(out_path, 'wb') as out:
        shutil.copyfileobj(resp, out)


def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def is_modrinth_identifier(s: str) -> bool:
    return 'modrinth.com' in s or '/' not in s


def extract_modrinth_slug(s: str) -> str:
    # Accept URLs like https://modrinth.com/mod/<slug> or /project/<slug>
    if 'modrinth.com' not in s:
        return s
    p = urllib.parse.urlparse(s)
    parts = [p for p in p.path.split('/') if p]
    # common patterns: /mod/<slug> or /project/<slug> or /project/<id>
    if len(parts) >= 2:
        return parts[1]
    if len(parts) == 1:
        return parts[0]
    raise ValueError(f"Can't extract slug from {s}")


def modrinth_get_project(slug_or_id: str):
    url = f"{MODRINTH_API}/project/{urllib.parse.quote(slug_or_id)}"
    return http_get_json(url)


def modrinth_get_versions(project_id: str):
    url = f"{MODRINTH_API}/project/{urllib.parse.quote(project_id)}/version"
    return http_get_json(url)


def choose_modrinth_version(versions: List[Dict], mc_version: Optional[str], loader: Optional[str]):
    # Filter by loader and mc_version if provided
    candidates = versions
    if loader:
        candidates = [v for v in candidates if 'loaders' in v and loader in v['loaders']]
    if mc_version:
        candidates = [v for v in candidates if 'game_versions' in v and mc_version in v['game_versions']]

    if not candidates:
        # fallback to all versions and then to none
        candidates = versions
    # sort by date_published descending
    candidates.sort(key=lambda v: v.get('date_published',''), reverse=True)
    return candidates[0] if candidates else None


def download_modrinth_project(slug_or_url: str, dest_dir: str, mc_version: Optional[str], loader: Optional[str], visited: Optional[Set[str]] = None, all_versions: bool = False, include_deps_for_all: bool = False):
    visited = visited or set()
    slug = extract_modrinth_slug(slug_or_url)
    print(f"[modrinth] Resolving project {slug}")
    proj = modrinth_get_project(slug)
    proj_id = proj.get('id')
    if not proj_id:
        print(f"[modrinth] Could not resolve project id for {slug}")
        return
    if proj_id in visited:
        print(f"[modrinth] Already processed {proj_id}, skipping to avoid cycles")
        return
    visited.add(proj_id)

    versions = modrinth_get_versions(proj_id)
    if not versions:
        print(f"[modrinth] No versions found for {slug}")
        return

    # If requested, download all versions (no recursive deps by default to avoid huge downloads)
    if all_versions:
        print(f"[modrinth] --all-versions requested: downloading {len(versions)} versions for project {slug}")
        # Filter by loader if provided
        vers = versions
        if loader:
            vers = [v for v in versions if 'loaders' in v and loader in v['loaders']]
        # For consistent ordering, sort by date desc
        vers.sort(key=lambda v: v.get('date_published',''), reverse=True)
        for v in vers:
            ver_tag = v.get('version_number') or v.get('id')
            subdir = os.path.join(dest_dir, f"{ver_tag}")
            ensure_dir(subdir)
            print(f"[modrinth] Downloading version {ver_tag} -> {subdir}")
            files = v.get('files', [])
            for f in files:
                url = f.get('url')
                filename = f.get('filename') or os.path.basename(urllib.parse.urlparse(url).path)
                out = os.path.join(subdir, filename)
                if os.path.exists(out):
                    print(f"[modrinth] File already exists {out}, skipping")
                    continue
                download_url(url, out)
                time.sleep(0.5)
            # Optionally resolve dependencies per-version if include_deps_for_all is true
            if include_deps_for_all:
                deps = v.get('dependencies') or []
                for d in deps:
                    if isinstance(d, dict):
                        dep_proj = d.get('project_id') or d.get('mod_id') or d.get('project')
                        dep_type = d.get('dependency_type') or d.get('relationship') or 'required'
                        if not dep_proj:
                            continue
                        if dep_type.lower() not in ('required', 'mandatory'):
                            print(f"[modrinth] Skipping optional dependency {dep_proj} (type={dep_type})")
                            continue
                        print(f"[modrinth] Resolving dependency {dep_proj} for version {ver_tag}")
                        try:
                            download_modrinth_project(dep_proj, dest_dir, None, loader, visited, all_versions=False)
                        except Exception as e:
                            print(f"[modrinth] Failed to download dependency {dep_proj}: {e}")
        return

    # Normal single-version path (choose best version)
    ver = choose_modrinth_version(versions, mc_version, loader)
    if not ver:
        print(f"[modrinth] No suitable version found for {slug}")
        return
    print(f"[modrinth] Selected version {ver.get('version_number')} published {ver.get('date_published')}")

    # Download all files listed for the version
    files = ver.get('files', [])
    ensure_dir(dest_dir)
    for f in files:
        url = f.get('url')
        filename = f.get('filename') or os.path.basename(urllib.parse.urlparse(url).path)
        out = os.path.join(dest_dir, filename)
        if os.path.exists(out):
            print(f"[modrinth] File already exists {out}, skipping")
            continue
        download_url(url, out)
        # be polite
        time.sleep(0.5)

    # Attempt to resolve dependencies (Modrinth version objects include 'dependencies' list in many cases)
    deps = ver.get('dependencies') or []
    for d in deps:
        # Dependency format may vary; defensive handling
        # Example: {'project_id': '...', 'variant_id': None, 'dependency_type': 'required'}
        if isinstance(d, dict):
            dep_proj = d.get('project_id') or d.get('mod_id') or d.get('project')
            dep_type = d.get('dependency_type') or d.get('relationship') or 'required'
            if not dep_proj:
                continue
            if dep_type.lower() not in ('required', 'mandatory'):
                print(f"[modrinth] Skipping optional dependency {dep_proj} (type={dep_type})")
                continue
            print(f"[modrinth] Resolving dependency {dep_proj} (type={dep_type})")
            try:
                download_modrinth_project(dep_proj, dest_dir, mc_version, loader, visited)
            except Exception as e:
                print(f"[modrinth] Failed to download dependency {dep_proj}: {e}")
        else:
            # unknown format, skip
            continue


def curseforge_download_mod_by_id(mod_id: str, dest_dir: str, mc_version: Optional[str], loader: Optional[str]):
    api_key = os.environ.get('CURSEFORGE_API_KEY')
    if not api_key:
        print("[curseforge] No CURSEFORGE_API_KEY environment variable set — skipping CurseForge support")
        return
    headers = {'x-api-key': api_key}
    # Get mod info
    url_mod = f"{CURSEFORGE_API}/v1/mods/{mod_id}"
    mods_resp = http_get_json(url_mod, headers=headers)
    mod = mods_resp.get('data')
    if not mod:
        print(f"[curseforge] Could not fetch mod {mod_id}")
        return
    print(f"[curseforge] Found mod {mod.get('name')} (id={mod_id})")
    # List files
    url_files = f"{CURSEFORGE_API}/v1/mods/{mod_id}/files"
    files_resp = http_get_json(url_files, headers=headers)
    files = files_resp.get('data', [])
    # Attempt to find appropriate files matching game version and file type
    candidates = files
    if mc_version:
        candidates = [f for f in candidates if mc_version in f.get('gameVersions', [])]
    # sort by fileDate desc
    candidates.sort(key=lambda f: f.get('fileDate',''), reverse=True)
    if not candidates:
        print(f"[curseforge] No files found for mod {mod_id} (filtered by mc_version={mc_version}) — falling back to latest")
        candidates = files
    ensure_dir(dest_dir)
    for f in candidates[:1]:
        # Use downloadUrl from API
        dl = f.get('downloadUrl')
        fname = f.get('fileName') or f.get('displayName') or f.get('id')
        out = os.path.join(dest_dir, fname)
        if os.path.exists(out):
            print(f"[curseforge] File already exists {out}, skipping")
            continue
        download_url(dl, out)


def main():
    p = argparse.ArgumentParser(description='Download mods and dependencies from Modrinth (and CurseForge if configured)')
    p.add_argument('mod', help='mod slug or URL (Modrinth slug or URL, or CurseForge id if using --curse-id)')
    p.add_argument('--dest', default='mods', help='destination directory for downloaded mod jars (default: ./mods)')
    p.add_argument('--mc-version', default=None, help='Minecraft version to match (e.g., 1.19.4)')
    p.add_argument('--loader', default=None, help='loader to match (fabric, forge, quilt, etc.)')
    p.add_argument('--curse-id', default=None, help='Numeric CurseForge mod id (if you want to fetch from CurseForge and have API key)')
    p.add_argument('--all-versions', action='store_true', help='Download all versions available for the project into per-version subfolders')
    p.add_argument('--include-deps-for-all', action='store_true', help='When used with --all-versions, also attempt to resolve required dependencies for every version (may be large)')
    args = p.parse_args()

    dest = args.dest
    ensure_dir(dest)

    target = args.mod.strip()
    # If target is numeric and curse-id not explicitly provided, consider it a curse id
    if args.curse_id or (target.isdigit() and os.environ.get('CURSEFORGE_API_KEY')):
        curse_id = args.curse_id or (target if target.isdigit() else None)
        if curse_id:
            curseforge_download_mod_by_id(curse_id, dest, args.mc_version, args.loader)
            return

    # Prefer Modrinth
    try:
        if 'modrinth.com' in target or '/' not in target:
            download_modrinth_project(target, dest, args.mc_version, args.loader, visited=None, all_versions=args.all_versions, include_deps_for_all=args.include_deps_for_all)
            return
    except Exception as e:
        print(f"[mod_fetch] Modrinth download failed: {e}")

    # Last resort: if user provided a direct URL to a file, download it
    if target.startswith('http://') or target.startswith('https://'):
        parsed = urllib.parse.urlparse(target)
        filename = os.path.basename(parsed.path) or f"downloaded-{int(time.time())}"
        out = os.path.join(dest, filename)
        download_url(target, out)
        return

    print("[mod_fetch] Could not handle the provided mod identifier. For CurseForge support set CURSEFORGE_API_KEY and pass a numeric mod id with --curse-id or provide a direct download URL.")


if __name__ == '__main__':
    main()
