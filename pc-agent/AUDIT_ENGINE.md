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

## Optional bank statement reconciliation input

Use a normalized bank statement and matching bank ledger export. Matching is deliberately strict: reference, amount and direction must all match. Rows without a reference or with ambiguous duplicates are not auto-matched.

```json
{
  "bank_reconciliation": {
    "books": [{
      "reference": "NEFT123",
      "amount": "5000.00",
      "direction": "credit",
      "date": "20261201",
      "voucher_type": "Receipt",
      "voucher_number": "R-14",
      "ledger": "ABC Traders"
    }],
    "statement": [{
      "reference": "NEFT123",
      "amount": "5000.00",
      "direction": "credit",
      "date": "20261201",
      "description": "Customer receipt"
    }]
  }
}
```

## Optional GSTR-3B summary comparison

Compare books totals with the filed GSTR-3B summary for the same tax period. Only fields present on both sides are compared. This is a summary-level difference check, not a complete return validation.

```json
{
  "gstr3b_reconciliation": {
    "period": "2026-11",
    "books": {
      "outward_taxable_value": "100000.00",
      "igst": "0.00",
      "cgst": "9000.00",
      "sgst": "9000.00",
      "cess": "0.00"
    },
    "filed": {
      "outward_taxable_value": "95000.00",
      "igst": "0.00",
      "cgst": "8550.00",
      "sgst": "8550.00",
      "cess": "0.00"
    }
  }
}
```

## Tally XML extraction (basic)
```sh
python audit_engine.py tally-export.xml --format tally-xml --output extracted-report.json
```
The basic XML extractor currently reads voucher identity, party GSTIN (when exported), and both common ledger-entry list tags. It does not infer taxable value or tax totals from ledger names. It does not infer tax values from every Tally XML dialect. GSTR-2B vs purchase-register reconciliation is available only through the normalized JSON structure above. GSTR-3B is checked at summary-total level only; late fees, interest, ITC eligibility and complete table-wise validation are not implemented yet. Bank reconciliation is available only through the strict normalized JSON schema above; narration-based or fuzzy matching is not performed.

## Important limitations
This is an initial, testable audit-engine foundation—not a completed Android product. Validate with copies/sample exports before using business data. GSTIN format validation is not a live GST Portal check.
