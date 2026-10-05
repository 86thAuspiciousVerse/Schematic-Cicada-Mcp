# Field drawing axes correction

Root cause verified against KiCad commit 11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b, eeschema/sch_field.cpp: Serialize exports EDA_TEXT's GetTextAngle, whereas SCH_FIELD::GetDrawRotation toggles horizontal/vertical axes when parent transform.y1 != 0. IPC field angle is not the rendered drawing angle. This was our runtime conversion gap, not a library/component fault.

field_placements.rotation now means upright drawing text axes: 0/180 horizontal, 90/270 vertical. Runtime compensates the parent's quarter-turn orientation; x/y remain absolute drawing positions. Omitted rotation preserves the existing native angle. No library, body transform, pin coordinate or topology changes. Rotation writes use edit-fields-drawing-axes-v2 receipt fingerprint namespace; nonrotation writes keep v1, preventing silent reuse of old native-angle receipts for the changed contract.

Real STM32 fixture test: R3 Value rotation=0 only, operation 76277f6c-9e0d-8519-82de-d1748274dfb2, applied_verified. Native live plot confirms horizontal text. It still overlaps nearby reference/label; visual layout has NOT been fully accepted.

Final v19 binary: SHA256 93A25C7AF3144691465AD95458C427847A9672381056532100B42A30CB069043. Fresh-process R3 drawing-axis roundtrip 0->90->0, operations b5f57b5a-35a6-8d83-8029-0be78696cbf7 and 5325e624-3c16-848c-88ef-5102f1eb2b38, both applied_verified. Exact final native snapshot restored to 41b0eb75708ade9904e4383f5f574072c93e27d6a64ea836fe0b75fba9c4612c. Topology, metadata and saved file unchanged. Retained correction remains unsaved; no unsaved ERC claim.

Independent read-only review: no supported blocking finding. Tests cover 16 orientation/rotation combinations, omitted angle preservation, unknown orientation refusal, and mirror transform preservation. Project skill guidance updated generically and validated. Project-only config points to v19; host connection needs reconnect/restart.

Final sch_topology regression: 212 passed, 2 existing ignored. Full upstream suite not claimed green.

Power-symbol orientation/field editing remains the next implementation slice, not completed by this correction. Remaining PWR_FLAG/GND/connector and R3 text overlaps remain visible. No desktop capture, layout engine or automatic obstacle routing added.
