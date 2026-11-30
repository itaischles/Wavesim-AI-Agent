# Failure modes and fixes

Citations as in [SKILL.md](../SKILL.md). Many of these give a *plausible wrong
answer without an error* (the manual's red boxes, Manual §1.1, p. 1). Propose
fixes to the user; do not apply silently.

| # | Symptom | Likely cause | Fix (proposal) | Tool | Citation |
|---|---|---|---|---|---|
| 1 | Line Z₀ several % off, no warning | Wavelength-based mesh leaves too few cells across the line cross-section | Refine the conductors; check convergence | `refine_body(body=, cells=)`, `set_mesh(cells_per_wavelength=)` | Manual §1.4, p. 2; §4.1.3, p. 9–11 |
| 2 | Response above some frequency looks wrong; nothing reported | Waveform f_max higher than the meshed Simulation f_max (tool default 30 GHz vs Simulation 1 GHz) | Set both to the same value | `set_excitation(excitation={"fmax":..})`, `set_run_settings(max_frequency=)` | Manual §8.2, p. 30; TOOLS add_source |
| 3 | "Poor absorber" reflections | Body ends, bends or changes section inside the PML | Carry it straight out through the face, or raise that face's spacing past the PML depth | `set_domain(spacing=)` | Manual §6.3, p. 23 |
| 4 | Radiating structure reflects / near field clipped | Spacing 0 (default) on a PML face; geometry inside the absorber | Spacing > PML depth + near-field margin (margin size: proposal) | `set_domain(spacing=, pml_cells=)` | Manual §6.3, p. 23 |
| 5 | Modal port reports mode of empty space | Line stops short of the port face | Geometry must reach the face; spacing 0 there | geometry tools, `set_domain(spacing=)` | Manual §8.3, p. 31 |
| 6 | Run rings for many round trips | Conductor passes through its modal port | End the conductor at the port plane | geometry tools | Manual §8.3, p. 31 |
| 7 | Mode reflects at a passive port | Conductor row deleted instead of left undriven | Keep the row with drive off | `add_modal_port(conductors=[{"body":..,"drive":false}])` | Manual §8.3.2, p. 32 |
| 8 | Lumped port shows large spurious series C | Port line inside a conductor | Use the faces bounding the gap | `add_lumped_port(plus=, minus=)` with `{"normal":..}` selectors | Manual §8.4, p. 33 |
| 9 | Lumped port reads kΩ at high f | Line stops short of a conductor (sliver gap in series) | Make the line reach both conductors | `add_lumped_port` | Manual §8.4, p. 33 |
| 10 | R–C port behaves as pure C / short | Unticked branch is absent, not zero | Set every intended branch explicitly | `add_lumped_port(resistance=, capacitance=, topology=)` | Manual §8.4, p. 33 |
| 11 | Large gap-capacitance fraction warning | Component footprint smaller than one cell | Refine across the line; never change the value | `refine_body`, `set_mesh` | Manual §8.4, p. 33 |
| 12 | Lossy run "looks normal" but is wrong | k = σΔt/(2ε₀ε_r) > 1 (e.g. metal as σ) | Model metals as PEC; finer grid lowers k | `set_material(pec=true)` or `set_material(sigma=)` | Manual §7.3, p. 28 |
| 13 | Z(f) unreliable at low end | Energy levels off: field trapped, run truncated | Longer max time; check terminations | `set_run_settings(max_time=)`, `add_energy_monitor` | Manual §4.1.4, p. 12 |
| 14 | Run far slower than expected | One tiny cell sets Δt everywhere | Set a min cell size; avoid needless curvature refinement | `set_mesh(min_cell_size=, curvature_refinement=)`, `mesh_info` | Manual §6.8, p. 26 |
| 15 | Results coarser than set | Graded mesh over 10 M cells coarsened silently (uniform grid: run stops) | Check cell count; reduce domain/resolution | `mesh_info`, `validate_setup` | Manual §6.8, p. 26 |
| 16 | Body missing from run | Not assigned to a material | Assign it | `assign_material` | Manual §3.3, p. 7; TOOLS validate_setup |
| 17 | Wrong material in overlap | Overlapping bodies of different materials | Boolean-cut one from the other | `boolean` | Manual §7.1, p. 27 |
| 18 | Expression gives absurd frequency | Expression evaluated in SI (8 = 8 Hz); unit case (`mHz` ≠ `MHz`) | Write SI / explicit units | `"8 GHz"`, `"=PARAM"` | Manual §3.2, p. 7; TOOLS §Conventions |
| 19 | ES extraction fails / floating refused | Conductor touches a Ground face (shorted to box) | Symmetry faces, more spacing, or no extraction | `set_domain(es_boundaries=, spacing=)`, `set_solver_mode(extract_capacitance=false)` | Manual §9.4, p. 39 |
| 20 | ES conflict, run refused | Touching bodies with different potentials/charges, or a lump both driven and floating | One condition per touching lump | `set_potential` | Manual §9.3, p. 39 |
| 21 | ES capacitance "too large" | Maxwell diagonal quoted instead of mutual | Report the mutual matrix | `export_results` | Manual §4.2.3, p. 13; §9.1, p. 37 |
| 22 | No capacitance matrix | Only one conductor | Need ≥ 2; single conductor C = charge at 1 V | `set_solver_mode(extract_capacitance=)` | Manual §9.2, p. 38 |
| 23 | Monitors empty in ES run | Probes/energy/voltage/current have no time axis there | Use snapshots (φ/E/D) or field-along-curve | `add_snapshot(field="phi")`, `add_field_line_monitor` | Manual §9.2, p. 38; TOOLS |
| 24 | Impedance plot mostly gaps | Excitation put almost no energy in that band | Check the drive spectrum; widen band | `set_excitation` | Manual §11.4, p. 47–48 |
| 25 | Port matrix band untrustworthy | Reciprocity error or drive conditioning climbing | Distrust that band; check waveform/terminations | `run_port_matrix` | Manual App. A.3, p. 56 |
| 26 | Port matrix refused | < 2 eligible ports, SPICE port present, static mode, no waveform | Fix setup | `configure_port_matrix` | Manual §5.4, p. 20; TOOLS |
| 27 | Beam diffracts from face edge | Beam wider than the face interior | Widen the domain rather than the waist | `add_gaussian_beam(waist=)`, `set_domain(spacing=)` | Manual App. A.1, p. 54 |
| 28 | Magnetic material not seen in port Z₀ | Mode solver assumes μ_r = 1 | Known limitation; full-wave run uses μ_r | — | Manual §7.2, p. 27; §8.3.1, p. 31 |
| 29 | Run refused on GPU / CUDA | CUDA unsupported (v0.3) and removed from Wavesim | Use numba | `set_config(key="backend", value="numba")` | Manual §12.3, p. 52; TOOLS set_config |
| 30 | First run pauses at "Loading solver" | Numba JIT compile, once per session | Wait | — | Manual §2.4, p. 5; §8.6, p. 35 |
| 31 | Solver import error | Missing numpy/scipy/numba or wrong repo path | Fix environment | `check_environment`, `set_config` | Manual §2.4, p. 5; SETUP §6 |
| 32 | Snapshot shows one colour | A few hot cells dominate the scale | Lower Clip / log scale in the viewer (GUI) | `load_results`, `capture_window(options={"combo": [..]})` | Manual Table 11.1, p. 48 |
| 33 | MS inductance depends on the box | No open boundary: flux walls lower it, symmetry raises it | Run with each; grow the spacing until they agree | `set_domain(ms_boundaries=, spacing=)` | Manual §10.6, p. 44; Table 4.3, p. 16 |
| 34 | MS self-inductance grows as the mesh is refined | Source is a Set Current filament | Use a Current Port for self-inductance; quote only the loop's mutual terms | `add_current_port` | Manual §10.1, p. 41; §10.3, p. 42 |
| 35 | MS ring or resistor carries no current | No Current Port's circuit reaches it (a static field induces none) | Cut a gap and add a Current Port in its circuit | `add_current_port` | Manual §10.5, p. 44 |
| 36 | MS resistor left out of the circuit | `carries_current` is `auto` and σ ≤ 1000 S/m | Set it to `conductor` | `set_material(carries_current="conductor")` | Manual §10.5, p. 43; §4.3.1, p. 15 |
| 37 | MS run refuses a voltage drive | All-PEC circuit: R = 0 | Put a conductive body in the circuit, or drive by current | `add_current_port(current=)` | Manual §10.5, p. 43 |
| 38 | Current Port refused: no return path, or a terminal "meets no conductor on the grid" | Circuit open in the model, or the mesh does not resolve the gap faces (e.g. a uniform grid whose lines miss them) | Close the circuit; keep the graded grid, which snaps to the gap faces | `set_mesh(nonuniform=true)`, `voxel_preview` | Manual §10.4, p. 43; §6.5, p. 24 |
| 39 | Two MS inductances of one part disagree | PEC (external, high-frequency) vs finite σ (DC, with internal part) | Decide which is wanted | `set_material(pec=, sigma=)` | Manual §10.1, p. 41 |

**Not covered by the sources:** numerical instability (blow-up) diagnosis other
than the lossy k > 1 rule; late-time PML instability; quantitative energy-decay
acceptance threshold — ask the user / treat as proposal.
