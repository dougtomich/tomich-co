#!/usr/bin/env python3
"""Build the data files for the Made in America Chemicals lookup (/chemical-lookup/).

Source: EPA TSCA Chemical Data Reporting (CDR), public database, CSV version.
Download "2024 CDR Public Database: CSV Version" from
https://www.epa.gov/chemical-data-reporting/access-chemical-data-reporting-data
and pass the zip (or the manufacture/import CSV inside it) to this script:

    python3 _tools/build_chem_lookup.py ~/Downloads/2024-cdr-public-csv-data.zip

It writes
    chemical-lookup/data/index.json      one small row per chemical, for search
    chemical-lookup/data/s/NN.json       site detail, split into shards
The page (chemical-lookup/index.html + app.js) loads index.json, then only
the one shard it needs for the chemical a visitor opens.

Optional: _data/chem-aliases.json adds other names (common or trade names)
that point at a CAS number. CDR has no trade names, so this file is the only
place they come from. Format:
    {"aliases": [{"name": "Some trade name", "cas": "123-45-6", "source": "where it came from"}]}

Column names are matched loosely, because EPA changes them a little between
reporting cycles. Run with --columns to print what was matched.
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import pathlib
import re
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "chemical-lookup" / "data"
ALIASES = ROOT / "_data" / "chem-aliases.json"
SHARDS = 32

csv.field_size_limit(sys.maxsize)


def norm_header(h):
    h = (h or "").replace("\ufeff", "").upper()
    h = re.sub(r"[\s_]+", " ", h)
    h = re.sub(r"\s*/\s*", "/", h)
    return h.strip()


# logical field -> list of regexes tried in order against normalised headers
WANT = {
    "name": [r"^CHEMICAL NAME$", r"CHEMICAL NAME"],
    "id": [r"^CHEMICAL ID$", r"^CAS ?(RN|NUMBER)?$", r"CHEMICAL ID(?! W/O)(?! TYPE)"],
    "idtype": [r"CHEMICAL ID TYPE"],
    "parent": [r"STANDARDIZED PARENT COMPANY NAME", r"DOMESTIC PARENT COMPANY NAME", r"PARENT COMPANY NAME"],
    "site": [r"^SITE NAME$", r"SITE NAME"],
    "city": [r"^SITE CITY$", r"SITE CITY"],
    "state": [r"^SITE STATE$", r"SITE STATE"],
    "zip": [r"SITE POSTAL CODE", r"SITE ZIP"],
    "activity": [r"^ACTIVITY$", r"ACTIVITY"],
    "never": [r"CHEM(ICAL)? NEVER AT SITE"],
}


def find_cols(headers):
    nh = [norm_header(h) for h in headers]
    cols = {}
    for key, pats in WANT.items():
        for p in pats:
            hit = next((i for i, h in enumerate(nh) if re.search(p, h)), None)
            if hit is not None:
                cols[key] = hit
                break
    years = {}
    for i, h in enumerate(nh):
        m = re.match(r"^(\d{4}) NATIONALLY AGGREGATED PV", h)
        if m:
            years.setdefault(m.group(1), {})["nat"] = i
            continue
        m = re.match(r"^(\d{4}) (DOMESTIC|IMPORT)?\s*PV\b", h)
        if m:
            kind = (m.group(2) or "TOTAL").lower()
            years.setdefault(m.group(1), {})[kind] = i
    cols["years"] = years
    return cols


def looks_like_site_file(headers):
    c = find_cols(headers)
    return all(k in c for k in ("name", "id", "site", "city", "state")) and bool(c["years"])


def open_rows(path):
    """Yield (headers, row iterator) for the CDR manufacture/import table."""
    path = pathlib.Path(path)
    if path.suffix.lower() == ".zip":
        zf = zipfile.ZipFile(path)
        names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        for n in names:
            with zf.open(n) as fh:
                head = next(csv.reader(io.TextIOWrapper(fh, encoding="utf-8-sig", errors="replace")), [])
            if looks_like_site_file(head):
                print(f"Using {n} from the zip", file=sys.stderr)
                fh = zf.open(n)
                rd = csv.reader(io.TextIOWrapper(fh, encoding="utf-8-sig", errors="replace"))
                return next(rd), rd
        sys.exit("No CSV in the zip has chemical, site and production-volume columns. Files: " + ", ".join(names))
    fh = open(path, encoding="utf-8-sig", errors="replace", newline="")
    rd = csv.reader(fh)
    head = next(rd)
    if not looks_like_site_file(head):
        sys.exit("This CSV doesn't have chemical, site and production-volume columns. Run with --columns to see its headers.")
    return head, rd


def clean(v):
    return re.sub(r"\s+", " ", (v or "").strip())


def cas_key(v):
    return clean(v).upper()


NUM_RE = re.compile(r"^-?[\d,]+(\.\d+)?$")
BANDS = [  # upper bound (exclusive) in lb, label
    (25_000, "Under 25,000 lb"),
    (100_000, "25,000 – 100,000 lb"),
    (1_000_000, "100,000 – 1 million lb"),
    (10_000_000, "1 – 10 million lb"),
    (50_000_000, "10 – 50 million lb"),
    (100_000_000, "50 – 100 million lb"),
    (1_000_000_000, "100 million – 1 billion lb"),
    (float("inf"), "Over 1 billion lb"),
]


def band(v):
    """Turn a reported site volume into a band label. None means not reported."""
    v = clean(v)
    if not v:
        return None
    low = v.lower()
    if "cbi" in low or "withheld" in low or "confidential" in low:
        return "Withheld by company (CBI)"
    if NUM_RE.match(v):
        n = float(v.replace(",", ""))
        if n <= 0:
            return "0 lb"
        for top, label in BANDS:
            if n < top:
                return label
    return v  # a range or note as EPA printed it


def is_mfg(activity):
    a = activity.lower()
    return not a or "manufact" in a or a == "both"


def shard_of(key):
    return int(hashlib.sha1(key.encode()).hexdigest(), 16) % SHARDS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", help="CDR public CSV zip, or the manufacture/import CSV")
    ap.add_argument("--columns", action="store_true", help="print the matched columns and stop")
    ap.add_argument("--cycle", default="2024", help="CDR reporting cycle (default 2024)")
    ap.add_argument("--published", default="2026-04-16", help="date EPA published this cycle's public data")
    ap.add_argument("--out", help="write here instead of chemical-lookup/data (for testing)")
    a = ap.parse_args()
    global OUT
    if a.out:
        OUT = pathlib.Path(a.out)

    headers, rows = open_rows(a.source)
    c = find_cols(headers)
    if a.columns:
        for k, v in c.items():
            print(k, "->", {y: {kk: headers[i] for kk, i in d.items()} for y, d in v.items()} if k == "years" else headers[v])
        return
    years = sorted(c["years"])
    latest = years[-1]

    def g(row, key):
        i = c.get(key)
        return clean(row[i]) if i is not None and i < len(row) else ""

    chems = {}
    nrows = 0
    for row in rows:
        if not any(row):
            continue
        nrows += 1
        key = cas_key(g(row, "id"))
        if not key:
            continue
        ch = chems.setdefault(key, {"name": g(row, "name"), "idType": g(row, "idtype"), "nat": {}, "sites": {}})
        if not ch["name"]:
            ch["name"] = g(row, "name")
        pv = {}
        for y, d in c["years"].items():
            if "nat" in d and not ch["nat"].get(y):
                nv = clean(row[d["nat"]]) if d["nat"] < len(row) else ""
                if nv:
                    ch["nat"][y] = nv
            # site figure: domestic manufacture if split out and non-zero, else the total
            b = None
            for kind in ("domestic", "total"):
                src = d.get(kind)
                if src is not None and src < len(row):
                    b = band(row[src])
                    if b and b != "0 lb":
                        break
            if b:
                pv[y] = b
        site_id = (g(row, "site").upper(), g(row, "city").upper(), g(row, "state").upper())
        s = ch["sites"].setdefault(site_id, {
            "co": g(row, "parent") or g(row, "site"),
            "site": g(row, "site"),
            "city": g(row, "city").title(),
            "st": g(row, "state").upper(),
            "act": g(row, "activity"),
            "pv": {},
        })
        for y, b in pv.items():
            s["pv"].setdefault(y, b)
        nev = g(row, "never").lower()
        if nev in ("y", "yes", "true", "1"):
            s["never"] = 1

    aliases = {}
    if ALIASES.exists():
        for al in json.loads(ALIASES.read_text(encoding="utf-8")).get("aliases", []):
            k = cas_key(al.get("cas"))
            if k in chems and al.get("name"):
                aliases.setdefault(k, []).append(clean(al["name"]))

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "s").mkdir(exist_ok=True)
    shards = [dict() for _ in range(SHARDS)]
    index = []
    for key, ch in sorted(chems.items(), key=lambda kv: kv[1]["name"].lower()):
        sites = sorted(ch["sites"].values(), key=lambda s: (s["st"], s["city"], s["co"].lower()))
        mfg = sum(1 for s in sites if is_mfg(s["act"]))
        sh = shard_of(key)
        shards[sh][key] = {"name": ch["name"], "idType": ch["idType"], "nat": ch["nat"], "sites": sites}
        index.append([key, ch["name"], len(sites), mfg, sh, aliases.get(key, [])])
    for i, sh in enumerate(shards):
        (OUT / "s" / f"{i:02d}.json").write_text(json.dumps(sh, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    meta = {
        "source": "US EPA TSCA Chemical Data Reporting (CDR), public database",
        "sourceUrl": "https://www.epa.gov/chemical-data-reporting/access-chemical-data-reporting-data",
        "cycle": a.cycle,
        "published": a.published,
        "years": years,
        "latestYear": latest,
        "built": dt.date.today().isoformat(),
        "chemicals": len(index),
        "rows": nrows,
        "shards": SHARDS,
    }
    (OUT / "index.json").write_text(json.dumps({"meta": meta, "chems": index}, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"{nrows} rows -> {len(index)} chemicals, {sum(r[2] for r in index)} site records, years {years}", file=sys.stderr)


if __name__ == "__main__":
    main()
