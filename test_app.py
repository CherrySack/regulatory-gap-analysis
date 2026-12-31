"""Tests for the standalone workspace."""
import io
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlencode
import app

PID = 66

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = app.Store(Path(self.temp.name) / "test.sqlite3")
        self.store.seed()
        self.web = app.application(self.store)

    def request(self, path, method="GET", data=None):
        body = urlencode(data or {}).encode()
        response = {}
        def start(status, headers):
            response.update(status=status, headers=dict(headers))
        env = {"PATH_INFO": path, "REQUEST_METHOD": method, "QUERY_STRING": "", "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body)}
        response["body"] = b"".join(self.web(env, start)).decode()
        return response

    def test_home_and_workspace(self):
        self.assertEqual(set(app.PROJECTS), {PID})
        self.assertEqual(self.request("/")["status"], "200 OK")
        self.assertIn(app.PROJECTS[PID]["title"], self.request(f"/p/{PID}")["body"])

    def test_example_metric(self):
        row = self.store.list(PID)[0]
        self.assertIn('Maturity gap 2 levels', app.metric(PID, row["data"]))

    def test_edit_archive_restore(self):
        row = self.store.list(PID)[0]
        data = dict(row["data"], name="Updated example")
        rid = row["id"]
        self.assertEqual(self.request(f"/p/{PID}/edit/{rid}", "POST", data)["status"], "303 See Other")
        self.assertEqual(self.store.get(PID, rid)["data"]["name"], "Updated example")
        self.request(f"/p/{PID}/archive/{rid}", "POST")
        self.assertTrue(self.store.get(PID, rid)["archived"])
        self.request(f"/p/{PID}/restore/{rid}", "POST")
        self.assertFalse(self.store.get(PID, rid)["archived"])

    def test_missing_owner_is_rejected(self):
        data = dict(self.store.list(PID)[0]["data"], owner="")
        self.assertEqual(self.request(f"/p/{PID}/new", "POST", data)["status"], "400 Bad Request")

    def test_export(self):
        result = self.request("/export")
        self.assertEqual(len(app.json.loads(result["body"])), 5)


    def test_search_and_import(self):
        row = self.store.list(PID)[0]
        response = self.request("/import", "POST", {"payload": app.json.dumps([row])})
        self.assertEqual(response["status"], "303 See Other")
        self.assertEqual(len(self.store.list(PID)), 6)
        invalid = self.request("/import", "POST", {"payload": "[{}]"})
        self.assertEqual(invalid["status"], "400 Bad Request")
        self.assertEqual(len(self.store.list(PID)), 6)

if __name__ == "__main__":
    unittest.main()
