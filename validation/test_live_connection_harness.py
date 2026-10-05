"""Pure endpoint pinning checks; no MCP/editor access."""
import unittest
from live_connection_smoke import pinned_environment


class PinningTests(unittest.TestCase):
    def test_blank_or_matching_config_uses_exact_requested_endpoint(self):
        for configured in ("", "ipc://test.sock"):
            self.assertEqual(pinned_environment(configured,"ipc://test.sock")["KICAD_API_SOCKET"], "ipc://test.sock")

    def test_conflicting_config_and_missing_or_nonlocal_address_refuse(self):
        for configured, requested in [("ipc://other.sock", "ipc://test.sock"), ("", ""), ("", None), ("", "tcp://host:1234"), ("", "ipc://")]:
            with self.subTest(configured=configured,requested=requested), self.assertRaises(RuntimeError):
                pinned_environment(configured,requested)


if __name__ == "__main__":
    unittest.main()
