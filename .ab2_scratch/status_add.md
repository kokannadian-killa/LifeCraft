
## v12 — 2026-10-19 (paint-over rolled out: 7 more building types x _n/_m/_w = 21)
- cottage_burned_out, cottage_thatch_sunken, cottage_stone_gutted, croft_collapsed, longhouse_ruined, farmhouse_stone_ruined, farmhouse_sagging (+ v11 farmhouse_burned = all 8).
- Free GenerateImage only (63 sheets, 0 Pollen). Cell 384, albedo webp q80, phone 50%. Every building is 43-94 KB full / 17-36 KB phone (all 4 views), well under 1 MB.
- Variants now differ beyond width: _n mirrored, _w type-specific lean-to/chimney/breach/rubble/prop beam (props_v10.py v12 block).
- Off-model views rerolled; minor shipped deviations listed in art-drop/_artbot2/v12/README.md.
- Validator 0/0; scene check (scene_v12_*) hi+phone 0 errors. Contact sheet: _contact/buildings_v12_all8.png.
- Tool changes: build25d_props.py tmp dir honours AB2_TMP (scratch out of shared /tmp); pack_ab2.py albedo quality via AB2_QA; paintover_v11.py no longer adds /tmp to sys.path.
