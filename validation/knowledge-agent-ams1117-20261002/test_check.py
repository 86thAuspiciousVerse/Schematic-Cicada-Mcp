"""Invalid-input reporting regressions; never writes the original artifact."""

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch


class ReportingTests(unittest.TestCase):
    def test_schema_failure_still_returns_diagnostics(self):
        original_read = Path.read_text
        for invalid in ({}, {"requirements": None}, None, []):
            with self.subTest(invalid=invalid):
                def read_fixture(path, *args, **kwargs):
                    if path.name == "knowledge_map.json":
                        return json.dumps(invalid)
                    return original_read(path, *args, **kwargs)

                output = io.StringIO()
                with patch.object(Path, "read_text", read_fixture), redirect_stdout(output):
                    with self.assertRaises(SystemExit) as result:
                        runpy.run_path(str(Path(__file__).with_name("check.py")), run_name="__main__")
                self.assertEqual(result.exception.code, 1)
                report = json.loads(output.getvalue())
                self.assertFalse(report["passed"])
                self.assertTrue(report["errors"])


if __name__ == "__main__":
    unittest.main()
