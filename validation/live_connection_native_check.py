"""Read-only exact geometry assertion for the dedicated four-resistor smoke."""
from pathlib import Path

from live_wiring_smoke import pynng, envelope, editor, types, require
from schematic import schematic_types_pb2 as sch


def require_lower_coalescing(schematic, document_uuid, address):
    with pynng.Req0(dial=address, send_timeout=3000, recv_timeout=3000) as socket:
        token = ""
        def read(request, response_type):
            nonlocal token
            require(request.DESCRIPTOR.full_name in {
                "kiapi.common.commands.GetOpenDocuments", "kiapi.common.commands.GetItems"}, "read only")
            packet = envelope.ApiRequest()
            packet.header.client_name = "cicada-connection-geometry-check"
            packet.header.kicad_token = token
            packet.message.Pack(request)
            socket.send(packet.SerializeToString())
            reply = envelope.ApiResponse.FromString(socket.recv())
            require(reply.status.status == envelope.AS_OK, "native read failed")
            token = reply.header.kicad_token
            response = response_type()
            require(reply.message.Unpack(response), "wrong reply type")
            return response
        request = editor.GetOpenDocuments(type=types.DOCTYPE_SCHEMATIC)
        docs = read(request, editor.GetOpenDocumentsResponse)
        require(len(docs.documents) == 1, "single explicitly targeted editor required")
        doc = docs.documents[0]
        require(doc.project.name == schematic.stem
                and Path(doc.project.path).resolve() == schematic.parent.resolve()
                and [u.value for u in doc.sheet_path.path] == [document_uuid], "wrong native target")
        query = editor.GetItems(header=types.ItemHeader(document=doc))
        samples = [read(query, editor.GetItemsResponse) for _ in range(2)]
        for sample in samples:
            require(sample.status == types.IRS_OK, "native items refused")
            if sample.HasField("header") and sample.header.HasField("document"):
                require(sample.header.document == doc, "native response target mismatch")
        require(sorted(i.SerializeToString() for i in samples[0].items)
                == sorted(i.SerializeToString() for i in samples[1].items), "native state changed")
        require(read(request, editor.GetOpenDocumentsResponse) == docs, "native document changed")
        wires = []
        for item in samples[0].items:
            line = sch.SchematicLine()
            if item.Unpack(line):
                require(line.type == sch.SLT_WIRE, "unexpected graphical line")
                wires.append((line.id.value, tuple(sorted(((line.start.x_nm, line.start.y_nm),
                                                          (line.end.x_nm, line.end.y_nm))))))
        expected = [((76200000, 72390000), (127000000, 72390000)),
                    ((127000000, 72390000), (127000000, 97790000)),
                    ((127000000, 97790000), (152400000, 97790000)),
                    ((76200000, 80010000), (101600000, 80010000)),
                    ((101600000, 80010000), (101600000, 105410000)),
                    ((101600000, 105410000), (152400000, 105410000))]
        require(len(samples[0].items) == 10 and sorted(g for _, g in wires) == sorted(expected),
                "exact six-wire geometry, including full lower coalesced span, required")
        return sorted(wires)
