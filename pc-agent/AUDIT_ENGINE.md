# GST Checker — GST/Tally Audit Engine (Phase 1)

## What this module does
- Reads a normalized JSON export and checks duplicate voucher keys (voucher type + number + date).
- Checks invoice arithmetic only when taxable value, CGST, SGST, IGST and invoice total are all present.
- Checks the format of a GSTIN only when a GSTIN was supplied.
- Compares supplied GSTR-2B invoice rows with purchase-register rows using supplier GSTIN + invoice number; flags books-only, 2B-only and value mismatches when supplied fields support the check.
- Produces Hindi findings with company, voucher type/number/date, party, impact, suggested correction and exact input evidence.
- Never writes back to Tally or silently changes a voucher.

## Run tests
```sh
cd pc-agent
python -m unittest -v
```

## Run on normalized JSON
```sh
python audit_engine.py sample_audit.json --output report.json
```

Expected JSON shape:
```json
{
  "company": "Demo Traders",
  "vouchers": [{
    "voucher_type": "Sales",
    "voucher_number": "S-101",
    "date": "20261201",
    "party_ledger": "ABC Traders",
    "party_gstin": "08ABCDE1234F1Z5",
    "taxable_value": "1000.00",
    "cgst": "90.00",
    "sgst": "90.00",
    "igst": "0.00",
    "invoice_total": "1180.00"
  }]
}
```

## Optional GSTR-2B reconciliation input

Add this sibling object beside `company` and `vouchers`. Provide normalized records from the same return period. Use tax totals as a single amount in `tax_total`; do not mix periods.

```json
{
  "gstr2b_reconciliation": {
    "books": [{
      "supplier_gstin": "29ABCDE1234F1Z5",
      "invoice_number": "INV-1",
      "date": "20261201",
      "supplier_name": "ABC Traders",
      "taxable_value": "1000.00",
      "tax_total": "180.00"
    }],
    "gstr2b": [{
      "supplier_gstin": "29ABCDE1234F1Z5",
      "invoice_number": "INV-1",
      "date": "20261201",
      "supplier_name": "ABC Traders",
      "taxable_value": "1000.00",
      "tax_total": "180.00"
    }]
  }
}
```

The matching key is supplier GSTIN + invoice number. Ambiguous duplicate keys are deliberately skipped rather than guessed. Missing/incorrect period, credit notes, amendments and supplier master mismatches still require human review.

## Tally XML extraction (basic)
```sh
python audit_engine.py tally-export.xml --format tally-xml --output extracted-report.json
```
The basic XML extractor currently reads voucher identity and ledger lines only. It does not infer tax values from every Tally XML dialect. GSTR-2B vs purchase-register reconciliation is available only through the normalized JSON structure above. GSTR-3B and bank-statement reconciliation are not implemented yet.

## Important limitations
This is an initial, testable audit-engine foundation—not a completed Android product. Validate with copies/sample exports before using business data. GSTIN format validation is not a live GST Portal check.
