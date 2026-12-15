#!/usr/bin/env python3
"""Evidence-first GST/Tally audit engine.

Input is a normalized JSON export. This engine deliberately reports only checks
supported by supplied fields; it never edits source books or files.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
CENT = Decimal("0.01")


def dec(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value).replace(",", "").strip()).quantize(CENT)
    except (InvalidOperation, ValueError):
        return None


def finding(rule: str, severity: str, title: str, company: str, voucher: dict,
            what: str, impact: str, correction: str, evidence: dict) -> dict:
    return {
        "rule_id": rule, "severity": severity, "title": title,
        "company": company or "कंपनी का नाम उपलब्ध नहीं",
        "voucher_type": voucher.get("voucher_type", "उपलब्ध नहीं"),
        "voucher_number": voucher.get("voucher_number", "उपलब्ध नहीं"),
        "date": voucher.get("date", "उपलब्ध नहीं"),
        "party_ledger": voucher.get("party_ledger", "उपलब्ध नहीं"),
        "what_is_wrong": what, "possible_impact": impact,
        "suggested_correction": correction, "evidence": evidence,
        "requires_user_review": True, "auto_changed": False,
    }


def audit(data: dict) -> dict:
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    company = str(data.get("company", "")).strip()
    vouchers = data.get("vouchers", [])
    if not isinstance(vouchers, list):
        raise ValueError("'vouchers' must be a list")

    findings: list[dict] = []
    groups: dict[tuple, list[dict]] = defaultdict(list)

    for index, v in enumerate(vouchers):
        if not isinstance(v, dict):
            continue
        vtype = str(v.get("voucher_type", "")).strip()
        number = str(v.get("voucher_number", "")).strip()
        date = str(v.get("date", "")).strip()
        party = str(v.get("party_ledger", "")).strip()
        if vtype and number and date:
            groups[(vtype.casefold(), number.casefold(), date)].append(v)

        # Validate GSTIN only if supplied; no inference about registration.
        gstin = str(v.get("party_gstin", "")).strip().upper()
        if gstin and not GSTIN_RE.fullmatch(gstin):
            findings.append(finding(
                "GSTIN_FORMAT", "high", "पार्टी का GSTIN प्रारूप गलत",
                company, v, "दिए गए GSTIN का 15-अक्षर वाला मान्य प्रारूप नहीं है।",
                "गलत GSTIN से invoice reporting या ITC matching में समस्या हो सकती है।",
                "पार्टी के GST registration certificate/आधिकारिक रिकॉर्ड से GSTIN मिलाकर सही करें।",
                {"source": "input JSON", "field": "party_gstin", "value": gstin, "voucher_index": index}
            ))

        # Arithmetic check only when all four totals are explicitly supplied.
        taxable = dec(v.get("taxable_value"))
        cgst = dec(v.get("cgst"))
        sgst = dec(v.get("sgst"))
        igst = dec(v.get("igst"))
        invoice_total = dec(v.get("invoice_total"))
        components = [taxable, cgst, sgst, igst, invoice_total]
        if all(x is not None for x in components):
            calculated = taxable + cgst + sgst + igst
            difference = (invoice_total - calculated).quantize(CENT)
            if abs(difference) > CENT:
                findings.append(finding(
                    "INVOICE_TAX_TOTAL_MISMATCH", "high", "Invoice total और tax breakup में अंतर",
                    company, v,
                    f"Taxable value + CGST + SGST + IGST = ₹{calculated}; दर्ज invoice total = ₹{invoice_total}; अंतर = ₹{difference}.",
                    "गलत invoice value से books, GST return और reconciliation में अंतर आ सकता है।",
                    "मूल tax invoice से taxable value और tax heads जाँचें; सही voucher तय करके ही संशोधन करें।",
                    {"source": "input JSON", "fields": {
                        "taxable_value": str(taxable), "cgst": str(cgst), "sgst": str(sgst),
                        "igst": str(igst), "invoice_total": str(invoice_total),
                        "calculated_total": str(calculated), "difference": str(difference)
                    }, "voucher_index": index}
                ))

    for key, entries in groups.items():
        if len(entries) > 1:
            for v in entries:
                findings.append(finding(
                    "DUPLICATE_VOUCHER_KEY", "medium", "एक जैसे voucher की संभावित duplicate entry",
                    company, v,
                    f"Voucher type, number और date का combination {len(entries)} बार मिला: {key[0]}, {key[1]}, {key[2]}.",
                    "यदि ये एक ही transaction हैं तो books में रकम दो बार दर्ज हो सकती है।",
                    "मूल bill और ledger narration देखकर पुष्टि करें; अलग-अलग transactions हों तो voucher number/date का आधार दर्ज करें।",
                    {"source": "input JSON", "duplicate_count": len(entries),
                     "matching_key": {"voucher_type": key[0], "voucher_number": key[1], "date": key[2]}}
                ))

    return {
        "schema_version": 1, "engine": "GST Checker Evidence Audit",
        "company": company or None, "voucher_count": len(vouchers),
        "finding_count": len(findings), "findings": findings,
        "summary": {
            "high": sum(f["severity"] == "high" for f in findings),
            "medium": sum(f["severity"] == "medium" for f in findings),
            "low": sum(f["severity"] == "low" for f in findings),
        },
        "limitations": [
            "यह जाँच केवल उपलब्ध export fields पर आधारित है।",
            "GSTIN की वैधता का live GST Portal verification नहीं किया जाता।",
            "GSTR-2B/3B या bank statement से मिलान तभी होगा जब संबंधित data भी दिया जाए।",
            "कोई voucher या ledger अपने-आप बदला नहीं जाता।"
        ]
    }


def parse_tally_xml(path: str) -> dict:
    """Extract basic voucher identity and ledger lines from a Tally XML export."""
    root = ET.parse(path).getroot()
    company = root.findtext(".//COMPANY") or root.findtext(".//SVCURRENTCOMPANY") or ""
    vouchers = []
    for node in root.findall(".//VOUCHER"):
        def get(tag: str) -> str:
            return (node.findtext(tag) or "").strip()
        entries = []
        for line in node.findall(".//ALLLEDGERENTRIES.LIST"):
            entries.append({
                "ledger": (line.findtext("LEDGERNAME") or "").strip(),
                "amount": (line.findtext("AMOUNT") or "").strip()
            })
        vouchers.append({
            "voucher_type": get("VOUCHERTYPENAME"),
            "voucher_number": get("VOUCHERNUMBER"),
            "date": get("DATE"),
            "party_ledger": get("PARTYLEDGERNAME"),
            "ledger_entries": entries
        })
    return {"company": company, "vouchers": vouchers}


def main() -> int:
    parser = argparse.ArgumentParser(description="Evidence-first GST/Tally audit")
    parser.add_argument("input", help="Normalized JSON file or Tally XML export")
    parser.add_argument("--format", choices=("json", "tally-xml"), default="json")
    parser.add_argument("--output", help="Output report JSON path (default stdout)")
    args = parser.parse_args()
    try:
        data = parse_tally_xml(args.input) if args.format == "tally-xml" else json.loads(Path(args.input).read_text(encoding="utf-8"))
        report = audit(data)
        rendered = json.dumps(report, ensure_ascii=False, indent=2)
        if args.output:
            Path(args.output).write_text(rendered + "\n", encoding="utf-8")
        else:
            print(rendered)
        return 0
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
