import json,unittest
from pathlib import Path
from ledger import reconcile,parse

BASE=Path(__file__).resolve().parents[1]
def event(id,seq,state,entity="parcel"):
    return {"event_id":id,"entity_id":entity,"sequence":seq,"state":state}
def run(*events):return reconcile("\n".join(json.dumps(e) for e in events))

class TestLedger(unittest.TestCase):
    def test_fixture(self):
        r=reconcile((BASE/"fixtures/parcel.jsonl").read_text())
        self.assertEqual(r["projection"],{"parcel-a":{"sequence":4,"state":"delivered"}})
        self.assertEqual(r["pending_rows"],[10])
        self.assertEqual([x["decision"] for x in r["findings"]],["ACCEPTED","DUPLICATE","GAP","ACCEPTED","RELEASED","STALE","ID_CONFLICT","VERSION_COLLISION","INVALID_TRANSITION","ACCEPTED","GAP"])
    def test_retry_digest_independent_order(self):
        e=event("a",1,"created");other=dict(reversed(list(e.items())))
        self.assertEqual(run(e,other)["findings"][-1]["decision"],"DUPLICATE")
    def test_pending_retry_does_not_duplicate(self):
        e=event("b",2,"packed")
        self.assertEqual([x["decision"] for x in run(e,e,event("a",1,"created"))["findings"]],["GAP","DUPLICATE","ACCEPTED","RELEASED"])
    def test_collision_pending_never_guesses(self):
        r=run(event("b",2,"packed"),event("c",2,"packed"),event("a",1,"created"))
        self.assertEqual(r["projection"]["parcel"]["sequence"],1)
        self.assertEqual([x["decision"] for x in r["findings"]][-2:],["VERSION_COLLISION","VERSION_COLLISION"])
        r=run(event("b",2,"packed"),event("c",2,"packed"),event("a",1,"created"),event("d",2,"packed"))
        self.assertEqual(r["projection"]["parcel"]["sequence"],1)
        self.assertEqual(r["findings"][-1]["decision"],"VERSION_COLLISION")
    def test_invalid_then_correct(self):
        r=run(event("a",1,"packed"),event("b",1,"created"))
        self.assertEqual(r["projection"]["parcel"]["sequence"],1)
        self.assertEqual(r["findings"][0]["decision"],"INVALID_TRANSITION")
    def test_entities_isolated(self):
        r=run(event("a",1,"created","p-one"),event("b",2,"packed","p-two"))
        self.assertEqual(set(r["projection"]),{"p-one"})
        self.assertEqual(r["pending_rows"],[2])
    def test_invalid_seq(self):
        with self.assertRaises(ValueError):run(event("a",True,"created"))
    def test_invalid_schema(self):
        with self.assertRaises(ValueError):parse('{"seq":1}')
    def test_input_bound(self):
        with self.assertRaises(ValueError):parse("\n".join(json.dumps(event("a",1,"created")) for _ in range(101)))
if __name__=="__main__":unittest.main()
