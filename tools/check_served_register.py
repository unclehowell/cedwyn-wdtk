#!/usr/bin/env python3
"""Read-only check: served /wdtk/ register vs its data/index.json and repo .version.

This tool only reads public HTTP pages and local files. It changes nothing and
sends nothing. It follows issue #13: compare the served status labels by slug
with the index, confirm every thread page and JSON file loads, and report
count-basis and version drift so a human can review it.

Usage:
    python3 tools/check_served_register.py [--base URL] [--strict] [--local]

Exit codes:
    0  no FAIL (warnings may be printed)
    1  at least one FAIL, or any warning when --strict is set
    2  the check could not run (network or parse error)
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

DEFAULT_BASE = "https://bucklerfamily.estate/wdtk/"
UA = "cedwyn-wdtk-register-check/1.0 (read-only)"


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--strict", action="store_true", help="treat warnings as failure")
    ap.add_argument("--local", action="store_true", help="read files from ./public instead of the network")
    args = ap.parse_args()
    base = args.base.rstrip("/") + "/"

    fails, warns = [], []

    def get(rel):
        if args.local:
            p = Path(__file__).resolve().parent.parent / "public" / rel
            if rel.endswith("/"):
                p = p / "index.html"
            if not p.exists():
                raise urllib.error.HTTPError(rel, 404, "missing", None, None)
            return 200, p.read_text(encoding="utf-8")
        return fetch(base + rel)

    # 1. Index and page
    try:
        status_html, html = get("index.html")
        status_idx, idx_raw = get("data/index.json")
    except Exception as e:  # noqa: BLE001
        print(f"ERROR cannot fetch: {e}")
        return 2
    if status_html != 200:
        fails.append(f"index.html HTTP {status_html}")
    if status_idx != 200:
        fails.append(f"data/index.json HTTP {status_idx}")
        print_report(fails, warns, args.strict)
        return 1
    try:
        idx = json.loads(idx_raw)
    except json.JSONDecodeError as e:
        print(f"ERROR index.json is not valid JSON: {e}")
        return 2

    threads = idx.get("threads", [])
    stats = idx.get("stats", {})
    idx_version = str(idx.get("version", "?"))

    # 2. Visible thread list on the page matches the index (ignore <template> content)
    visible = re.sub(r'<script\b.*?</script>', '', html, flags=re.S)
    visible = re.sub(r'<template\b.*?</template>', '', visible, flags=re.S)
    rq = re.findall(r'<li class="rq">', visible)
    if len(rq) != len(threads):
        fails.append(f"visible page list has {len(rq)} request rows but index.json has {len(threads)} threads")
    listed_slugs = set(re.findall(r'href="r/([^/"]+)/"', visible))
    missing_on_page = [t["slug"] for t in threads if t.get("slug") not in listed_slugs]
    if missing_on_page:
        fails.append("threads in index.json but not in the visible list: " + ", ".join(missing_on_page))
    template_only = set(re.findall(r'href="r/([^/"]+)/"', html)) - listed_slugs
    if template_only:
        fails.append("threads linked only inside a hidden <template>: " + ", ".join(sorted(template_only)))

    # 3. Status tiles from the page match wdtk_status in the index (where present)
    tiles = {}
    for m in re.finditer(r'<button[^>]*class="tile[^>]*data-f="([^"]*)"[^>]*>\s*<b>(\d+)</b>\s*<span>([^<]+)</span>', visible):
        f, n, label = m.group(1).strip().lower(), int(m.group(2)), m.group(3).strip()
        if f:
            tiles[f] = n
    idx_counts = Counter(
        str(t.get("wdtk_status", "")).strip().lower()
        for t in threads
        if str(t.get("wdtk_status", "")).strip()
    )
    with_status = sum(1 for t in threads if str(t.get("wdtk_status", "")).strip())
    if with_status == len(threads):
        for label, n in sorted(tiles.items()):
            if idx_counts.get(label, 0) != n:
                warns.append(f"tile '{label}' shows {n} but index.json wdtk_status has {idx_counts.get(label, 0)}")
        for label, n in sorted(idx_counts.items()):
            if label not in tiles:
                warns.append(f"index.json wdtk_status '{label}' ({n}) has no tile on page")
        total_files = sum(int(x) for x in re.findall(r'<b>(\d+)</b>\s*<span>files</span>', visible))
        if "attachments" in stats and total_files and stats["attachments"] != total_files:
            warns.append(f"files tile shows {total_files} but stats.attachments is {stats['attachments']}")
    else:
        warns.append(f"only {with_status} of {len(threads)} threads have wdtk_status; tile comparison skipped")

    # 4. Every thread page and JSON loads
    sums = {"messages": 0, "sent": 0, "received": 0, "attachments": 0}
    sums_ok = True
    for t in threads:
        slug = t.get("slug", "")
        if not slug:
            fails.append("thread without slug in index.json")
            continue
        for kind, rel in (("page", f"r/{slug}/"), ("json", f"data/{slug}.json")):
            try:
                st, body = get(rel)
            except urllib.error.HTTPError as e:
                st, body = e.code, ""
            except Exception as e:  # noqa: BLE001
                fails.append(f"{kind} {slug}: {e}")
                continue
            if st != 200:
                fails.append(f"{kind} r/{slug}/ {rel} HTTP {st}")
            elif kind == "json":
                try:
                    td = json.loads(body)
                    c = td.get("counts", {})
                    for k in sums:
                        if k not in c:
                            sums_ok = False
                        else:
                            sums[k] += int(c[k])
                except json.JSONDecodeError:
                    fails.append(f"data/{slug}.json is not valid JSON")

    if sums_ok:
        for k, total in sums.items():
            if k in stats and stats[k] != total:
                warns.append(f"stats.{k} is {stats[k]} but the thread JSON counts sum to {total}")

    # 5. Count-basis and as-at drift inside stats
    if stats.get("requests") != len(threads):
        fails.append(f"stats.requests is {stats.get('requests')} but there are {len(threads)} threads")
    assessed = stats.get("response_dates_assessed")
    if isinstance(assessed, int) and assessed != len(threads):
        low = html.lower()
        disclosed = ("curated" in low and "assessed" in low) or "pending refresh" in low
        if not disclosed:
            warns.append(
                f"response-date gauges use a {assessed}-request basis for {len(threads)} threads (page does NOT disclose this)"
            )

    # 6. Version strings: index.json, footer, stylesheet cache key, repo .version
    foot = re.search(r'v(\d+\.\d+\.\d+)\s*·\s*dashboard', html)
    foot_version = foot.group(1) if foot else None
    css = re.search(r'style\.css\?v=([0-9.]+)', html)
    css_version = css.group(1) if css else None
    repo_ver_path = Path(__file__).resolve().parent.parent / ".version"
    repo_version = repo_ver_path.read_text(encoding="utf-8").strip() if repo_ver_path.exists() else None
    versions = {
        "index.json": idx_version,
        "footer": foot_version,
        "style.css key": css_version,
        ".version": repo_version,
    }
    if foot_version and foot_version != idx_version:
        warns.append(f"footer shows v{foot_version} but index.json version is {idx_version}")
    if css_version and css_version != idx_version:
        warns.append(f"style.css cache key is v{css_version} but index.json version is {idx_version}")
    if repo_version and repo_version != idx_version:
        warns.append(f"repo .version is {repo_version} but served index.json version is {idx_version}")

    print("check_served_register: base=" + ("local public/" if args.local else base))
    print("  threads: %d | index.json version: %s | footer: v%s | .version: %s"
          % (len(threads), idx_version, foot_version or "?", repo_version or "?"))
    print("  versions: " + ", ".join(f"{k}={v}" for k, v in versions.items()))
    print("  wdtk_status counts: " + (", ".join(f"{k}={v}" for k, v in sorted(idx_counts.items())) or "none"))
    print_report(fails, warns, args.strict)
    if fails or (args.strict and warns):
        return 1
    return 0


def print_report(fails, warns, strict):
    for w in warns:
        print("WARN " + w)
    for f in fails:
        print("FAIL " + f)
    print(f"RESULT {'FAIL' if fails or (strict and warns) else 'PASS'} "
          f"({len(fails)} fail, {len(warns)} warn)")


if __name__ == "__main__":
    sys.exit(main())
