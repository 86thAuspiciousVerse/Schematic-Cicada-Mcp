"""Explicit isolated fixture test; no save, ACK, retry or source fallback.

Moves/rotates an isolated resistor, connects its rotated pin, then verifies
connected-symbol movement is refused. No serialization or image preview. Never
rerun --execute on the resulting connected drawing; inspect receipts instead.
"""
import argparse
import json
import os
from pathlib import Path
from context_mcp_smoke import start
from topology_mcp_smoke import digest

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--execute",action="store_true")
    args=parser.parse_args()
    root=Path(__file__).resolve().parent.parent
    schematic=root/"validation/live-geometry-smoke/live-geometry-smoke.kicad_sch"
    disk_before=digest(schematic)
    client=start(root,env=dict(os.environ,KICAD_API_SOCKET="ipc://C:/Tmp/kicad/api.sock"))
    try:
        observed=client.tool("cicada_observe_live",{})
        view=observed["view"]
        check(Path(view["path"]).samefile(schematic),"wrong open drawing")
        check(view["complete"] and not view["limitations"] and observed["write_gate"]["state"]=="no_known_blocker","unreadable/blocked")
        check({c["reference"] for c in view["components"]}=={"R1","R2"},"unexpected component set")
        if not args.execute:
            print(json.dumps({"mode":"read-only","snapshot":view["snapshot_id"],"nets":sorted(len(n["pins"]) for n in view["nets"]),"saved_file_unchanged":digest(schematic)==disk_before}))
            return
        check(all(p["state"]=="unconnected" for p in view["pins"]) and all(n["signal_name"] is None and len(n["pins"])==1 for n in view["nets"]),"must be unused isolated fixture")
        token=observed["context_token"]
        operations=[]
        def write(name,arguments):
            nonlocal token
            result=client.tool(name,dict(arguments,context_token=token))
            check(result["status"]=="applied_verified" and not result["requires_reconciliation"],"write uncertain; inspect receipt, do not retry")
            token=result["next_context_token"]
            operations.append(result["operation_id"])
            return result
        moved=write("cicada_move_component",{"reference":"R1","x":111.76,"y":76.2})
        check(not moved["change"]["topology_changed"] and not moved["change"]["metadata_changed"],"move changed electrical semantics")
        for degrees in (90,180,270,0,90):
            rotated=write("cicada_rotate_component",{"reference":"R1","rotation_degrees":degrees})
            check(not rotated["change"]["topology_changed"] and not rotated["change"]["metadata_changed"],"rotation changed electrical semantics")
        write("cicada_connect_pins",{"from":{"reference":"R1","pin":"1"},"to":{"reference":"R2","pin":"1"},"route_order":"vertical_first"})
        refused=client.tool("cicada_move_component",{"context_token":token,"reference":"R1","x":116.84,"y":76.2},expect_error=True)
        check("isolated unnamed unconnected pins" in json.dumps(refused),"connected movement not refused")
        final=client.tool("cicada_observe_live",{})
        check(final["write_gate"]["state"]=="no_known_blocker","clean preflight refusal blocked subsequent reads/writes")
        check(sorted(len(n["pins"]) for n in final["view"]["nets"])==[1,1,2],"rotated pin connection wrong")
        refs={c["reference"]:c["uuid"] for c in final["view"]["components"]}
        joined=next(n for n in final["view"]["nets"] if len(n["pins"])==2)
        check({(p["symbol_uuid"],p["number"]) for p in joined["pins"]}=={(refs["R1"],"1"),(refs["R2"],"1")},"wrong specific pins connected")
        print(json.dumps({"result":"passed","operations":operations,"quarter_turns":[90,180,270,0,90],"rotated_pin_connection":True,
            "connected_move_refused":True,"disk_unchanged":digest(schematic)==disk_before}))
    finally:
        client.close()
        check(digest(schematic)==disk_before,"saved schematic changed")

if __name__=="__main__":
    main()
