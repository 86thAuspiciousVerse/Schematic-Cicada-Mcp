# STM32 realtime drawing stress test

## Result

The STM32F103C8T6 minimum-system test schematic was drawn through the installed v15 live MCP, then saved by the user. This is a successful protected-writing and topology test, not a production-ready hardware or visual-layout acceptance.

- 21 ordinary components, 26 power objects, 92 ordinary pins, 43 electrical nets and 23 native wire segments.
- 140 canvas tool calls: 138 `applied_verified`, two pre-write refusals. Six separate design annotations were written and all six match the final view.
- 13 live topology assertions passed, including exact functional net membership and 32 intentional MCU no-connect pins.
- Saved native KiCad XML netlist and live derived view have identical reference/pin partitions for all 43 nets and 92 pins. Generated unnamed-net display names are not used as identity.
- MCP ERC and an independent native `sch erc --severity-all --exit-code-violations` invocation both returned zero violations. Native CLI exit code was zero. This uses the project's current ERC settings; the JSON lists four ignored checks, so this does not claim every possible check was enabled.
- Same-symbol native stacked VSS pins 23/35/47 were successfully grounded together through protected live writing. No model/pin-number special-case bypass was used.

Final live snapshot: `6672eab98352af795a755c97c25b693be8191207829c06437d7d5984fdf99d0b`.
Saved schematic SHA256: `96F495BC6704D6D7926F945DF38ECFF878852727778DCF7ED821212C172D817E`.

## Test scope

Circuit includes 5V input, AMS1117-3.3 regulation, MCU supply bypassing, reset, BOOT0/BOOT1, a custom five-pin SWD connection and external HSE crystal network. Function blocks use local wiring and named nets for cross-block connections.

Existing local STM32 partial research and AMS1117 candidate knowledge were reused. No new research agent or shared-library entry was created. This does not validate the whole-document datasheet extraction pipeline. The originally suggested LDL1117 symbol was absent from the installed library, so the available AMS1117 and its existing test knowledge were used instead.

The crystal part, load capacitors and series resistor remain provisional/TBD; input capacitance and several footprints also require final component selection. The drawing is not qualified for manufacture. Annotation matching means watched graph facts match, not that electrical reasoning is guaranteed correct.

## Refusals and outstanding gaps

1. A requested crystal-to-resistor route crossed the resistor's intermediate pin because main initially selected the wrong end of the rotated resistor. Runtime refused before writing. Re-observation and corrected pin selection succeeded. This is evidence of protection working, not a runtime defect.
2. An unrelated title-text insertion was refused after collinear touching/overlapping wire segments existed elsewhere in the drawing. The returned cleanup-scope guard prevented writing; no title was added and no bypass was attempted. Field writes still succeeded afterward. This is a real usability gap to investigate at the guard boundary; the precise source-level cause has not yet been established.
3. Native schematic preview exposed label/value/power-symbol overlaps around MCU debug pins, ground pins, connectors, PWR_FLAG and the crystal series resistor. Current live facade lacks sufficient label orientation/offset and field-layout control for polishing these cases. Visual acceptance remains pending even though nets and ERC pass.

The editor remained open after the user's save. File-mode context was deliberately refused while the editor lock existed; native saved-file export was used explicitly as saved-file verification, not misrepresented as live state. The upstream summary's unnamed-net limitation was not used as topology proof.

## Evidence

- `live-stress-write-log.json`: all canvas call results.
- `live-stress-topology-check.json`: live assertions and write counts.
- `live-stress-saved-topology-check.json`, `live-stress-saved.net.xml`: exact saved/live connectivity comparison.
- `live-stress-annotations.json`: annotation writes and HSE detail readback.
- `live-stress-native-erc.json`, `live-stress-erc.json`: independent native and MCP ERC results.
- `live-stress-context.json`, `live-stress-drawing-items.json`: final live graph and wires.

Recommended next work: investigate the overbroad cleanup/text refusal, then discuss and add narrowly scoped label/power/field presentation controls. No source fixes for these findings were implemented during this drawing-only test.

## Subsequent correction

The text-only cleanup scope refusal was subsequently fixed and tested separately. See [TEXT-CLEANUP-SCOPE-RESULT.md](TEXT-CLEANUP-SCOPE-RESULT.md). The original stress-test counts and refusal evidence above remain historical evidence, not a claim that the issue is still unresolved. Visual layout and provisional component selection remain pending.
