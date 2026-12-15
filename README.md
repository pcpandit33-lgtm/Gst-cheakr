# GST Checker

Android companion app and a read-only Windows PC agent for reviewing exported accounting data.

## Current scope

- Secure connection from the Android app to the PC agent over HTTPS (recommended: Tailscale Serve).
- Browse only folders explicitly allowlisted when starting the PC agent.
- Download/open files from those folders (maximum 25 MB per file).
- Run an evidence-first audit on normalized JSON exports, including GSTR-2B vs purchase-register, GSTR-3B summary comparison, strict-reference bank reconciliation, and basic Tally XML exports.
- Findings show the issue, voucher identity, possible impact, suggested correction and evidence.
- The audit engine never edits Tally data, source files, vouchers or ledgers.

## PC agent setup (Windows)

1. Install Python 3.10 or newer.
2. Download/clone this repository on the PC.
3. Open Command Prompt in the `pc-agent` folder.
4. Set a long random token (at least 24 characters):
   `set PANDITJI_TOKEN=replace-with-a-long-random-secret`
5. Start the agent with only the folders you intend to share:
   `python agent.py --roots "D:\\TallyExports;D:\\GSTReports"`
6. For remote access, install and sign in to Tailscale, then run:
   `tailscale serve --bg http://127.0.0.1:8765`
7. In the Android app, enter the HTTPS Tailscale Serve address and the same token.

Do not expose port 8765 directly to the public internet. Do not allowlist the Windows, Program Files, user profile root, or other folders containing private data. Share only a dedicated export folder.

## GST audit input

For reliable arithmetic and duplicate checks, prepare a UTF-8 JSON file using the schema and sample in [pc-agent/AUDIT_ENGINE.md](pc-agent/AUDIT_ENGINE.md). Select that file in the Android browser and choose **GST ऑडिट चलाएँ**.

Basic Tally XML parsing currently extracts voucher type, number, date, party ledger and ledger entries. It does not yet reliably map all Tally GST tax fields across different export dialects. Use normalized JSON for invoice arithmetic and GSTIN format checks.

## Tests and build

- Python tests: `python -m unittest discover -s pc-agent -p "test_*.py" -v`
- Android debug build: `gradle assembleDebug --no-daemon`
- GitHub Actions runs Python audit tests before building the Android debug APK.

A successful build is not the same as a full GST compliance certification. Review all findings against original invoices, returns and bank records before taking action.
