"""Akoma Ntoso 3.0 export of logged notices (plan P2: "a standards nod").

    python -I src/ledger/akn.py         # every current notice -> data/cache/akn/<log index>.xml

Each notice is an AKN `doc` (name: its notice type). AKN's `officialGazette` is a whole Gazette issue; Asol logs
notices one by one, so issues are not exported. FRBR URIs follow the AKN naming convention with country `bd`,
the issuer as the author and the memo number as the number; the body is the canonical text, one `p` per line.
Asol's own evidence (log index, leaf hash, source URL, raw file hash, status) goes in `proprietary`.
Not checked against the AKN XML schema, which is not in this repository.
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runs under -I

from src.ledger import merkle  # noqa: E402

NS = "http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
ASOL = "https://asol.example/ns/1"  # shortcut: placeholder namespace, like the log origin; set at first release


def _uri_part(s):
    return re.sub(r"[^0-9A-Za-z.-]+", "-", s).strip("-") or "-"


def export(row):
    """One logged notice version (a store row) as an AKN XML string."""
    ET.register_namespace("", NS)
    ET.register_namespace("asol", ASOL)
    q = lambda tag: f"{{{NS}}}{tag}"  # noqa: E731
    kind = "notice" if row["notice_type"] in (None, "UNKNOWN") else row["notice_type"].lower().replace("_", "")
    work = f"/akn/bd/doc/{kind}/{_uri_part(row['issuer_code'])}/{row['issued_on']}/{_uri_part(row['memo_no'])}"
    root = ET.Element(q("akomaNtoso"))
    doc = ET.SubElement(root, q("doc"), name=kind)
    meta = ET.SubElement(doc, q("meta"))
    ident = ET.SubElement(meta, q("identification"), source="#asol")
    for level, uri, date, name in (("FRBRWork", work, row["issued_on"], "issued"),
                                   ("FRBRExpression", work + "/ben@", row["issued_on"], "issued"),
                                   ("FRBRManifestation", work + "/ben@/!main.xml", row["recorded_from"][:10], "logged")):
        el = ET.SubElement(ident, q(level))
        ET.SubElement(el, q("FRBRthis"), value=uri + ("/!main" if level == "FRBRWork" else ""))
        ET.SubElement(el, q("FRBRuri"), value=uri)
        ET.SubElement(el, q("FRBRdate"), date=date, name=name)
        ET.SubElement(el, q("FRBRauthor"), href="#" + _uri_part(row["issuer_code"]))
        if level == "FRBRWork":
            ET.SubElement(el, q("FRBRcountry"), value="bd")
            ET.SubElement(el, q("FRBRnumber"), value=row["memo_no"])
        if level == "FRBRExpression":
            ET.SubElement(el, q("FRBRlanguage"), language="ben")
    refs = ET.SubElement(meta, q("references"), source="#asol")
    ET.SubElement(refs, q("TLCOrganization"), eId="asol", href="/ontology/organization/asol", showAs="Asol")
    ET.SubElement(refs, q("TLCOrganization"), eId=_uri_part(row["issuer_code"]),
                  href=f"/ontology/organization/bd/{_uri_part(row['issuer_code'])}", showAs=row["issuer_code"])
    prop = ET.SubElement(meta, q("proprietary"), source="#asol")
    evidence = {"versionId": row["version_id"], "logIndex": str(row["log_index"]),
                "leafSha256": merkle.leaf_hash(row["leaf"]).hex(), "sourceUrl": row["source_url"],
                "rawSha256": row["raw_sha256"], "textSha256": row["text_sha256"],
                "status": row["status_reason"] or "current"}
    for k, v in evidence.items():
        ET.SubElement(prop, f"{{{ASOL}}}{k}").text = v
    preface = ET.SubElement(ET.SubElement(doc, q("preface")), q("p"))
    ET.SubElement(preface, q("docNumber")).text = row["memo_no"]
    preface.append(ET.Element(q("docDate"), date=row["issued_on"]))
    preface[-1].text = row["issued_on"]
    body = ET.SubElement(doc, q("mainBody"))
    for line in row["text_canon"].split("\n"):
        if line.strip():
            ET.SubElement(body, q("p")).text = line
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


if __name__ == "__main__":
    from src.ingest import CACHE, DB
    from src.ledger.store import Store
    out = CACHE / "akn"
    out.mkdir(exist_ok=True)
    rows = Store(str(DB)).current()
    for r in rows:
        (out / f"{r['log_index']}.xml").write_text(export(r), encoding="utf-8")
    print(f"wrote {len(rows)} notices to {out.relative_to(ROOT)}")
