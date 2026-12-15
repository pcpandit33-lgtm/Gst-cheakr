import unittest
from audit_engine import audit, parse_tally_xml


class AuditEngineTests(unittest.TestCase):
    def test_detects_tax_total_mismatch_with_evidence(self):
        report = audit({"company": "Demo", "vouchers": [{
            "voucher_type": "Sales", "voucher_number": "S-1", "date": "20261201",
            "party_ledger": "ABC", "taxable_value": "1000", "cgst": "90",
            "sgst": "90", "igst": "0", "invoice_total": "1200"
        }]})
        self.assertEqual(report["finding_count"], 1)
        item = report["findings"][0]
        self.assertEqual(item["rule_id"], "INVOICE_TAX_TOTAL_MISMATCH")
        self.assertFalse(item["auto_changed"])
        self.assertIn("difference", item["evidence"]["fields"])

    def test_duplicate_key_requires_same_type_number_date(self):
        base = {"voucher_type": "Purchase", "voucher_number": "P-7", "date": "20261201"}
        report = audit({"vouchers": [base, dict(base)]})
        self.assertEqual(report["finding_count"], 2)
        self.assertTrue(all(x["rule_id"] == "DUPLICATE_VOUCHER_KEY" for x in report["findings"]))

    def test_missing_optional_fields_do_not_create_false_positive(self):
        report = audit({"vouchers": [{"voucher_type": "Receipt", "voucher_number": "R1"}]})
        self.assertEqual(report["finding_count"], 0)


    def test_invalid_gstin_is_reported_with_source_value(self):
        report = audit({"vouchers": [{
            "voucher_type": "Sales", "voucher_number": "S-2", "date": "20261202",
            "party_gstin": "NOT-A-GSTIN"
        }]})
        self.assertEqual(report["finding_count"], 1)
        self.assertEqual(report["findings"][0]["rule_id"], "GSTIN_FORMAT")
        self.assertEqual(report["findings"][0]["evidence"]["value"], "NOT-A-GSTIN")

    def test_non_object_input_is_rejected(self):
        with self.assertRaises(ValueError):
            audit([])


    def test_gstr2b_flags_books_only_invoice(self):
        report = audit({"gstr2b_reconciliation": {
            "books": [{"supplier_gstin": "29ABCDE1234F1Z5", "invoice_number": "INV-1",
                       "date": "20261201", "supplier_name": "Supplier"}],
            "gstr2b": []
        }})
        self.assertEqual(report["finding_count"], 1)
        self.assertEqual(report["findings"][0]["rule_id"], "BOOKS_ONLY_INVOICE")
        self.assertIn("books_record", report["findings"][0]["evidence"])

    def test_gstr2b_flags_amount_mismatch(self):
        base = {"supplier_gstin": "29ABCDE1234F1Z5", "invoice_number": "INV-2"}
        report = audit({"gstr2b_reconciliation": {
            "books": [dict(base, taxable_value="1000", tax_total="180")],
            "gstr2b": [dict(base, taxable_value="1100", tax_total="198")]
        }})
        self.assertEqual(report["finding_count"], 1)
        self.assertEqual(report["findings"][0]["rule_id"], "GSTR2B_VALUE_MISMATCH")

    def test_bank_reconciliation_flags_statement_only_reference(self):
        report = audit({"bank_reconciliation": {
            "books": [],
            "statement": [{"reference": "NEFT123", "amount": "5000", "direction": "credit",
                           "date": "20261201", "description": "Customer receipt"}]
        }})
        self.assertEqual(report["finding_count"], 1)
        self.assertEqual(report["findings"][0]["rule_id"], "BANK_STATEMENT_ONLY")

    def test_gstr3b_summary_totals_mismatch(self):
        report = audit({"gstr3b_reconciliation": {
            "period": "2026-11",
            "books": {"outward_taxable_value": "100000", "cgst": "9000", "sgst": "9000"},
            "filed": {"outward_taxable_value": "95000", "cgst": "8550", "sgst": "8550"}
        }})
        self.assertEqual(report["finding_count"], 1)
        self.assertEqual(report["findings"][0]["rule_id"], "GSTR3B_SUMMARY_MISMATCH")
        self.assertIn("outward_taxable_value", report["findings"][0]["evidence"]["differences"])

    def test_tally_xml_extracts_voucher_identity_and_both_ledger_entry_tags(self):
        import tempfile
        from pathlib import Path

        xml = """<ENVELOPE><SVCURRENTCOMPANY>Demo Co</SVCURRENTCOMPANY>
        <TALLYMESSAGE><VOUCHER VCHTYPE="Sales">
          <DATE>20261201</DATE><VOUCHERNUMBER>S-9</VOUCHERNUMBER>
          <PARTYLEDGERNAME>ABC Traders</PARTYLEDGERNAME><PARTYGSTIN>08ABCDE1234F1Z5</PARTYGSTIN>
          <ALLLEDGERENTRIES.LIST><LEDGERNAME>Output CGST</LEDGERNAME><AMOUNT>-90</AMOUNT></ALLLEDGERENTRIES.LIST>
          <LEDGERENTRIES.LIST><LEDGERNAME>Sales</LEDGERNAME><AMOUNT>-1000</AMOUNT></LEDGERENTRIES.LIST>
        </VOUCHER></TALLYMESSAGE></ENVELOPE>"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tally.xml"
            path.write_text(xml, encoding="utf-8")
            data = parse_tally_xml(str(path))
        self.assertEqual(data["company"], "Demo Co")
        self.assertEqual(data["vouchers"][0]["voucher_type"], "Sales")
        self.assertEqual(data["vouchers"][0]["party_gstin"], "08ABCDE1234F1Z5")
        self.assertEqual(len(data["vouchers"][0]["ledger_entries"]), 2)

if __name__ == "__main__":
    unittest.main()
