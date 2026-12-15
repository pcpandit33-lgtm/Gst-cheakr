import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from agent import Handler


class AgentApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.sample = self.root / "sample.json"
        self.sample.write_text(json.dumps({
            "company": "Test Co",
            "vouchers": [{
                "voucher_type": "Sales", "voucher_number": "S-10",
                "date": "20261201", "taxable_value": "1000",
                "cgst": "90", "sgst": "90", "igst": "0",
                "invoice_total": "1200"
            }]
        }), encoding="utf-8")
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.token = "test-token-that-is-at-least-24-chars"
        self.server.roots = [self.root]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = "http://127.0.0.1:%d" % self.server.server_port

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.temp.cleanup()

    def get(self, path, token=None):
        headers = {}
        if token is not None:
            headers["Authorization"] = "Bearer " + token
        req = Request(self.base + path, headers=headers)
        return urlopen(req, timeout=3)

    def test_audit_endpoint_returns_evidence_report(self):
        with self.get("/api/audit?root=0&path=sample.json&format=json",
                      "test-token-that-is-at-least-24-chars") as response:
            report = json.loads(response.read().decode("utf-8"))
        self.assertEqual(report["finding_count"], 1)
        self.assertEqual(report["findings"][0]["rule_id"], "INVOICE_TAX_TOTAL_MISMATCH")
        self.assertFalse(report["findings"][0]["auto_changed"])

    def test_authentication_is_required(self):
        with self.assertRaises(HTTPError) as caught:
            self.get("/api/roots")
        self.assertEqual(caught.exception.code, 401)

    def test_path_traversal_is_rejected(self):
        with self.assertRaises(HTTPError) as caught:
            self.get("/api/audit?root=0&path=..%2Foutside.json&format=json",
                     "test-token-that-is-at-least-24-chars")
        self.assertEqual(caught.exception.code, 400)

    def test_post_cannot_change_data(self):
        req = Request(self.base + "/api/audit", data=b"{}", method="POST",
                      headers={"Authorization": "Bearer test-token-that-is-at-least-24-chars"})
        with self.assertRaises(HTTPError) as caught:
            urlopen(req, timeout=3)
        self.assertEqual(caught.exception.code, 405)


    def test_symlink_file_is_rejected(self):
        link = self.root / "linked.json"
        link.symlink_to(self.sample)
        with self.assertRaises(HTTPError) as caught:
            self.get("/api/audit?root=0&path=linked.json&format=json",
                     "test-token-that-is-at-least-24-chars")
        self.assertEqual(caught.exception.code, 400)

if __name__ == "__main__":
    unittest.main()
