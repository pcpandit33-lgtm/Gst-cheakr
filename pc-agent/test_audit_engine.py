import unittest
from audit_engine import audit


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


if __name__ == "__main__":
    unittest.main()
