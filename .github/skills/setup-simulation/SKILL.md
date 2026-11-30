---
name: setup-simulation
description: 'Set up a Wavesim simulation on a built FreeCAD model: solver mode, materials and assignment of every solid, domain padding and PML/PEC boundaries, mesh and refinement, sources and waveforms, lumped/modal/SPICE ports, probes, snapshots, energy/voltage/current monitors, electrostatic potentials, magnetostatic currents, port matrix; then validate_setup, voxel and cross-section previews, cost estimate and the run approval gate. Use after the model is confirmed, or when materials, excitation, monitors, mesh or boundaries change.'
---

# Simulation setup

## When to use
After `spec-definition` ends with the user's approval of spec + model (Change
Log), or when setup items change. If the approval is missing, go back to
`spec-definition` — do not set up an unapproved model.

## Rules
- Values as `"=PARAM"` wherever the tool accepts an expression (lengths,
  frequencies, times, amplitudes, impedances, eps/mu/sigma, positions, padding,
  cell size, max time, potentials). Add missing parameters with `set_param`
  first.
- Some arguments take plain numbers only: `pml_cells`, `cells_per_wavelength`,
  `cells_per_feature`, `max_grading`, `curvature_refinement`,
  `refine_body(cells=...)`, `every_n_steps`, `set_potential(charge=...)`
  (PARAMS has no charge unit). For these: keep the value in PARAMS
  (`[-]` group `Simulation`), then try `bind_param(object, property, "=NAME")`
  on the property `get_object` shows (e.g. on the Domain object). If the
  binding is refused, report it with the *Missing tool* template and use the
  current PARAMS value only if the user accepts (record it in SPECS).
- Physics defaults are **Proposals** with a rationale from
  `wavesim-physics-guide`.
- `screenshot` after each significant step and show it.
- Inspect / fix with `list_setup`, `get_object`, `modify_object` (values may be
  `"=PARAM"`), `delete_setup_object`.

## Procedure

1. **Solver mode** — `list_setup` to see the current mode. If it differs from
   SPECS: `set_solver_mode(mode, ...)` (electrostatic: `extract_capacitance`,
   `unset_conductors`; magnetostatic: `extract_inductance`). There is no "new simulation" tool: `create_project`
   already created the Simulation container.
2. **Run settings** (FDTD) — `set_run_settings(max_frequency="=F_MAX",
   max_time="=T_MAX")` (bind max time rather than passing `duration` to
   `start_run`). Optional: `subpixel`, `conformal_pec`,
   `conformal_area_threshold` per SPECS `## Mesh & Accuracy`.
3. **Materials** — `list_materials` (Vacuum and PEC exist). For each dielectric/
   lossy material: `create_material(label, eps="=EPS_X", mu=..., sigma="=SIGMA_X")`.
   Then `assign_material(bodies=[...], material=...)` for **every** solid that
   should be simulated (conductors → `PEC` or a lossy metal). Check with
   `list_objects` that no visible final solid has `material: null`. Magnetostatic:
   set `carries_current` (`create_material` / `set_material`): `conductor` for a
   resistor (the default `auto` conducts only above 1000 S/m), `insulator` for a
   lossy body that must not conduct; model a metal at its real σ for the DC
   inductance and resistance, or as PEC for the high-frequency inductance. Remove a
   body that must not be simulated with `unassign_material`.
4. **Domain & boundaries** — `set_domain(spacing={...} or "=PAD",
   boundaries="PML" or {face: "PML"|"PEC"}, pml_cells=..., background=...)`;
   faces where geometry must run into the absorber or into a port get spacing 0.
   Electrostatic: `es_boundaries` (`ground` / `symmetry`). Magnetostatic:
   `ms_boundaries` (`flux wall` / `symmetry`) and a generous `spacing` — there is no
   open boundary, so plan one run with each wall type and compare.
5. **Mesh** — `set_mesh(cells_per_wavelength=...)` or explicit
   `cell_size="=DX"`; graded grid with `nonuniform=true`, `max_grading`,
   `min_cell_size`, `curvature_refinement`; `refine_body(body, cells=[nx,ny,nz])`
   for thin/critical bodies (needs the non-uniform grid). Static modes:
   `cells_per_feature`. Check `mesh_info` (cells, dt, steps; no dt or steps in a
   static mode). Magnetostatic: keep the graded grid — it snaps to a Current
   Port's gap faces, which a uniform grid can miss (the run then fails).
6. **Excitation** (FDTD) — per SPECS:
   - point source `add_source(component, position, excitation)`;
   - beam `add_gaussian_beam(face, angle, waist, directional, excitation)`;
   - lumped port `add_lumped_port(plus/minus terminals or points, resistance,
     inductance, capacitance, topology, drive, excitation)`;
   - modal TEM port, waveform drive: `add_modal_port(face, conductors,
     excitation, bounds)` — the face becomes the port itself (no PML, no PEC,
     no background gap there; set that face's spacing 0 and let the line end on
     it);
   - SPICE: `add_spice_line_port(curve|points, netlist, ...)` or
     `add_modal_port(drive_mode="spice", netlist=...)` — the SPICE modal drive
     is a launch on an interior plane and its face is **forced to PML** (the
     line must continue into the absorber). The netlist must be a file the user
     provides inside the project (the agent cannot write it).
   - Retune later with `set_excitation(object, excitation, index)`.
   **Excitation dict:** `{"type": "gaussian"|"gaussian_sine"|"sine"|"sinusoid"|"rect", ...}`
   with only the keys the type uses: `fmax` [Hz] (gaussian bandwidth,
   gaussian_sine envelope), `frequency` [Hz] (sine, sinusoid, gaussian_sine
   carrier), `amplitude` (all; modal port: forward-wave volts; lumped drive: V or
   A), `phase` [deg] (sine, sinusoid, gaussian_sine), `ramp_cycles` (sinusoid),
   `start_time`, `rise_time`, `flat_time`, `fall_time` [s] (rect). Values may be
   `"=PARAM"`.
7. **Electrostatic conductors** — `set_potential(body, mode="potential",
   volts="=V1")` or `set_potential(body, mode="floating", charge=...)` (charge is
   not bindable — see Rules); pass `unset_default="ground"|"float"` in a
   `set_potential` call for bodies nobody set. Check `conflicts` in the result.
   **Magnetostatic DC sources** —
   - self-inductance / resistance of a real circuit:
     `add_current_port(terminal_a, terminal_b, current= or voltage=)`, the two flat
     faces across a gap in the conductor, e.g. `{"object": "Ring", "face":
     {"normal": "+y", "at_y": 14.25}}` (selector values are numbers, not
     expressions); positive current leaves A across the gap;
   - the field of a known current, or mutual inductance:
     `add_current_loop(curve= | path= | circle=, current, reverse)`. A loop at 0 A
     is refused; the inductance matrix does not depend on the values set.
   - **Bind the value to PARAMS:** `current=`/`voltage=` take numbers or quantities
     only, and `bind_param` refuses them (the workbench declares these properties
     dimensionless). Create the source with the parameter's present value, then
     `modify_object(object, props={"Current": "=I_FEED"})` (or `{"Voltage": "=V_FEED"}`)
     and check it with `list_bindings`.
   - If a call reports "was created but cannot drive a run", the object exists:
     fix it with `modify_object`, or `delete_setup_object` and create it again
     (also delete the curve a failed `path=`/`circle=` call made, `delete_object`).
8. **Monitors** per SPECS `## Monitors & Probes`: `add_probe`, `add_snapshot`
   (`field`, `normal`, `offset`, `record_interval` or `every_n_steps`),
   `add_energy_monitor` (Proposal: always add one in FDTD — decay diagnostic),
   `add_dissipation_monitor` (lossy materials), `add_voltage_monitor(path)`,
   `add_current_monitor(path|circle)`, `add_field_line_monitor` (electrostatic);
   `set_monitor_path` to change a path. Magnetostatic: `add_snapshot(field="B"|"H"|
   "A"|"J")` and a current monitor around each conductor (Proposal: the Ampère
   check); energy, voltage and probe monitors record nothing.
9. **Port matrix** (if SPECS asks for Z/S of ≥ 2 ports) —
   `configure_port_matrix(ports)`: shows available ports, number of runs and
   notes. Nothing is stored; the matrix is run later with `run_port_matrix`.
10. `save_project`, `screenshot("iso")`.
11. **Validate** — `list_setup` then `validate_setup` (pass `throughput` if a
    previous run gives `cells × steps / wall_time_s`). Present:
    - **Errors** (run refused) — resolve each with the user (PARAMS/setup change).
    - **Warnings** — read them to the user (PML shell, overlaps, unassigned
      solids, objects in the PML, lossy time step…) and agree on each.
    - **Estimates** — cells vs `MAX_NUM_CELLS`, memory, dt, steps, runtime. In a
      static mode dt, steps and runtime are `null`: say that no runtime estimate
      exists and quote cells, memory and the number of solves (magnetostatic: one
      per source).
12. **Previews** — `voxel_preview(plane, offset, quantity)` through the
    important planes (thin features, gaps, port planes) — compare with the
    geometry; `cross_section(plane, offset, grid=true)` + `screenshot` to show
    the grid, then `cross_section(on=false)`. `capture_window(object)` shows a setup
    object's own panel (it closes any panel the user has open; pass no `options`).
13. **Gate** — summarize (materials, excitation, ports, monitors, domain, mesh,
    run length, cost) and ask for an explicit **"go"** to run. Record it in
    SPECS `## Change Log` (`- <date>: setup validated, run approved`).

## Exit condition
`validate_setup` has no errors, warnings discussed, previews shown, explicit "go".

## Next
`run-and-monitor` (or `parametric-sweep` if the user wants a sweep straight away).
