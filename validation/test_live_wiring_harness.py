"""Pure refusal-parser tests: no MCP launch, IPC or schematic writes."""
import json
import sqlite3
import unittest
from pathlib import Path
from live_wiring_smoke import require_editor_lock_refusal, require_unused_receipts


class RefusalTests(unittest.TestCase):
    def response(self, kind="conflict", path=None, message="has a KiCad editor lock"):
        return {"isError":True,"content":[{"text":json.dumps({"error":{"kind":kind,
            "paths":[str(path or self.path)]},"message":message})}]}

    def setUp(self):
        self.path=Path(__file__).resolve().parent/"example.kicad_sch"

    def test_exact_lock_refusal(self):
        require_editor_lock_refusal(self.response(),self.path)

    def test_generic_uncertain_and_unrelated_errors_stop(self):
        for response in [self.response(kind="mutation_outcome_uncertain"),
                         self.response(kind="invalid_argument"),
                         self.response(message="another conflict"),
                         self.response(path=self.path.with_name("other.kicad_sch")),
                         {"isError":False,"content":[]}]:
            with self.subTest(response=response), self.assertRaises(RuntimeError):
                require_editor_lock_refusal(response,self.path)

    def test_lazy_receipt_table_and_used_store(self):
        with sqlite3.connect(":memory:") as db:
            require_unused_receipts(db)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0],0)
            db.execute("CREATE TABLE live_write_receipts (operation_id TEXT)")
            require_unused_receipts(db)
            db.execute("INSERT INTO live_write_receipts VALUES ('previous-attempt')")
            with self.assertRaises(RuntimeError):
                require_unused_receipts(db)


if __name__=="__main__":
    unittest.main()
