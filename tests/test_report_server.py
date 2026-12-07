"""Experiment reports and plans on the shared server: the signed-in author, reviews by a second person, read-only accounts."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import auth  # noqa: F401  (server module: this test is left out of editions without it)
import db
import demo
from test_server import ServerBase


class ReportsOnTheServer(ServerBase):
    def setUp(self):
        super().setUp()
        _, self.admin = self.make_admin()
        demo.load()
        self.pur = next(p for p in db.state_payload()["purifications"] if p["purification_id"] == "DEMO001-E002-PUR01")
        people = {}
        for name, scholar, user, role in (("Mia Member", "AbCdEfGhIjK1", "mia", "member"), ("Rui Reader", "AbCdEfGhIjK2", "rui", "readonly")):
            p = self.person(name, scholar)
            status, acc, _ = self.call("/api/accounts", "POST", {"person_id": p["id"], "username": user, "password": "temporary pass 1", "role": role}, cookie=self.admin)
            self.assertEqual(status, 201, acc)
            _, _, cookie = self.login(user, "temporary pass 1")
            self.call("/api/password", "POST", {"current": "temporary pass 1", "new": f"{user} long passphrase"}, cookie=cookie)
            people[user] = cookie
        self.mia, self.rui = people["mia"], people["rui"]

    def test_author_is_the_account_and_a_second_person_reviews(self):
        status, rep, _ = self.call("/api/reports", "POST", {"purification_id": self.pur["id"], "confirm": True}, cookie=self.mia,
                                   headers={"X-PurifyLog-User": "someone-else"})
        self.assertEqual(status, 201, rep)
        self.assertEqual((rep["author_name"], rep["authenticated"]), ("Mia Member", True))
        status, err, _ = self.call(f"/api/reports/{rep['id']}/review", "POST", {"confirm": True}, cookie=self.mia)
        self.assertEqual(status, 400)
        self.assertIn("cannot review their own", err["error"])
        self.assertEqual(self.call(f"/api/reports/{rep['id']}/review", "POST", {"confirm": True}, cookie=self.rui)[0], 403)   # read-only
        status, done, _ = self.call(f"/api/reports/{rep['id']}/review", "POST", {"confirm": True, "note": "Checked against the gel"}, cookie=self.admin)
        self.assertEqual(status, 201, done)
        self.assertEqual((done["reviewed_by_name"], done["review_note"]), ("Ana Admin", "Checked against the gel"))
        status, again, _ = self.call(f"/api/reports/{rep['id']}/review", "POST", {"confirm": True}, cookie=self.admin)
        self.assertEqual(status, 400)
        self.assertIn("Already reviewed", again["error"])
        status, listing, _ = self.call(f"/api/reports?purification_id={self.pur['id']}", cookie=self.rui)
        self.assertEqual(status, 200)
        self.assertTrue(listing["reports"][0]["integrity"]["intact"])
        status, page, _ = self.call(f"/api/reports/{rep['id']}/page", cookie=self.rui, raw=True)
        self.assertEqual(status, 200)
        self.assertIn(b"Reviewed by", page)
        self.assertIn(b"signed-in account", page)

    def test_read_only_accounts_can_preview_but_not_freeze(self):
        self.assertEqual(self.call("/api/reports/preview", "POST", {"purification_id": self.pur["id"]}, cookie=self.rui)[0], 200)
        self.assertEqual(self.call("/api/reports", "POST", {"purification_id": self.pur["id"], "confirm": True}, cookie=self.rui)[0], 403)
        self.assertEqual(self.call(f"/api/reports?purification_id={self.pur['id']}")[0], 401)                                  # not signed in

    def test_plans_name_the_account_and_read_only_accounts_only_look(self):
        status, listing, _ = self.call("/api/protocols", cookie=self.rui)
        self.assertEqual(status, 200)
        uid = listing["protocols"][0]["uid"]
        self.assertEqual(self.call("/api/plan/preview", "POST", {"protocol_uid": uid}, cookie=self.rui)[0], 200)
        self.assertEqual(self.call("/api/plan", "POST", {"protocol_uid": uid, "expression_batch_id": self.pur["expression_batch_id"]}, cookie=self.rui)[0], 403)
        self.assertEqual(self.call("/api/protocols", "POST", {"name": "Mine"}, cookie=self.rui)[0], 403)
        status, plan, _ = self.call("/api/plan", "POST", {"protocol_uid": uid, "expression_batch_id": self.pur["expression_batch_id"]}, cookie=self.mia,
                                    headers={"X-PurifyLog-User": "someone-else"})
        self.assertEqual(status, 201, plan)
        self.assertEqual(plan["plan"]["created_by_name"], "Mia Member")
        status, proto, _ = self.call("/api/protocols", "POST", {"name": "Mia's SEC"}, cookie=self.mia)
        self.assertEqual((status, proto["created_by_name"]), (201, "Mia Member"))
        self.assertEqual(self.call(f"/api/plan?purification_id={plan['purification_id']}")[0], 401)                          # not signed in


if __name__ == "__main__":
    unittest.main()
