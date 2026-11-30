#!/usr/bin/env python3
"""Build projects/projects.json from the "Setl New Projects List" sheet.

Input: a JSON file holding the sheet's rows as read from the Sheet
(either {"rows": {"1": [...], "2": [...]}} or a plain list of rows), with
row 1 as the header. Only rows with "On website" = Yes are published.

Usage: python3 tools/projects_from_sheet.py sheet_rows.json
Exits 1 and writes nothing if any published row has a problem.
"""
import json, re, sys, os

RAW = "https://raw.githubusercontent.com/getsetl/setl-updates/main/"
OUT = os.path.join(os.path.dirname(__file__), "..", "projects", "projects.json")
COLS = ["Project name", "Builder", "On website", "Status", "Location", "Sector", "Homes",
        "Price from (₹ Cr)", "Price to (₹ Cr)", "UP RERA number", "RERA completion",
        "RERA extended to", "Stage on site", "Last site visit", "Our read", "Worth knowing",
        "Page ID", "Image file", "QR file"]
STAGES = ["Launch", "Excavation", "Structure", "Finishing", "OC", "Possession"]
STATUSES = ["EOI open", "New launch", "Under construction", "Nearing possession"]
LOCATIONS = ["Noida", "Greater Noida", "Greater Noida West", "Yamuna Expressway"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def cell(v):
    """Plain value of a cell as the Sheet returns it."""
    if isinstance(v, dict):
        for k in ("value", "number", "markdown"):
            if k in v:
                return cell(v[k])
        if "date" in v:
            y, m, _ = v["date"].split("-")
            return MONTHS[int(m) - 1] + " " + y
        return None
    if isinstance(v, str):
        v = v.strip()
        if v.startswith("'"):
            v = v[1:]
        return v or None
    return v


def month(v, field, errs, name):
    if v is None:
        return ""
    m = re.fullmatch(r"([A-Za-z]{3})[a-z]* (\d{4})", str(v))
    if not m or m.group(1).title() not in MONTHS:
        errs.append(f"{name}: {field} '{v}' should look like 'Feb 2031'")
        return ""
    return f"{m.group(2)}-{MONTHS.index(m.group(1).title()) + 1:02d}"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower().replace("&", "and")).strip("-")


def path(v):
    if not v:
        return ""
    return RAW + v if v.startswith("projects/") else v


def main(src):
    data = json.load(open(src, encoding="utf-8"))
    rows = data.get("rows", data) if isinstance(data, dict) else data
    if isinstance(rows, dict):
        rows = [rows[k] for k in sorted(rows, key=int)]
    head = [cell(x) for x in rows[0]]
    if head[:len(COLS)] != COLS:
        sys.exit("Header row has changed. Expected: " + " | ".join(COLS))
    out, errs, ids = [], [], set()
    for r in rows[1:]:
        r = [cell(x) for x in r] + [None] * len(COLS)
        f = dict(zip(COLS, r))
        if (f["On website"] or "").lower() != "yes":
            continue
        eoi = f["Status"] == "EOI open"
        name = f["Project name"] or ""
        if eoi and name.lower().startswith("name not announced"):
            name = ""
        label = name or f"{f['Builder']} EOI"
        pid = f["Page ID"] or slug(("eoi-" + (f["Builder"] or "") + "-" + (f["Sector"] or "")) if eoi and not name else name)
        if pid in ids:
            errs.append(f"{label}: Page ID '{pid}' is used twice")
        ids.add(pid)
        for k in ("Builder", "Status", "Location", "Sector", "Homes"):
            if not f[k]:
                errs.append(f"{label}: '{k}' is empty")
        if f["Status"] and f["Status"] not in STATUSES:
            errs.append(f"{label}: unknown status '{f['Status']}'")
        if f["Location"] and f["Location"] not in LOCATIONS:
            errs.append(f"{label}: unknown location '{f['Location']}'")
        p = {"id": pid}
        if eoi:
            p["eoi"] = True
        p.update({"name": name, "builder": f["Builder"] or "", "location": f["Location"] or "",
                  "sector": f["Sector"] or "",
                  "configs": [c.strip() for c in (f["Homes"] or "").split(",") if c.strip()],
                  "status": f["Status"] or ""})
        lo, hi = f["Price from (₹ Cr)"], f["Price to (₹ Cr)"]
        if lo is not None or hi is not None or not eoi:
            try:
                p["min"], p["max"] = float(lo), float(hi)
                if p["min"] > p["max"]:
                    errs.append(f"{label}: price from is more than price to")
            except (TypeError, ValueError):
                errs.append(f"{label}: both prices are needed, as numbers in crore")
        if not eoi:
            if not name:
                errs.append(f"{label}: 'Project name' is empty")
            if not f["UP RERA number"]:
                errs.append(f"{label}: 'UP RERA number' is empty")
            if f["Stage on site"] not in STAGES:
                errs.append(f"{label}: 'Stage on site' must be one of {', '.join(STAGES)}")
            if not f["Our read"]:
                errs.append(f"{label}: 'Our read' is empty")
            p.update({"reraDate": month(f["RERA completion"], "RERA completion", errs, label),
                      "reraExtendedTo": month(f["RERA extended to"], "RERA extended to", errs, label),
                      "stage": STAGES.index(f["Stage on site"]) + 1 if f["Stage on site"] in STAGES else 1,
                      "rera": f["UP RERA number"] or ""})
            if not p["reraDate"]:
                errs.append(f"{label}: 'RERA completion' is empty")
        p.update({"checked": f["Last site visit"] or "", "image": path(f["Image file"]),
                  "qr": path(f["QR file"]), "read": f["Our read"] or "", "worth": f["Worth knowing"] or ""})
        for k in ("read", "worth"):
            if "—" in p[k] or "!" in p[k]:
                errs.append(f"{label}: no em dashes or exclamation marks in '{k}'")
        out.append(p)
    if not out:
        errs.append("No rows have 'On website' = Yes")
    if errs:
        print("Not published. Fix these in the sheet:\n- " + "\n- ".join(errs))
        sys.exit(1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"updated": data.get("updated", "") if isinstance(data, dict) else "", "projects": out},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"OK: {len(out)} projects written to projects/projects.json")


if __name__ == "__main__":
    main(sys.argv[1])
