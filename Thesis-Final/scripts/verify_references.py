#!/usr/bin/env python3
"""Verify every entry in references.yml against an external record and write
the result to thesis-data/reference-verification.csv.

Order of evidence for each entry:
  1. a DOI declared in the entry (serial-number.doi / doi) is resolved through
     the Crossref REST API and its title, year and venue are compared;
  2. otherwise the title is searched in Crossref, first unrestricted and then
     restricted to the entry's publication year;
  3. otherwise, for books, the ISBN is checked against the Open Library
     catalogue;
  4. otherwise a publisher page is fetched live and the entry's title is looked
     for on it (USENIX proceedings pages: USENIX publishes no DOIs, so the
     publisher's own programme page is the available record).

Run from Thesis-Final:

    python3 scripts/verify_references.py            # write the CSV
    python3 scripts/verify_references.py --print    # also print one line each

Only api.crossref.org, openlibrary.org and the publisher pages below are
contacted; a polite delay separates requests.
"""

import argparse
import csv
import difflib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REFS = os.path.join(ROOT, "references.yml")
OUT = os.path.join(ROOT, "thesis-data", "reference-verification.csv")

UA = ("Mozilla/5.0 (X11; Linux x86_64) thesis-reference-verifier/1.0 "
      "(mailto:reference-check@example.org)")
DELAY = 0.30

# ISBNs for books that have no DOI in Crossref. Checked against Open Library.
ISBNS = {
    "gropp2014": "9780262527392",
    "butenhof1997": "0201633922",
    "grama2003": "0201648652",
}

# Publisher pages for entries whose venue publishes no DOI. "expect" is a
# fragment that must appear on the fetched page.
EVIDENCE = {
    "zhu2008": ("https://www.usenix.org/legacy/events/fast08/tech/",
                "Avoiding the Disk Bottleneck in the Data Domain Deduplication File System",
                "USENIX FAST '08; USENIX does not assign DOIs"),
    "quinlan2002": ("https://www.usenix.org/legacy/events/fast02/tech.html",
                    "Venti A New Approach to Archival Data Storage",
                    "USENIX FAST '02; USENIX does not assign DOIs"),
    "lillibridge2009": ("https://www.usenix.org/legacy/events/fast09/tech/",
                        "Sparse Indexing Large Scale Inline Deduplication Using Sampling and Locality",
                        "USENIX FAST '09; USENIX does not assign DOIs"),
    "kruus2010": ("https://www.usenix.org/legacy/events/fast10/tech/",
                  "Bimodal Content Defined Chunking for Backup Streams",
                  "USENIX FAST '10; USENIX does not assign DOIs"),
    "dong2011": ("https://www.usenix.org/legacy/events/fast11/tech/",
                 "Tradeoffs in Scalable Data Routing for Deduplication Clusters",
                 "USENIX FAST '11; USENIX does not assign DOIs"),
    "wallace2012": ("https://www.usenix.org/legacy/events/fast12/tech/",
                    "Characteristics of Backup Workloads in Production Systems",
                    "USENIX FAST '12; USENIX does not assign DOIs"),
    "debnath2011": ("https://www.usenix.org/legacy/events/atc10/tech/",
                    "ChunkStash Speeding up Inline Storage Deduplication using Flash Memory",
                    "USENIX ATC '10; USENIX does not assign DOIs"),
    "elshimi2012": ("https://www.usenix.org/conference/atc12/technical-sessions",
                    "Primary Data Deduplication Large Scale Study and System Design",
                    "USENIX ATC '12; USENIX does not assign DOIs"),
    "tarasov2012": ("https://www.usenix.org/conference/atc12/technical-sessions",
                    "Generating Realistic Datasets for Deduplication Analysis",
                    "USENIX ATC '12; USENIX does not assign DOIs"),
    "xia2016": ("https://www.usenix.org/conference/atc16/technical-sessions",
                "FastCDC A Fast and Efficient Content-Defined Chunking Approach for Data Deduplication",
                "USENIX ATC '16; USENIX does not assign DOIs"),
    "dean2004": ("https://www.usenix.org/legacy/events/osdi04/tech/",
                 "MapReduce Simplified Data Processing on Large Clusters",
                 "USENIX OSDI '04; the conference version predates DOI assignment"),
    "iperf3": ("https://software.es.net/iperf/",
               "iperf3",
               "measurement software documentation; a tool reference, not a vendor claim"),
    "minio": ("https://min.io/docs/minio/linux/index.html",
              "MinIO",
              "vendor documentation, permitted as the object-store reference"),
}


def norm(text):
    if not text:
        return ""
    text = str(text)
    text = text.replace("---", "-").replace("--", "-").replace("&amp;", "and")
    text = re.sub(r"[^0-9a-zA-Z]+", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def score(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def contains(haystack, needle):
    """Whole-token containment on normalised text (so 'MinIO' does not match
    inside an unrelated word)."""
    pattern = r"(?<![0-9a-z])" + re.escape(norm(needle)) + r"(?![0-9a-z])"
    return re.search(pattern, norm(haystack)) is not None


def title_ok(ours, theirs):
    """Accept an exact-ish match or a title that is contained in ours."""
    n_ours, n_theirs = norm(ours), norm(theirs)
    if not n_theirs:
        return False
    if score(ours, theirs) >= 0.90:
        return True
    return len(n_theirs) > 15 and n_theirs in n_ours


def fetch_json(url, attempts=3):
    """Fetch JSON, retrying transient failures before giving up.

    A single timeout must not be mistaken for "no record exists": that would
    let a reference fall through to an unrelated search hit and be reported as
    a mismatch when the only thing that failed was the network.
    """
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as fh:
                return json.load(fh)
        except Exception as exc:                       # timeout, 5xx, bad JSON
            last = exc
            time.sleep(DELAY * (attempt + 1))
    raise last


def fetch_text(url, attempts=3):
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as fh:
                raw = fh.read().decode("utf-8", "replace")
            return re.sub(r"<[^>]+>", " ", raw)
        except Exception as exc:
            last = exc
            time.sleep(DELAY * (attempt + 1))
    raise last


def year_of(entry):
    return str(entry.get("date", ""))[:4]


def venue_of(entry):
    parent = entry.get("parent") or {}
    return (parent.get("title") or entry.get("publisher")
            or entry.get("organization") or "")


def doi_of(entry):
    sn = entry.get("serial-number") or {}
    if isinstance(sn, dict) and sn.get("doi"):
        return str(sn["doi"]).replace("https://doi.org/", "")
    return str(entry.get("doi", "")).replace("https://doi.org/", "")


def crossref_doi(doi):
    url = f"https://api.crossref.org/works/{urllib.parse.quote(doi)}"
    msg = fetch_json(url)["message"]
    issued = msg.get("issued", {}).get("date-parts") or [[""]]
    container = msg.get("container-title") or [""]
    return {
        "source": "crossref-doi",
        "doi": msg.get("DOI", ""),
        "title": (msg.get("title") or [""])[0],
        "year": str(issued[0][0]) if issued and issued[0] else "",
        "venue": container[0] if container else "",
        "type": msg.get("type", ""),
    }


def crossref_title(title, author, year, restrict_year):
    params = {
        "query.bibliographic": f"{title} {author}".strip(),
        "rows": "8",
        "select": "DOI,title,issued,container-title,type",
        "mailto": "reference-check@example.org",
    }
    if restrict_year:
        params["filter"] = (f"from-pub-date:{year}-01-01,"
                            f"until-pub-date:{year}-12-31")
    best, best_score = None, 0.0
    items = fetch_json("https://api.crossref.org/works?"
                       + urllib.parse.urlencode(params))["message"]["items"]
    for it in items:
        cand = (it.get("title") or [""])[0]
        s = score(title, cand)
        issued = it.get("issued", {}).get("date-parts") or [[""]]
        cyear = str(issued[0][0]) if issued and issued[0] else ""
        rank = s + (0.05 if cyear == year else 0)
        if rank > best_score:
            best, best_score = it, rank
    if not best:
        return None
    cand = (best.get("title") or [""])[0]
    issued = best.get("issued", {}).get("date-parts") or [[""]]
    container = best.get("container-title") or [""]
    return {
        "source": "crossref" + ("-year" if restrict_year else ""),
        "doi": best.get("DOI", ""),
        "title": cand,
        "year": str(issued[0][0]) if issued and issued[0] else "",
        "venue": container[0] if container else "",
        "type": best.get("type", ""),
    }


def openlibrary(isbn):
    url = ("https://openlibrary.org/api/books?bibkeys=ISBN:"
           f"{isbn}&format=json&jscmd=data")
    data = fetch_json(url)
    key = f"ISBN:{isbn}"
    if key not in data:
        return None
    rec = data[key]
    published = rec.get("publish_date", "")
    year = re.search(r"\d{4}", published or "")
    return {
        "source": "openlibrary-isbn",
        "doi": "",
        "title": rec.get("title", "") + (
            " " + rec["subtitle"] if rec.get("subtitle") else ""),
        "year": year.group(0) if year else "",
        "venue": (rec.get("publishers") or [{}])[0].get("name", ""),
        "type": "book",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--print", action="store_true", dest="do_print")
    args = ap.parse_args()

    entries = yaml.safe_load(open(REFS, encoding="utf-8"))
    rows = []
    for key, entry in entries.items():
        title = entry.get("title", "")
        authors = entry.get("author") or []
        first = authors[0] if authors else ""
        if isinstance(first, dict):
            first = " ".join(str(v) for v in first.values())
        first = re.sub(r",.*$", "", str(first)).strip()
        year = year_of(entry)
        hit, evidence, note = None, "", ""

        doi = doi_of(entry)
        accepted = False
        try:
            if doi:
                hit = crossref_doi(doi)
                evidence = f"https://doi.org/{doi}"
                accepted = title_ok(title, hit["title"]) and hit["year"] in (year, "")
            else:
                cand = crossref_title(title, first, year, restrict_year=False)
                time.sleep(DELAY)
                if cand and title_ok(title, cand["title"]) and cand["year"] == year:
                    hit, accepted = cand, True
                else:
                    tighter = crossref_title(title, first, year, restrict_year=True)
                    time.sleep(DELAY)
                    if tighter and title_ok(title, tighter["title"]) \
                            and tighter["year"] == year:
                        hit = tighter
                        note = "found only with a year-restricted search"
                        accepted = True
                    elif cand:
                        hit = cand          # kept for the record, not accepted
                if not accepted and key in ISBNS:
                    try:
                        ol = openlibrary(ISBNS[key])
                    except Exception as exc:           # one source down, not fatal
                        ol = None
                        note = f"ISBN check unavailable: {exc}"
                    time.sleep(DELAY)
                    if ol and title_ok(title, ol["title"]):
                        hit = ol
                        evidence = f"https://openlibrary.org/isbn/{ISBNS[key]}"
                        note = ("book; no DOI registered, ISBN checked against "
                                "the Open Library catalogue")
                        accepted = True
                if not accepted and key in EVIDENCE:
                    url, expect, why = EVIDENCE[key]
                    try:
                        page = fetch_text(url)
                    except Exception as exc:           # one source down, not fatal
                        page = ""
                        note = f"publisher page unavailable: {exc}"
                    time.sleep(DELAY)
                    if contains(page, expect):
                        hit = {"source": "publisher-page", "doi": "",
                               "title": expect, "year": year,
                               "venue": venue_of(entry), "type": entry.get("type", "")}
                        evidence = url
                        note = why
                        accepted = True
        except Exception as exc:                       # network, 404, bad JSON
            note = f"lookup error: {exc}"

        if accepted and hit and hit["source"] == "publisher-page":
            status = "verified-publisher"
        elif accepted and hit and hit["doi"]:
            status = "verified"
        elif accepted and hit:
            status = "verified-no-doi"
        elif not hit:
            status = "unverified"
        elif not title_ok(title, hit["title"]):
            # Only a declared DOI or ISBN record that contradicts the entry is a
            # mismatch.  A rejected best-guess from a title search is not: it
            # says no confident match was found, not that the entry is wrong.
            status = "mismatch" if (doi or hit.get("source") == "openlibrary-isbn") \
                else "unverified"
        elif hit["year"] and hit["year"] != year:
            status = "year-mismatch"
        else:
            status = "unverified"

        rows.append({
            "key": key,
            "typst_type": entry.get("type", ""),
            "date": year,
            "title": title,
            "venue": venue_of(entry),
            "status": status,
            "evidence": evidence,
            "doi": hit["doi"] if hit else "",
            "found_title": hit["title"] if hit else "",
            "found_year": hit["year"] if hit else "",
            "found_venue": hit["venue"] if hit else "",
            "found_type": hit["type"] if hit else "",
            "title_score": round(score(title, hit["title"]), 3) if hit else "",
            "notes": note,
        })
        if args.do_print:
            print(f"{key:22s} {status:16s} {(hit or {}).get('doi','')}")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print(f"wrote {os.path.relpath(OUT, ROOT)}: {len(rows)} entries")
    for k in sorted(counts):
        print(f"  {k:18s} {counts[k]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
