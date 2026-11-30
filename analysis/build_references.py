#!/usr/bin/env python3
"""Assemble ``references.yml`` from verified metadata.

Two sources only:

* ``CLASSICS``  -- seminal works kept deliberately (the claim they support is
  historical or foundational).  Metadata is fixed by hand.
* ``RECENT``    -- works published 2022-2026.  Every field is taken from the
  Crossref record for the DOI, so titles, author lists, venues and years are
  never typed from memory.  A DOI that does not resolve aborts the build.

    python3 Thesis-Final/scripts/build_references.py
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "Thesis-Final", "references.yml")
CACHE = os.path.join(ROOT, ".tools", "crossref.json")
MAILTO = "rosique.ab288@s.msumain.edu.ph"

# --------------------------------------------------------------------------
# Seminal works.  Each is cited for a foundational or historical claim.
CLASSICS = r"""
amdahl1967:
    type: article
    title: "Validity of the Single Processor Approach to Achieving Large Scale Computing Capabilities"
    author:
        - Amdahl, G. M.
    date: 1967
    parent:
        type: proceedings
        title: "Proceedings of the April 18-20, 1967, Spring Joint Computer Conference (AFIPS '67)"
    page-range: 483-485
    serial-number:
        doi: "10.1145/1465482.1465560"


gustafson1988:
    type: article
    title: "Reevaluating Amdahl's Law"
    author:
        - Gustafson, J. L.
    date: 1988
    parent:
        type: periodical
        title: "Communications of the ACM"
        volume: 31
        issue: 5
    page-range: 532-533
    serial-number:
        doi: "10.1145/42411.42415"


culler1993:
    type: article
    title: "LogP: Towards a Realistic Model of Parallel Computation"
    author:
        - Culler, D.
        - Karp, R.
        - Patterson, D.
        - Sahay, A.
        - Schauser, K. E.
        - Santos, E.
        - Subramonian, R.
        - von Eicken, T.
    date: 1993
    parent:
        type: proceedings
        title: "Proceedings of the Fourth ACM SIGPLAN Symposium on Principles and Practice of Parallel Programming (PPoPP '93)"
    page-range: 1-12
    serial-number:
        doi: "10.1145/155332.155333"


gropp2014:
    type: book
    title: "Using MPI: Portable Parallel Programming with the Message-Passing Interface"
    author:
        - Gropp, W.
        - Lusk, E.
        - Skjellum, A.
    date: 2014
    publisher: The MIT Press
    edition: 3rd

butenhof1997:
    type: book
    title: "Programming with POSIX Threads"
    author: Butenhof, D. R.
    date: 1997
    publisher: Addison-Wesley Professional

grama2003:
    type: book
    title: "Introduction to Parallel Computing"
    author:
        - Grama, A.
        - Gupta, A.
        - Karypis, G.
        - Kumar, V.
    date: 2003
    edition: 2nd
    publisher: Addison-Wesley

gunther2007:
    type: book
    title: "Guerrilla Capacity Planning: A Tactical Approach to Planning for Highly Scalable Applications and Services"
    author: Gunther, N. J.
    date: 2007
    publisher: Springer
    serial-number:
        doi: "10.1007/978-3-540-31010-5"


zhu2008:
    type: article
    title: "Avoiding the Disk Bottleneck in the Data Domain Deduplication File System"
    author:
        - Zhu, B.
        - Li, K.
        - Patterson, H.
    date: 2008
    parent:
        type: proceedings
        title: "Proceedings of the 6th USENIX Conference on File and Storage Technologies (FAST '08)"
    page-range: 269-282

elshimi2012:
    type: article
    title: "Primary Data Deduplication---Large Scale Study and System Design"
    author:
        - El-Shimi, A.
        - Kalach, R.
        - Kumar, A.
        - Oltean, A.
        - Li, J.
        - Sengupta, S.
    date: 2012
    parent:
        type: proceedings
        title: "Proceedings of the 2012 USENIX Annual Technical Conference (USENIX ATC '12)"
    page-range: 285-296

meyer2012:
    type: article
    title: "A Study of Practical Deduplication"
    author:
        - Meyer, D. T.
        - Bolosky, W. J.
    date: 2012
    parent:
        type: periodical
        title: "ACM Transactions on Storage"
        volume: 7
        issue: 4
    page-range: 1-20
    serial-number:
        doi: "10.1145/2078861.2078864"


quinlan2002:
    type: article
    title: "Venti: A New Approach to Archival Data Storage"
    author:
        - Quinlan, S.
        - Dorward, S.
    date: 2002
    parent:
        type: proceedings
        title: "Proceedings of the 1st USENIX Conference on File and Storage Technologies (FAST '02)"
    page-range: 89-101

lillibridge2009:
    type: article
    title: "Sparse Indexing: Large Scale, Inline Deduplication Using Sampling and Locality"
    author:
        - Lillibridge, M.
        - Eshghi, K.
        - Bhagwat, D.
        - Deolalikar, V.
        - Trezise, G.
        - Camble, P.
    date: 2009
    parent:
        type: proceedings
        title: "Proceedings of the 7th USENIX Conference on File and Storage Technologies (FAST '09)"
    page-range: 111-123

dong2011:
    type: article
    title: "Tradeoffs in Scalable Data Routing for Deduplication Clusters"
    author:
        - Dong, Wei
        - Douglis, Fred
        - Li, Kai
        - Patterson, Hugo
        - Reddy, Sazzala
        - Shilane, Philip
    date: 2011
    parent:
        type: proceedings
        title: "Proceedings of the 9th USENIX Conference on File and Storage Technologies (FAST '11)"
    page-range: 15-29

wei2010:
    type: article
    title: "MAD2: A Scalable High-Throughput Exact Deduplication Approach for Network Backup Services"
    author:
        - Wei, J.
        - Jiang, H.
        - Zhou, K.
        - Feng, D.
    date: 2010
    parent:
        type: proceedings
        title: "Proceedings of the IEEE 26th Symposium on Mass Storage Systems and Technologies (MSST '10)"
    page-range: 1-14
    serial-number:
        doi: "10.1109/MSST.2010.5496987"


debnath2011:
    type: article
    title: "ChunkStash: Speeding up Inline Storage Deduplication using Flash Memory"
    author:
        - Debnath, B.
        - Sengupta, S.
        - Li, J.
    date: 2010
    parent:
        type: proceedings
        title: "Proceedings of the 2010 USENIX Annual Technical Conference (USENIX ATC '10)"
    page-range: 16-29

kruus2010:
    type: article
    title: "Bimodal Content Defined Chunking for Backup Streams"
    author:
        - Kruus, E.
        - Ungureanu, C.
        - Dubnicki, C.
    date: 2010
    parent:
        type: proceedings
        title: "Proceedings of the 8th USENIX Conference on File and Storage Technologies (FAST '10)"
    page-range: 239-252

wallace2012:
    type: article
    title: "Characteristics of Backup Workloads in Production Systems"
    author:
        - Wallace, Grant
        - Douglis, Fred
        - Qian, Hangwei
        - Shilane, Philip
        - Smaldone, Stephen
        - Chamness, Mark
        - Hsu, Windsor W.
    date: 2012
    parent:
        type: proceedings
        title: "Proceedings of the 10th USENIX Conference on File and Storage Technologies (FAST '12)"
    page-range: 1-16

tarasov2012:
    type: article
    title: "Generating Realistic Datasets for Deduplication Analysis"
    author:
        - Tarasov, Vasily
        - Mudrankit, Amar
        - Buik, Will
        - Shilane, Philip
        - Kuenning, Geoff
        - Zadok, Erez
    date: 2012
    parent:
        type: proceedings
        title: "Proceedings of the 2012 USENIX Annual Technical Conference (USENIX ATC '12)"
    page-range: 261-272

xia2016:
    type: article
    title: "FastCDC: A Fast and Efficient Content-Defined Chunking Approach for Data Deduplication"
    author:
        - Xia, Wen
        - Jiang, Hong
        - Feng, Dan
        - Hua, Yu
    date: 2016
    parent:
        type: proceedings
        title: "Proceedings of the 2016 USENIX Annual Technical Conference (USENIX ATC '16)"
    page-range: 101-114

xia2020:
    type: article
    title: "The Design of Fast Content-Defined Chunking for Data Deduplication Based Storage Systems"
    author:
        - Xia, Wen
        - Jiang, Hong
        - Feng, Dan
        - Hua, Yu
        - Fu, Min
        - Zhou, Yucheng
        - Yao, Qiuyang
    date: 2020
    parent:
        type: periodical
        title: "IEEE Transactions on Parallel and Distributed Systems"
        volume: 31
        issue: 9
    page-range: 2017-2031
    serial-number:
        doi: "10.1109/TPDS.2020.2984632"


zhang2015:
    type: article
    title: "AE: An Asymmetric Extremum Content Defined Chunking Algorithm for Fast and Bandwidth-Efficient Data Deduplication"
    author:
        - Zhang, Yucheng
        - Jiang, Hong
        - Feng, Dan
        - Xia, Wen
        - Fu, Min
        - Xu, Fangting
        - Jiang, Yukun
    date: 2015
    parent:
        type: proceedings
        title: "Proceedings of the IEEE Conference on Computer Communications (INFOCOM '15)"
    page-range: 1337-1345
    serial-number:
        doi: "10.1109/INFOCOM.2015.7218510"


traff2018:
    type: article
    title: "Practical, Distributed, Low Overhead Algorithms for Irregular Gather and Scatter Collectives"
    author: Träff, Jesper Larsson
    date: 2018
    parent:
        type: periodical
        title: "Parallel Computing"
        volume: 75
    page-range: 100-117
    serial-number:
        doi: "10.1016/j.parco.2018.04.003"


oh2018:
    type: article
    title: "Design of Global Data Deduplication for a Scale-Out Distributed Storage System"
    author:
        - Oh, Myoungwon
        - Park, Sejin
        - Yoon, Jungyeon
        - Kim, Sangjae
        - Lee, Kang-Won
        - Weil, Sage
        - Yeom, Heon Y.
        - Jung, Myoungsoo
    date: 2018
    parent:
        type: proceedings
        title: "Proceedings of the 38th IEEE International Conference on Distributed Computing Systems (ICDCS '18)"
    page-range: 1063-1073
    serial-number:
        doi: "10.1109/ICDCS.2018.00106"


mell2009:
    type: report
    title: "The NIST Definition of Cloud Computing"
    author:
        - Mell, Peter
        - Grance, Tim
    date: 2011
    organization: "National Institute of Standards and Technology"
    serial-number:
        doi: "10.6028/NIST.SP.800-145"

ghemawat2003:
    type: article
    title: "The Google File System"
    author:
        - Ghemawat, Sanjay
        - Gobioff, Howard
        - Leung, Shun-Tak
    date: 2003
    parent:
        type: proceedings
        title: "Proceedings of the 19th ACM Symposium on Operating Systems Principles (SOSP '03)"
    page-range: 29-43
    serial-number:
        doi: "10.1145/945445.945450"


dean2004:
    type: article
    title: "MapReduce: Simplified Data Processing on Large Clusters"
    author:
        - Dean, Jeffrey
        - Ghemawat, Sanjay
    date: 2004
    parent:
        type: proceedings
        title: "6th Symposium on Operating Systems Design and Implementation (OSDI '04)"
    page-range: 137-150

hevner2004:
    type: article
    title: "Design Science in Information Systems Research"
    author:
        - Hevner, Alan R.
        - March, Salvatore T.
        - Park, Jinsoo
        - Ram, Sudha
    date: 2004
    parent:
        type: periodical
        title: "MIS Quarterly"
        volume: 28
        issue: 1
        publisher: Society for Information Management and The Management Information Systems Research Center
    page-range: 75-105
    serial-number:
        doi: "10.2307/25148625"


bland2013:
    type: article
    title: "Post-failure Recovery of MPI Communication Capability: Design and Rationale"
    author:
        - Bland, W.
        - Bouteiller, A.
        - Herault, T.
        - Bosilca, G.
        - Dongarra, J. J.
    date: 2013
    parent:
        type: periodical
        title: "International Journal of High Performance Computing Applications"
        volume: 27
        issue: 3
    page-range: 244-254
    serial-number:
        doi: "10.1177/1094342013488238"


iperf3:
    type: misc
    title: "iperf3: A TCP, UDP, and SCTP Network Bandwidth Measurement Tool"
    author:
        - "ESnet / Lawrence Berkeley National Laboratory"
    date: 2014
    url: "https://software.es.net/iperf/"

minio:
    type: misc
    title: "MinIO Object Storage for Linux: Documentation"
    date: 2026
    url: "https://min.io/docs/minio/linux/index.html"
"""

# --------------------------------------------------------------------------
# 2022-2026 works, verified by DOI against Crossref.
RECENT = {
    # -- data deduplication: systems, chunking, indexes --------------------
    "feng2022": "10.1007/978-981-19-0112-6",
    "jamil2025": "10.1145/3721145.3730424",
    "huang2024": "10.1145/3620665.3640353",
    "udayashankar2024": "10.1145/3652892.3700766",
    "zhou2022": "10.1109/ipccc55026.2022.9894295",
    "wan2022": "10.1109/iccd56317.2022.00034",
    "ye2022": "10.1109/dcc52660.2022.00103",
    "ellappan2023": "10.1007/s00500-023-09290-7",
    "zhao2024": "10.1145/3685278",
    "song2024": "10.1109/tdsc.2023.3334475",
    "su2023": "10.1109/icpads60453.2023.00407",
    "li2025rewrite": "10.1109/iccd65941.2025.00071",
    "dong2023": "10.1109/iccd58817.2023.00051",
    "pang2026": "10.1145/3767317",
    "jin2023": "10.1109/tpds.2023.3290770",
    "udayashankar2026": "10.1145/3797270",
    "chen2022": "10.1109/sc41404.2022.00060",
    # -- hashing cost and acceleration ------------------------------------
    "li2024sha": "10.1109/iciba62489.2024.10869248",
    "suhaili2022": "10.47836/pjst.30.1.32",
    "abdullah2025": "10.1109/access.2025.3546723",
    # -- MPI and parallel programming -------------------------------------
    "wilkins2022": "10.1109/cluster51413.2022.00030",
    "alizadeh2022": "10.1145/3555819.3555857",
    "cho2023": "10.1007/s11227-023-05340-x",
    "peng2023": "10.1145/3581784.3607074",
    "utrera2026": "10.1016/j.parco.2026.103207",
    "bhowmik2024": "10.1109/ccis63231.2024.10932120",
    "rocco2024": "10.1016/j.procs.2024.07.009",
    "rocco2025": "10.1016/j.jpdc.2025.105156",
    "zhai2023": "10.1007/978-981-99-4366-1",
    "dasilva2022": "10.3390/electronics11050689",
    # -- concurrency and memory hierarchy --------------------------------
    "castro2025": "10.3390/math13172820",
    "mohamed2023": "10.1038/s41598-023-34297-3",
    "cui2023": "10.1145/3605573.3605590",
    "denis2025": "10.1109/ipdps64566.2025.00090",
    # -- storage, object stores, cloud -----------------------------------
    "ren2024": "10.1145/3629526.3645053",
    "doekemeijer2025": "10.1109/iiswc66894.2025.00037",
    "haas2023": "10.14778/3598581.3598584",
    "purandare2022": "10.1145/3503646.3524293",
    "adegboyega2024": "10.1109/ccnc51664.2024.10454778",
    "parast2025": "10.1016/j.future.2024.107571",
    "tosato2025": "10.1145/3731599.3767427",
    "gan2024": "10.1109/nas63802.2024.10781352",
    "kim2024": "10.1007/s10586-024-04438-y",
    "latham2024": "10.1109/scw63240.2024.00171",
    "astsatryan2026": "10.1109/access.2026.3664218",
    "rangaswami2022": "10.1109/nas55553.2022.9925329",
    "hoseiny2025": "10.1109/cloud67622.2025.00039",
    "zafar2024": "10.1145/3629527.3653664",
    # -- methodology and reproducibility ---------------------------------
    "parashar2022": "10.1109/mc.2022.3158156",
    "leboudec2022": "10.1145/3543146.3543151",
    "pritchard2025": "10.1016/j.future.2024.107684",
}


def crossref(doi: str, cache: dict) -> dict:
    for rec in cache.values():
        for m in rec.get("matches", []):
            if m.get("doi", "").lower() == doi.lower():
                return m
    url = f"https://api.crossref.org/works/{doi}"
    req = urllib.request.Request(url, headers={"User-Agent": f"thesis-refbuild/1.0 (mailto:{MAILTO})"})
    with urllib.request.urlopen(req, timeout=30) as fh:
        item = json.load(fh)["message"]
    authors = item.get("author") or []
    issued = item.get("issued", {}).get("date-parts", [[None]])[0]
    return {
        "doi": item.get("DOI"),
        "title": (item.get("title") or [""])[0],
        "authors": [{"family": a.get("family", ""), "given": a.get("given", "")} for a in authors],
        "year": issued[0] if issued else None,
        "venue": (item.get("container-title") or [""])[0],
        "type": item.get("type"),
        "volume": item.get("volume"),
        "issue": item.get("issue"),
        "page": item.get("page") or item.get("article-number"),
        "publisher": item.get("publisher"),
    }


def yaml_str(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def entry(key: str, rec: dict) -> str:
    title = re.sub(r"<[^>]+>", "", rec["title"]).replace("\n", " ").strip()
    title = re.sub(r"\s{2,}", " ", title)
    year = rec["year"]
    kind = rec["type"]
    authors = [a for a in rec["authors"] if a["family"]]
    lines = [f"{key}:"]
    venue = (rec.get("venue") or "").strip()
    if kind == "journal-article":
        lines.append("    type: article")
    elif kind == "proceedings-article":
        lines.append("    type: article")
    elif kind == "book":
        lines.append("    type: book")
    elif kind == "book-chapter":
        lines.append("    type: chapter")
    else:
        lines.append("    type: misc")
    lines.append(f"    title: {yaml_str(title)}")
    if authors:
        lines.append("    author:")
        for a in authors:
            name = f"{a['family']}, {a['given']}".strip(", ")
            lines.append(f"        - {yaml_str(name)}")
    lines.append(f"    date: {year}")
    parent_type = "periodical" if kind == "journal-article" else "proceedings"
    if kind in ("journal-article", "proceedings-article", "book-chapter"):
        lines.append("    parent:")
        lines.append(f"        type: {parent_type}")
        lines.append(f"        title: {yaml_str(venue)}")
        if rec.get("volume"):
            lines.append(f"        volume: {rec['volume']}")
        if rec.get("issue"):
            lines.append(f"        issue: {rec['issue']}")
    else:
        if venue:
            lines.append(f"    publisher: {yaml_str(rec.get('publisher') or venue)}")
    page = rec.get("page") or PAGES.get(key)
    if page:
        lines.append(f"    page-range: {yaml_str(page)}")
    lines.append("    serial-number:")
    lines.append(f"        doi: {yaml_str(rec['doi'])}")
    return "\n".join(lines) + "\n"


# Records whose Crossref entry carries neither a page range nor an article
# number, but whose publisher page fixes one.  Used only for the page field.
PAGES = {
    "mohamed2023": "7313",
}


def main() -> None:
    cache = {}
    if os.path.isfile(CACHE):
        with open(CACHE, encoding="utf-8") as fh:
            cache = json.load(fh)
    blocks = [CLASSICS.strip() + "\n"]
    failures = []
    for key, doi in RECENT.items():
        try:
            rec = crossref(doi, cache)
        except Exception as exc:
            failures.append((key, doi, str(exc)))
            continue
        if not rec.get("year") or rec["year"] < 2022:
            failures.append((key, doi, f"year={rec.get('year')} outside 2022-2026"))
            continue
        blocks.append(entry(key, rec))
        time.sleep(0.05)
    if failures:
        for f in failures:
            print("FAILED", *f, file=sys.stderr)
        sys.exit(f"{len(failures)} reference(s) could not be verified")
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(blocks))
    n_classic = CLASSICS.count("\n    type:") + 1
    print(f"wrote {OUT}")
    print(f"seminal entries: {n_classic}")
    print(f"verified 2022-2026 entries: {len(RECENT)}")
    print(f"recent share: {len(RECENT) / (len(RECENT) + n_classic) * 100:.1f}%")


if __name__ == "__main__":
    main()
