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


    # GSTR-2B vs purchase register: match only on supplied supplier GSTIN + invoice number.
    recon = data.get("gstr2b_reconciliation", {})
    if recon:
        if not isinstance(recon, dict):
            raise ValueError("'gstr2b_reconciliation' must be an object")
        books = recon.get("books", [])
        portal = recon.get("gstr2b", [])
        if not isinstance(books, list) or not isinstance(portal, list):
            raise ValueError("GSTR-2B reconciliation books/gstr2b must be lists")

        def invoice_key(row):
            if not isinstance(row, dict):
                return None
            gstin = str(row.get("supplier_gstin", "")).strip().upper()
            inv = str(row.get("invoice_number", "")).strip().casefold()
            return (gstin, inv) if gstin and inv else None

        books_map: dict[tuple, list[dict]] = defaultdict(list)
        portal_map: dict[tuple, list[dict]] = defaultdict(list)
        for row in books:
            key = invoice_key(row)
            if key:
                books_map[key].append(row)
        for row in portal:
            key = invoice_key(row)
            if key:
                portal_map[key].append(row)

        for key in set(books_map) | set(portal_map):
            b_rows, p_rows = books_map.get(key, []), portal_map.get(key, [])
            if len(b_rows) > 1 or len(p_rows) > 1:
                continue  # Ambiguous duplicate keys are not auto-matched.
            if b_rows and not p_rows:
                row = b_rows[0]
                findings.append(finding(
                    "BOOKS_ONLY_INVOICE", "high", "Purchase register में invoice है, GSTR-2B में नहीं मिला",
                    company, {"voucher_type": "Purchase", "voucher_number": row.get("invoice_number", ""),
                              "date": row.get("date", ""), "party_ledger": row.get("supplier_name", "")},
                    "दिए गए purchase register में supplier invoice मौजूद है, लेकिन दिए गए GSTR-2B data में matching GSTIN और invoice number नहीं मिला।",
                    "इस invoice का ITC अभी उपलब्ध/मिलान योग्य न हो सकता है; कारण supplier filing या data mismatch हो सकता है।",
                    "Supplier GSTIN, invoice number और period जाँचें; supplier से filing/correction की पुष्टि करें।",
                    {"source": "gstr2b_reconciliation", "match_key": {"supplier_gstin": key[0], "invoice_number": key[1]},
                     "books_record": row, "gstr2b_record": None}
                ))
            elif p_rows and not b_rows:
                row = p_rows[0]
                findings.append(finding(
                    "GSTR2B_ONLY_INVOICE", "medium", "GSTR-2B में invoice है, purchase register में नहीं मिला",
                    company, {"voucher_type": "Purchase", "voucher_number": row.get("invoice_number", ""),
                              "date": row.get("date", ""), "party_ledger": row.get("supplier_name", "")},
                    "दिए गए GSTR-2B data में invoice मौजूद है, लेकिन purchase register में matching GSTIN और invoice number नहीं मिला।",
                    "Books में purchase छूट सकता है या invoice गलत period/ledger में दर्ज हो सकता है।",
                    "मूल invoice और accounting period जाँचें; वास्तविक purchase होने पर ही सही books entry करें।",
                    {"source": "gstr2b_reconciliation", "match_key": {"supplier_gstin": key[0], "invoice_number": key[1]},
                     "books_record": None, "gstr2b_record": row}
                ))
            else:
                b, p = b_rows[0], p_rows[0]
                differences = {}
                for field in ("taxable_value", "tax_total"):
                    bv, pv = dec(b.get(field)), dec(p.get(field))
                    if bv is not None and pv is not None and abs(bv - pv) > CENT:
                        differences[field] = {"books": str(bv), "gstr2b": str(pv), "difference": str(bv - pv)}
                if differences:
                    findings.append(finding(
                        "GSTR2B_VALUE_MISMATCH", "high", "Purchase register और GSTR-2B रकम में अंतर",
                        company, {"voucher_type": "Purchase", "voucher_number": b.get("invoice_number", ""),
                                  "date": b.get("date", ""), "party_ledger": b.get("supplier_name", "")},
                        "Matching supplier GSTIN और invoice number पर taxable value/tax total अलग है।",
                        "ITC reconciliation और GST return figures में अंतर आ सकता है।",
                        "मूल tax invoice, credit/debit note और सही return period देखकर दोनों records मिलाएँ।",
                        {"source": "gstr2b_reconciliation", "match_key": {"supplier_gstin": key[0], "invoice_number": key[1]},
                         "differences": differences, "books_record": b, "gstr2b_record": p}
                    ))



    # GSTR-3B summary comparison: compare only totals explicitly present on both sides.
    return_recon = data.get("gstr3b_reconciliation", {})
    if return_recon:
        if not isinstance(return_recon, dict):
            raise ValueError("'gstr3b_reconciliation' must be an object")
        books_totals = return_recon.get("books", {})
        filed_totals = return_recon.get("filed", {})
        if not isinstance(books_totals, dict) or not isinstance(filed_totals, dict):
            raise ValueError("gstr3b_reconciliation books/filed must be objects")
        differences = {}
        for field in ("outward_taxable_value", "igst", "cgst", "sgst", "cess"):
            book_value, filed_value = dec(books_totals.get(field)), dec(filed_totals.get(field))
            if book_value is not None and filed_value is not None and abs(book_value - filed_value) > CENT:
                differences[field] = {
                    "books": str(book_value), "filed": str(filed_value),
                    "difference": str(book_value - filed_value)
                }
        if differences:
            findings.append(finding(
                "GSTR3B_SUMMARY_MISMATCH", "high", "Books और filed GSTR-3B summary में अंतर",
                company, {"voucher_type": "GSTR-3B", "voucher_number": return_recon.get("period", ""),
                          "date": return_recon.get("period", ""), "party_ledger": "Output GST summary"},
                "दिए गए books totals और filed GSTR-3B totals में एक या अधिक tax heads का अंतर है।",
                "GST liability और return reporting में अंतर या गलत period mapping हो सकती है।",
                "GSTR-1, sales register, credit/debit notes और filed GSTR-3B की उसी period की summary मिलाकर जाँचें।",
                {"source": "gstr3b_reconciliation", "period": return_recon.get("period"),
                 "differences": differences, "books_totals": books_totals, "filed_totals": filed_totals}
            ))

    # Bank reconciliation uses exact bank reference + amount + direction only.
    bank_recon = data.get("bank_reconciliation", {})
    if bank_recon:
        if not isinstance(bank_recon, dict):
            raise ValueError("'bank_reconciliation' must be an object")
        book_rows = bank_recon.get("books", [])
        statement_rows = bank_recon.get("statement", [])
        if not isinstance(book_rows, list) or not isinstance(statement_rows, list):
            raise ValueError("bank_reconciliation books/statement must be lists")

        def bank_key(row):
            if not isinstance(row, dict):
                return None
            ref = str(row.get("reference", "")).strip().casefold()
            amount = dec(row.get("amount"))
            direction = str(row.get("direction", "")).strip().casefold()
            if not ref or amount is None or direction not in ("debit", "credit"):
                return None
            return (ref, str(abs(amount)), direction)

        book_map: dict[tuple, list[dict]] = defaultdict(list)
        statement_map: dict[tuple, list[dict]] = defaultdict(list)
        for row in book_rows:
            key = bank_key(row)
            if key:
                book_map[key].append(row)
        for row in statement_rows:
            key = bank_key(row)
            if key:
                statement_map[key].append(row)

        for key in set(book_map) | set(statement_map):
            b_rows, s_rows = book_map.get(key, []), statement_map.get(key, [])
            if len(b_rows) > 1 or len(s_rows) > 1:
                continue
            if b_rows and not s_rows:
                row = b_rows[0]
                findings.append(finding(
                    "BANK_BOOKS_ONLY", "medium", "Books में bank entry है, statement में matching entry नहीं मिली",
                    company, {"voucher_type": row.get("voucher_type", "Bank"), "voucher_number": row.get("voucher_number", ""),
                              "date": row.get("date", ""), "party_ledger": row.get("ledger", "")},
                    "Books में reference और amount वाली bank entry है, लेकिन दिए statement में exact matching reference नहीं मिला।",
                    "Uncleared cheque, timing difference, गलत reference या गलत entry हो सकती है।",
                    "Bank statement की date range और reference जाँचें; बिना पुष्टि entry delete या alter न करें।",
                    {"source": "bank_reconciliation", "match_key": {"reference": key[0], "amount": key[1], "direction": key[2]},
                     "books_record": row, "statement_record": None}
                ))
            elif s_rows and not b_rows:
                row = s_rows[0]
                findings.append(finding(
                    "BANK_STATEMENT_ONLY", "medium", "Bank statement में entry है, books में matching entry नहीं मिली",
                    company, {"voucher_type": "Bank", "voucher_number": "", "date": row.get("date", ""),
                              "party_ledger": row.get("description", "")},
                    "दिए bank statement में reference और amount वाली entry है, लेकिन books में exact matching reference नहीं मिला।",
                    "Bank charges, interest, receipt/payment या unrecorded transaction हो सकता है।",
                    "Statement narration और supporting document देखकर सही ledger/voucher तय करें।",
                    {"source": "bank_reconciliation", "match_key": {"reference": key[0], "amount": key[1], "direction": key[2]},
                     "books_record": None, "statement_record": row}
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
            "GSTR-3B या bank statement का मिलान इस संस्करण में उपलब्ध नहीं है।",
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
        for line in node.iter():
            if line.tag.upper() not in ("ALLLEDGERENTRIES.LIST", "LEDGERENTRIES.LIST"):
                continue
            entries.append({
                "ledger": (line.findtext("LEDGERNAME") or "").strip(),
                "amount": (line.findtext("AMOUNT") or "").strip()
            })
        voucher_type = get("VOUCHERTYPENAME") or node.attrib.get("VCHTYPE", "")
        vouchers.append({
            "voucher_type": voucher_type,
            "voucher_number": get("VOUCHERNUMBER") or get("REFERENCE"),
            "date": get("DATE"),
            "party_ledger": get("PARTYLEDGERNAME"),
            "party_gstin": get("PARTYGSTIN") or get("GSTIN"),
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
