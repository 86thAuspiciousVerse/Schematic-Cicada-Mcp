# STM32 minimum-system workflow test — 2026-10-04

User confirmed STM32F103C8T6 LQFP48, 5V input converted onboard to 3.3V, decoupling, reset button, boot configuration, SWD and external HSE crystal. USB, LSE, LEDs and general GPIO headers are excluded. No specific regulator/crystal/capacitor parts were imposed by the user.

Target: `stm32-minimum.kicad_sch`; design_id `d6ece6d0-e101-429b-94ca-4bb4c8c7f232`. Independent diagram opened through native eeschema; previous AMS1117 diagrams untouched. Initial saved file is blank; live graph currently contains only U1 and is not saved by main.

Formal knowledge searches for STM32F103 and AMS1117 found no entries. Registered STM32 and AMS1117 source documents are available. Earlier isolated AMS1117 test knowledge is local test reuse only, not a formal/shared-library hit.

Knowledge and datasheet read-only research roles returned partial candidates and were closed. Their outputs are research, not evidence that the diagram is finished; candidate knowledge has not been added to the shared library. Main owns all writes.

## Runtime findings

1. Official `MCU_ST_STM32F1:STM32F103C8Tx` was physically placed. Native netlist joins its coincident VSS pins 23/35/47. Placement verification incorrectly assumes every new pin must be in a singleton unconnected net, returning needs_reconciliation. User explicitly reviewed the one-symbol graph and accepted retaining it; main reconciled only that terminal completed receipt and read back an unblocked gate. This acceptance is not proof the original operation passed verification.
2. Setting U1 Value to STM32F103C8T6 passed verification. The library footprint is LQFP-48_7x7mm_P0.5mm.
3. GND placement at U1:23 was refused before writing: power/label anchor requires exactly one component pin, incompatible with the native stacked VSS anchor. No GND, wire, label or other graph objects were added. No operation retry or file-write fallback occurred.

Evidence: initial-placement-check.json and stacked-vss-power-refusal.json. Full drawing, saved-file ERC and end-to-end acceptance remain pending. Need general same-symbol stacked-pin support, not a model/pin-number whitelist.

## Generic anchor implementation update

The installed official parent `STM32F103C_8-B_Tx` defines VSS 23, 35 and 47 at `(0, -40.64)`; 35/47 have `(hide yes)`. This is native library stacking, not a fabricated IR merge.

Runtime now validates same-instance/unit, same-coordinate, already-observed single-net groups for component placement verification, pin connections, local/global labels and power symbols. Every physical pin identity is retained. Cross-instance/unit/net, NC/unknown and missing membership remain refusals. Placement geometry proof is scoped to the new instance; unrelated mirrored/multi-unit symbols no longer invalidate this proof. PWR_FLAG verifies every member's unique native membership, not only a representative.

Independent review found and prompted the placement scope correction and deterministic fixture identity correction. Non-blocking coverage suggestions remain: generating the full synthetic placement fixture through live::project and end-to-end synthetic power verification. Final targeted regression: 201 tests, 199 passed, 0 failed, 2 previously ignored. A read-only fresh-process live probe confirmed the exact one-U1 drawing and unblocked gate, not a successful new power write.

Full konnect-core regression additionally reported seven failures in catalogue metadata/count/size assertions and the existing cicada_find_receipt extensible arguments policy test (1678 passed, 7 failed, 20 ignored). These are recorded separately; this task did not add tools, alter catalogue metadata, or waive those checks. Do not describe the entire crate as green.

The host MCP is still v14 until Codex reconnects. Real stacked-pin power placement, continued STM32 drawing, native preview and saved-file ERC remain pending. Do not resend the old refused power intent through the old host merely to test the patch. No graph writes, automatic saves or undo were performed during this source-fix stage.

## Subsequent v15 live stress test

The statements above describe earlier stages, not the current saved drawing. After reconnecting to v15, the full test circuit was drawn and saved by the user. Native stacked-pin grounding passed live verification. There were 138 verified canvas writes and two safe pre-write refusals; six design annotations match. Saved native netlist and live view agree on all 43 electrical nets and 92 ordinary pins. MCP and independent native ERC both report zero violations under current project settings.

Visual overlaps, provisional crystal values and an unrelated text insertion refused by the collinear-wire cleanup guard remain outstanding. See [LIVE-STRESS-RESULT.md](LIVE-STRESS-RESULT.md) for scope, limits and evidence. No shared knowledge-library publication or new research agent was used in this stage.
