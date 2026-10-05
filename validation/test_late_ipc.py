import unittest
from late_ipc_mcp_smoke import envelope_pb2, forward_read_only


class RelaySafety(unittest.TestCase):
    def test_non_read_command_never_reaches_upstream_even_under_python_optimization(self):
        forwarded = []
        for name in ["kiapi.schematic.commands.PlaceSymbolFromLibrary", "kiapi.common.commands.CreateItems", ""]:
            request = envelope_pb2.ApiRequest()
            request.message.type_url = "type.googleapis.com/" + name
            with self.assertRaises(ValueError):
                forward_read_only(request.SerializeToString(), lambda packet: forwarded.append(packet))
        self.assertEqual(forwarded, [])

    def test_read_command_forwarded_once(self):
        request = envelope_pb2.ApiRequest()
        request.message.type_url = "type.googleapis.com/kiapi.common.commands.GetOpenDocuments"
        forwarded = []
        def peer(packet):
            forwarded.append(packet)
            return b"reply"
        command, reply = forward_read_only(request.SerializeToString(), peer)
        self.assertEqual(len(forwarded), 1)
        self.assertEqual(reply, b"reply")
        self.assertEqual(command, "kiapi.common.commands.GetOpenDocuments")


if __name__ == "__main__":
    unittest.main()
