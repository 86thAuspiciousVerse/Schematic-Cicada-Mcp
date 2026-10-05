"""Read-only MCP search regression; disposable config fixtures, no editor writes."""
import argparse
import json
import os
import tempfile
from pathlib import Path
from topology_mcp_smoke import Client


def search(root, binary, env, query):
    client = Client(root, binary=binary, env=env)
    try:
        client.call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                    "clientInfo": {"name": "library-search-regression", "version": "1"}})
        return client.tool("search_symbols", {"query": query, "limit": 20})
    finally:
        client.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--installed", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    with tempfile.TemporaryDirectory(prefix="cicada-library-search-") as tmp:
        directory = Path(tmp)
        config = directory / "explicit-config"
        config.mkdir()
        symbol = directory / "parts.kicad_sym"
        symbol.write_text('(kicad_symbol_lib (version 20251024) (generator "test") '
                          '(symbol "Probe_Part" (symbol "Probe_Part_0_1")))', encoding="utf-8")
        (config / "sym-lib-table").write_text(
            '(sym_lib_table (version 7) (lib (name "Fixture") (type "KiCad") '
            f'(uri {json.dumps(symbol.as_posix())}) (options "") (descr "")))', encoding="utf-8")
        env = dict(os.environ, KONNECT_KICAD_CONFIG_DIR=str(config))
        fixture = search(root, args.binary, env, "Probe_Part")
        assert [r["id"] for r in fixture["results"]] == ["Fixture:Probe_Part"], fixture
        # The explicit directory must be honored even if missing: no silent
        # fallback into the user's unrelated library configuration.
        env["KONNECT_KICAD_CONFIG_DIR"] = str(directory / "missing-config")
        missing = search(root, args.binary, env, "Probe_Part")
        assert missing["count"] == 0, missing
        report = {"explicit_config_search": fixture, "missing_override_fixture_absent": missing}
    if args.installed:
        env = dict(os.environ)
        env.pop("KONNECT_KICAD_CONFIG_DIR", None)
        env["KICAD10_SYMBOL_DIR"] = "C:/Program Files/KiCad/10.99/share/kicad/symbols"
        installed = search(root, args.binary, env, "AMS1117")
        assert "Regulator_Linear:AMS1117-3.3" in {r["id"] for r in installed["results"]}, installed
        report["installed_nightly_auto_discovery"] = installed
        env["KONNECT_KICAD_CONFIG_DIR"] = ""
        empty_override = search(root, args.binary, env, "AMS1117")
        assert empty_override == installed, empty_override
        report["empty_override_uses_discovery"] = True
        # AMS1117 is known to exist in auto-discovery above. This contrast
        # distinguishes honoring a missing override from silently falling back.
        env["KONNECT_KICAD_CONFIG_DIR"] = str(directory / "missing-config")
        no_fallback = search(root, args.binary, env, "AMS1117")
        assert no_fallback["count"] == 0, no_fallback
        report["missing_override_hides_known_installed_symbol"] = no_fallback
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
