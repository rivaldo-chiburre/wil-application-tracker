import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, validate  # noqa: E402


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app({
            "TESTING": True,
            "DATABASE": os.path.join(self.tmp.name, "test.sqlite"),
            "SECRET_KEY": "test",
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    # ----- helpers -----
    def token(self):
        self.client.get("/")  # make sure a session exists
        with self.client.session_transaction() as sess:
            if "_csrf" not in sess:
                sess["_csrf"] = "abc123"
            return sess["_csrf"]

    def post(self, url, data=None, **kwargs):
        data = dict(data or {})
        data["_csrf"] = self.token()
        return self.client.post(url, data=data, **kwargs)

    def add(self, **overrides):
        data = {"company": "Acme Networks", "role": "Network Technician",
                "location": "Johannesburg", "status": "Applied",
                "applied_on": "2027-01-10", "follow_up_on": "2027-01-24", "notes": ""}
        data.update(overrides)
        return self.post("/add", data, follow_redirects=True)

    # ----- tests -----
    def test_empty_home_page(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"No applications yet", r.data)

    def test_add_application_appears_on_home_page(self):
        r = self.add()
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Application added.", r.data)
        self.assertIn(b"Acme Networks", r.data)

    def test_missing_company_is_rejected(self):
        r = self.add(company="")
        self.assertEqual(r.status_code, 400)
        self.assertIn(b"Company is required.", r.data)

    def test_invalid_status_is_rejected(self):
        r = self.add(status="Hacked")
        self.assertEqual(r.status_code, 400)
        self.assertIn(b"Choose a valid status.", r.data)

    def test_follow_up_before_applied_is_rejected(self):
        r = self.add(applied_on="2027-02-01", follow_up_on="2027-01-01")
        self.assertEqual(r.status_code, 400)
        self.assertIn(b"cannot be before", r.data)

    def test_edit_application(self):
        self.add()
        r = self.post("/1/edit", {"company": "Acme Networks", "role": "Network Technician",
                                  "status": "Interview", "location": "", "applied_on": "",
                                  "follow_up_on": "", "notes": ""}, follow_redirects=True)
        self.assertIn(b"Application updated.", r.data)
        self.assertIn(b"Interview", r.data)

    def test_delete_application(self):
        self.add()
        r = self.post("/1/delete", follow_redirects=True)
        self.assertIn(b"Application deleted.", r.data)
        self.assertNotIn(b"Acme Networks", r.data)

    def test_status_filter(self):
        self.add(company="Alpha Corp", status="Applied")
        self.add(company="Beta Corp", status="Rejected")
        r = self.client.get("/?status=Rejected")
        self.assertIn(b"Beta Corp", r.data)
        self.assertNotIn(b"Alpha Corp", r.data)

    def test_unknown_application_is_404(self):
        self.assertEqual(self.client.get("/999/edit").status_code, 404)

    def test_post_without_csrf_token_is_rejected(self):
        r = self.client.post("/add", data={"company": "X", "role": "Y", "status": "Planned"})
        self.assertEqual(r.status_code, 400)

    def test_html_in_input_is_escaped(self):
        self.add(company="<script>alert(1)</script>")
        r = self.client.get("/")
        self.assertNotIn(b"<script>alert(1)</script>", r.data)
        self.assertIn(b"&lt;script&gt;", r.data)

    def test_validate_normalises_empty_optional_fields(self):
        data, errors = validate({"company": " A ", "role": "B", "status": "Planned"})
        self.assertEqual(errors, {})
        self.assertEqual(data["company"], "A")
        self.assertIsNone(data["location"])
        self.assertIsNone(data["applied_on"])


if __name__ == "__main__":
    unittest.main()
