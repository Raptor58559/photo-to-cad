# Assembly and headless print handoff

## CAD and FDM validation

Preserve named solids in mounted coordinates in the STEP assembly. Reimport the STEP and inspect names, number of solids, volume, units and seated interference. Use the assembly mechanism’s motion to check likely interference. For example, an intentional overlap on a snap-fit ramp is a design allowance for elastic deflection. Retention and removal force depend on material, wall direction and printer accuracy. Record the physical test separately.

Prepare individual watertight meshes in print orientation. Keep the desired dimensions at the functional datums. Inspect each narrow overhang or cavity for support access, removal and contact marks. Confirm that brim placement or elephant-foot compensation preserves the fit. When offering a geometry change, specify its location, what it changes on the finished part and the benefit in the selected orientation. For example, the Play-Doh FDM variant uses permanent ribs across the bottom recess to shorten bridges and an inset foot to put the lid ring and center on the same build plane. The faithful alternative preserves the recess and uses slicer supports as needed. Keep the selected geometry and any optimized revision separately identifiable. [Prusa FDM design guidance](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135)

## Removable support fins

After the user chooses Support Fins, use its separate skill if available, or the upstream MCP `fins_only` tool or CLI `--fins-only` mode. These produce a fin-only STL in the model's coordinate system. Use a print-oriented copy if the part needs a different build pose. Preserve the original STL and check its hash when validating the handoff. The external tool is optional. [Support Fins MCP](https://github.com/gittrahan/support-fins/blob/main/plugins/mcp/README.md) · [Support Fins CLI](https://github.com/gittrahan/support-fins/blob/v1.0.11/plugins/cli/README.md)

For a dimension-sensitive surface, prefer clearance and fins without gripping tines. Attached tines can leave removal marks. Load the model and fins with their shared origin and move them together. The standard 3MF packaging helper arranges independent meshes side by side. Use a slicer import or project path that preserves the model–fin placement. Check the tool's coverage report and the sliced paths for uncovered overhangs, interface gaps and removal access. Keep slicer supports as an option for uncovered regions.

## Pick the appropriate 3MF

Confirm the printer and slicer before choosing vendor-specific metadata or a preset. Use the actual printer's nozzle, build area, material and process settings when they affect the output.

- **Geometry 3MF** contains names, mm geometry and positions. Use it for opening both parts together when the user will use a current printer and filament preset.
- **Slicer project 3MF** additionally carries printer, material and process settings in the target application's format. For a requested Creality Print project, the helper can use a known-good local Creality Print template with a relevant printer, plate, filament and process. It supports a single material and a rectangular bed with lower-left origin. It writes a fresh layout and carries over compatible settings. For other slicers, use their native project path as available. The Creality helper excludes the template geometry, preview, custom layer G-code and sliced instructions.
- **Sliced output** should come from a real slicer using selected presets and reproducible input. Retain G-code only if asked, and run a slice for verification when practical. Saving a project and validating the archive are distinct from slicing and printing.

The standard-library packaging helper places binary STL meshes without reorienting them. Verify their Z orientation in CAD first. Set the real bed rectangle and confirm any keep-out zones separately when the printer profile defines them.

```sh
python scripts/pack_print_3mf.py cup.stl lid.stl --bed 300 300 --out model.3mf
python scripts/pack_print_3mf.py cup.stl lid.stl --bed 300 300 \
  --creality-template local-k2-pro-project.3mf --out k2-pro.3mf
```

Verify that the inherited support setting matches the selected print plan. Use `--disable-support` only if the plan calls for support-free printing. Check the resulting profile, object configuration, plate arrangement, paths and mm dimensions. Use lib3mf or another independent library for a geometry round-trip as appropriate. A local application-specific reader is stronger evidence for preservation of vendor settings. [3MF core specification](https://github.com/3MFConsortium/spec_core) · [Creality Print 3MF implementation](https://github.com/CrealityOfficial/CrealityPrint/blob/master/src/libslic3r/Format/bbs_3mf.cpp)

## CLI slicing

Check the installed build for actual CLI support. The upstream example uses `--slice 0 --outputdir <directory> project.3mf`, with explicit printer, process and filament presets for bare geometry where needed. Run in a temporary directory and confirm that sliced output really appeared. Inspect warnings and supports in the output rather than inferring a successful slice from launching the executable. On the tested macOS build the slice invocation opened the GUI and produced no toolpaths. Use a working local slicer CLI, a tested remote build only when authorized, or deliver the verified unsliced project with that limitation. The code-first 3MF path avoids using UI actions to assemble the plate. [Creality Print CLI documentation](https://github.com/CrealityOfficial/CrealityPrint#command-line-slicing)
