#!/usr/bin/env python3
"""Check every brief in briefs/ and rebuild latest.json and index.json.

Run from the repository root:  python3 tools/publish.py
Exits with an error (and changes nothing) if any brief breaks the rules,
so a bad file never reaches the website.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRIEFS = ROOT / "briefs"
AREAS = {"Noida", "Greater Noida", "YEIDA", "UP RERA", "Courts"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def check(path, data):
    errs = []
    date = path.stem
    if not DATE_RE.match(date):
        errs.append("file name must be YYYY-MM-DD.json")
    if data.get("date") != date:
        errs.append(f"'date' must be {date}")
    if not isinstance(data.get("title"), str) or not data["title"].strip():
        errs.append("'title' missing")
    items = data.get("items")
    if not isinstance(items, list):
        errs.append("'items' must be a list")
        items = []
    for n, it in enumerate(items, 1):
        where = f"item {n}"
        for key in ("area", "headline", "gist", "source", "url"):
            if not isinstance(it.get(key), str) or not it[key].strip():
                errs.append(f"{where}: '{key}' missing")
        if it.get("area") not in AREAS:
            errs.append(f"{where}: area must be one of {sorted(AREAS)}")
        if not str(it.get("url", "")).startswith("https://"):
            errs.append(f"{where}: url must start with https://")
        if len(str(it.get("headline", "")).split()) > 14:
            errs.append(f"{where}: headline too long")
        if len(str(it.get("gist", "")).split()) > 55:
            errs.append(f"{where}: gist too long")
    text = json.dumps(data, ensure_ascii=False)
    if "—" in text:
        errs.append("contains an em dash")
    if "!" in text.replace("https://", ""):
        errs.append("contains an exclamation mark")
    return errs


def main():
    files = sorted(BRIEFS.glob("*.json"), reverse=True)
    if not files:
        sys.exit("no briefs found")
    days, problems = [], []
    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            problems.append(f"{f.name}: not valid JSON ({e})")
            continue
        for e in check(f, data):
            problems.append(f"{f.name}: {e}")
        days.append((f, data))
    if problems:
        print("Not published. Fix these first:")
        print("\n".join(" - " + p for p in problems))
        sys.exit(1)
    index = [{"date": d["date"], "title": d["title"], "count": len(d["items"])} for _, d in days]
    (ROOT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "latest.json").write_text(json.dumps(days[0][1], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: {len(days)} briefs, latest {days[0][1]['date']}")


if __name__ == "__main__":
    main()
