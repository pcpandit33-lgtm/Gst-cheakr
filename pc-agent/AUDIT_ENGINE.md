# GST Checker — GST/Tally Audit Engine (Phase 1)

## What this module does
- Reads a normalized JSON export and checks duplicate voucher keys (voucher type + number + date).
- Checks invoice arithmetic only when taxable value, CGST, SGST, IGST and invoice total are all present.
- Checks the format of a GSTIN only when a GSTIN was supplied.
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

## Tally XML extraction (basic)
```sh
python audit_engine.py tally-export.xml --format tally-xml --output extracted-report.json
```
The basic XML extractor currently reads voucher identity and ledger lines only. It does not infer tax values from every Tally XML dialect. GST return / 2B / bank-statement reconciliation and broader voucher checks are later integrations, not claimed as implemented here.

## Important limitations
This is an initial, testable audit-engine foundation—not a completed Android product. Validate with copies/sample exports before using business data. GSTIN format validation is not a live GST Portal check.
