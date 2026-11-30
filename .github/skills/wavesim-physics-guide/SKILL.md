---
name: wavesim-physics-guide
description: 'Physics rules of thumb for Wavesim FDTD, electrostatic and magnetostatic simulations, each cited to the Wavesim manual v0.3 or the Wavesim docs/source. Covers cells per wavelength, graded mesh, refine_body, CFL time step, PML depth and clearance, background spacing, PEC vs PML faces, symmetry, Gaussian / sinusoid / Gaussian+sine waveforms vs bandwidth, max_time and energy decay, conformal PEC, subpixel smoothing, lossy sigma limit, numba/numpy backend (no CUDA), modal/TEM vs lumped vs SPICE ports, port matrix Z/Y and S-parameters (Z0), probes, snapshots, energy/dissipation/voltage/current monitors, electrostatic capacitance (ground/symmetry, potentials, floating), magnetostatic inductance and resistance (Set Current loops, Current Ports, flux wall/symmetry). Use when proposing or justifying mesh/cell size, PML, domain padding, boundaries, waveform, run length, ports, S-parameters, monitors, materials, static-mode setup, or diagnosing failed/unphysical runs.'
user-invocable: true
---

# Wavesim physics guide

Rules of thumb for setting up and checking Wavesim simulations driven through
the `wavesim` MCP tools. Every rule is taken from one of these sources only:

| Key | Source |
|---|---|
| **Manual** | Wavesim Workbench manual v0.3 (`wavesim-workbench/manual/wavesim-manual-v0.3.pdf`). `p.` = the page number printed in the manual footer (PDF page = printed page + 3). |
| **README** | `Wavesim/README.md` (solver repository) |
| **SETUP** | `Wavesim/docs/HOW_TO_SET_UP.md` |
| **src** | Wavesim solver source, read-only, cited by file (used only where the docs are silent) |
| **TOOLS** / **PARAMS_FORMAT** / **MISSING_TOOLS** | `docs/TOOLS.md` / `docs/PARAMS_FORMAT.md` / `docs/MISSING_TOOLS.md` in this repository (tool names, parameters, known gaps) |

## How to use these rules

1. **Propose, never impose.** Present every number below as a *proposal* with a
   one-line rationale and its citation, e.g. *"Proposal: 20 cells/λ at
   f_max = 8 GHz (default; phase error a few tenths of a percent — Manual §8.1,
   p. 29). OK?"* The user decides; record decisions in SPECS/PARAMS.
2. **Cite every rule** you rely on, in the form used in this file.
3. **If a topic is marked "Not covered by the sources"**, say so and treat any
   suggestion as the user's call or an explicit, labelled assumption. Do not
   invent thresholds.
4. Prefer binding numbers to PARAMS (`"=NAME"`) so proposals stay editable
   (PARAMS_FORMAT §Binding).
5. Verify by convergence: change the mesh, rerun, compare (Manual §1.4, p. 2;
   §4.1.3, p. 9–11).

Detailed material: [ports and port matrix](./references/ports.md) ·
[failure modes and fixes](./references/failure-modes.md).

## Quick reference (defaults and limits)

| Quantity | Default / limit | Tool + parameter | Citation |
|---|---|---|---|
| Cells per wavelength (FDTD) | 20 (tool 1–1000) | `set_mesh(cells_per_wavelength=)` | Manual §6.4, p. 24; TOOLS set_mesh |
| Cell size formula | Δ = c / (f_max · N_λ · √(ε_r μ_r)) | `set_run_settings(max_frequency=)` re-derives | Manual §6.4, p. 24 |
| Cells per feature (both static modes) | 10 (tool 1–1000) | `set_mesh(cells_per_feature=)` | Manual §6.4, p. 24; §9.4, p. 39 |
| Max grading ratio | 1.5 (tool 1.0–5.0; solver guidance 1.5–2) | `set_mesh(max_grading=)` | Manual §6.5 Table 6.2, p. 25 |
| Min cell size | 0 = no limit | `set_mesh(min_cell_size=)` | Manual §6.5, p. 25 |
| Curvature refinement | 1.0 = off (tool 1–64) | `set_mesh(curvature_refinement=)` | Manual §6.5, p. 25 |
| Graded (snapped) grid | on | `set_mesh(nonuniform=)` | Manual §6.5, p. 24 |
| Cell cap | 10 M cells (graded: silently coarsened; uniform: run stops) | PARAMS `MAX_NUM_CELLS`, checked by `validate_setup` | Manual §6.8, p. 26; TOOLS validate_setup |
| Time step | Δt = 0.99 / (c·√Σ 1/Δmin²), set by the smallest cell | `mesh_info` → `dt_s` | Manual §6.8, p. 26 |
| PML depth | 8 cells, *inside* the box (tool 1–100) | `set_domain(pml_cells=)` | Manual §6.2–6.3, p. 23; TOOLS set_domain |
| Background spacing | 0 mm on every face | `set_domain(spacing=)` | Manual §6.1, p. 22 |
| FDTD face default | PML (alt. PEC) | `set_domain(boundaries=)` | Manual Table 6.1, p. 23 |
| ES face default | Ground (alt. Symmetry) | `set_domain(es_boundaries=)` | Manual Table 6.1, p. 23 |
| MS face default | Flux wall (alt. Symmetry) | `set_domain(ms_boundaries=)` | Manual Table 6.1, p. 23; §10.6, p. 44 |
| MS conductor rule (material) | Auto: carries current only above 1000 S/m | `create_material` / `set_material(carries_current=)` | Manual §10.5, p. 43 |
| Set Current / Current Port drive | 1 A | `add_current_loop` / `add_current_port` | Manual §10.3–10.4, p. 42–43; TOOLS |
| Max simulation time | 2 ns | `set_run_settings(max_time=)` | Manual §3.1, p. 6 |
| Max frequency (Simulation) | 1 GHz | `set_run_settings(max_frequency=)` | Manual §3.1, p. 6 |
| Source/port waveform default | Gaussian pulse, f_max **30 GHz** (tool default) | `excitation={"type":"gaussian","fmax":...}` | TOOLS add_source |
| Sinusoid ramp | 3 cycles, raised cosine | `{"type":"sinusoid","frequency":...}` | Manual Table 8.1, p. 30; src `sources.py` Sinusoid |
| Conformal PEC | on | `set_run_settings(conformal_pec=)` | Manual §7.4, p. 28 |
| Subpixel smoothing | off | `set_run_settings(subpixel=)` | Manual §7.4, p. 28 |
| Loss stability | k = σΔt / (2ε₀ε_r) < 1 | `create_material` / `set_material(sigma=)` | Manual §7.3, p. 28 |
| Lumped port load | R 50 Ω on; L 1 nH, C 1 pF off; series | `add_lumped_port(...)` | Manual Table 8.3, p. 33; TOOLS |
| S-parameter reference | Z0 = 50 Ω unless set | `export_results(z0=)` | TOOLS export_results |
| Snapshot interval | 20 steps' worth of time | `add_snapshot(record_interval=)` | TOOLS add_snapshot |

## 1. Cells per wavelength, mesh grading and refinement

- **FDTD cell size** follows Δ = c/(f_max·N_λ·√(ε_r μ_r)); N_λ default 20. The
  customary range is 10–20 cells/λ; at 20 the phase-velocity error is a few
  tenths of a percent, and dispersion error falls as Δ² (Manual §8.1, p. 29;
  §6.4, p. 24). Tools: `set_run_settings(max_frequency=)` (re-derives the
  cell), `set_mesh(cells_per_wavelength=)` or `set_mesh(cell_size=)`
  (`"auto"` re-derives).
- **Graded mesh**: background ε_r/μ_r set the coarse size; each dielectric body
  is meshed at its own shorter wavelength, and the fine spacing spans the whole
  slab on each axis. **Uniform grid** uses the highest-index non-PEC material
  (Manual §6.4, p. 24). Tool: `set_mesh(nonuniform=)`.
- Grid lines snap to bounding-box faces, flat faces normal to an axis, cylinder
  silhouettes and face outlines; cells grade up to the background size; nothing
  is snapped or refined inside the PML (Manual §6.5, p. 24).
- **Transmission lines need more cells across their cross-section than the
  wavelength rule gives.** Coax at 8 GHz, 20 cells/λ → about 7 cells across the bore,
  Z₀ +5.9 %; refined to 0.5 mm cells → +0.46 % (Manual §1.4, p. 2; §4.1.3,
  Table 4.1, p. 9–11). Tool: `refine_body(body=, cells=[nx,ny,nz])` (needs
  the graded grid; counts are lower bounds; can only make cells finer;
  `cells=0` clears) (Manual §6.6, p. 25; TOOLS refine_body).
- **Local refinement saves cells, not steps**: Δt follows the smallest cell
  anywhere; the coax refinement cut cells 3.7× but steps only 12 % (Manual §6.8,
  p. 26; §8.6, p. 36). One 0.1 mm layer in a 1 mm grid → 5.8× more steps. Run
  time ∝ cells × steps.
- `min_cell_size` protects Δt by merging feature lines closer than it (moves an
  interface by up to half that size) (Manual Table 6.2, p. 25).
- `curvature_refinement` > 1 helps surfaces tangent to a grid plane (sphere
  pole, cylinder side) but adds whole planes of cells: keep modest; off by
  default because of Δt cost (Manual Table 6.2, p. 25; §6.8, p. 26).
- Inspect before running: `mesh_info`, `cross_section(grid=true)`,
  `voxel_preview` (Manual §5.6, p. 21; §6.7, p. 25–26; TOOLS voxel_preview).
  A cell count or Δt far from expected in the run summary means the mesh is not
  the intended one (Manual §8.6, p. 36).
- Above 10 M cells a graded mesh is coarsened silently; check the cell count
  (Manual §6.8, p. 26).

## 2. PML thickness and clearance

- PML = convolutional PML; default 8 cells; it occupies the **outermost cells of
  the box**, not a shell outside it (Manual §6.2–6.3, p. 23; §8.1, p. 29).
  Tool: `set_domain(pml_cells=)` (1–100).
- **A recommended PML depth other than the default: not covered by the
  sources — ask the user / treat as proposal.** (README's code example uses
  `d_pml=10`; that is an example, not a rule.)
- A PML face facing radiating / near-field content needs **spacing > PML depth
  plus a margin in which the near field can decay** (Manual §6.3, p. 23). The
  size of that margin is **not covered by the sources — treat as proposal**.
- PML absorbs a wave leaving the domain; it does **not** cleanly absorb a
  structure that stops inside it, an undecayed evanescent field, or a mode it
  was not designed for (Manual §8.1, p. 29–30).
- Absorber cells stay uniform at the background size (Manual §6.5, p. 24).

## 3. Domain padding / spacing

- Domain = smallest box containing assigned bodies, point sources, lumped/SPICE
  port ends, voltage/current paths and snapshot planes, plus per-face background
  spacing (default 0 mm) (Manual §3.3, p. 7; §6.1, p. 22). Tool:
  `set_domain(spacing=<mm> | {"x0":..,"z1":..})`.
- **Spacing 0 on purpose** = carry a line/substrate/trace straight out through
  the face so the PML makes it infinitely long (Manual §6.3, p. 23; TOOLS
  set_domain).
- A body that ends, bends or changes cross-section inside the PML reflects; the
  workbench warns "In the PML" / "absorber is not invariant" (Manual §6.3,
  p. 23–24); `validate_setup` warns on objects in the PML (TOOLS).
- Modal-port faces ignore spacing (taken as 0) (Manual §6.2, p. 23).
- Electrostatic: keep conductors off Ground faces with spacing (example: 3 mm
  on all faces for a 1 mm-gap plate pair) or use Symmetry (Manual §4.2.1,
  p. 12; §9.4, p. 39).
- Spacing is filled with the background material (Manual §6.1, p. 22; §7.5,
  p. 28). Tool: `set_domain(background=)` (re-derives the cell size).

## 4. PEC vs PML faces, symmetry

- FDTD faces: **PML** (absorbs outgoing waves, default) or **PEC** (forces
  tangential E = 0: a perfect mirror) (Manual Table 6.1, p. 23; §8.1, p. 30).
  Tool: `set_domain(boundaries=)`.
- PML suits a face a wave only has to leave; a modal port suits a face at which
  a line is driven or measured (Manual §8.3, p. 31).
- Modal-port faces become the port (no PML/PEC/spacing); Gaussian-beam and
  SPICE-driven modal-port faces are forced absorbing (Manual §6.2, p. 23;
  TOOLS set_domain).
- Per-face CPML lets PEC walls and symmetry planes be combined with absorbing
  ends (README §Features). **Which field symmetries a PEC face represents, and
  when to halve an FDTD model: not covered by the sources — ask the user.** No
  PMC face is offered (Manual Table 6.1, p. 23).
- A PEC *background* fills the box with metal (waveguide/cavity interiors);
  conformal PEC does not apply to it (Manual §7.5, p. 28).
- Electrostatic: **Ground** (φ = 0; the box is the reference conductor) or
  **Symmetry** (∂φ/∂n = 0; halves mirror-symmetric models, closes shielded
  structures) (Manual §9.1, p. 37; §9.4, p. 39). Tool:
  `set_domain(es_boundaries=)`.
- Magnetostatic: **Flux wall** (no flux crosses; a perfect conductor that joins
  whatever touches it) or **Symmetry** (magnetic mirror) — see §13.

## 5. Waveform choice vs bandwidth

| Family (manual) | Use | Tool `excitation` | Citation |
|---|---|---|---|
| Gaussian Pulse | Broadband; one run covers the band; default and usual port choice | `{"type":"gaussian","fmax":..}` | Manual Table 8.1, p. 30 |
| Sine Wave | Single-frequency steady state; abrupt switch-on → rings | type key not documented in TOOLS | Manual Table 8.1, p. 30 |
| Sinusoid (ramped CW) | Steady state, eased in over 3 cycles so the turn-on does not ring | `{"type":"sinusoid","frequency":..}` | Manual Table 8.1; TOOLS add_gaussian_beam |
| Rectangular Pulse | Step response, time-domain reflectometry | type key not documented in TOOLS | Manual Table 8.1 |
| Gaussian + Sine | Narrow band around a carrier at low cost | `{"type":"gaussian_sine","frequency":..,"fmax":..}` | Manual Table 8.1; TOOLS set_excitation |

- **Set the waveform f_max equal to the Simulation f_max.** A waveform's f_max
  does not follow the Simulation's; energy above the meshed band is
  under-resolved and nothing reports it (Manual §8.2, p. 30). The tool default
  is **30 GHz** while the Simulation default is **1 GHz** (TOOLS add_source;
  Manual §3.1, p. 6) → always pass `fmax` explicitly; retune with
  `set_excitation`.
- Gaussian bandwidth and duration are reciprocal (Manual §8.2, p. 30);
  `GaussianPulse.for_fmax` sets the −3 dB bandwidth ≈ f_max (src
  `wavesim/sources.py`). Its spectrum above 10⁻³ of peak extends far past f_max
  (8 GHz pulse → ~30 GHz) (Manual §11.3, p. 47).
- Point source: illuminate a resonator / probe a response; **not** for driving
  a transmission line (use a modal port) (Manual §8.2, p. 30).
- Prefer the ramped sinusoid over a bare sine: an abrupt turn-on is a broadband
  impulse that excites unrelated resonances (src `sources.py` Sinusoid; Manual
  Table 8.1).
- Units: waveform values are SI; with tools pass `"8 GHz"` (case-sensitive:
  `mHz` ≠ `MHz`) (Manual §3.2, p. 7; TOOLS §Conventions).

## 6. Run length and convergence (energy decay)

- A run always ends at max time (default 2 ns) whatever the fields are doing
  (Manual §3.1, p. 6; §4.1.4, p. 12). Tool: `set_run_settings(max_time=)`
  (prefer `"=T_MAX"`); `start_run(steps=)` overrides for one run;
  `start_run(duration=)` sets max time permanently (TOOLS start_run).
- **Add an energy monitor** (`add_energy_monitor`): interior energy should rise
  as the pulse is launched and decay to nothing; the coax example fell eleven
  orders of magnitude (Manual §4.1.4, p. 12; §8.5, p. 34).
- **Energy that levels off** = field still trapped in the domain → truncated
  transform, Z(f) unreliable at the low end → lengthen max time / fix the
  terminations (Manual §4.1.4, p. 12).
- **A numeric decay threshold (e.g. "−40 dB") is not covered by the sources —
  treat as proposal.**
- Quick check: `start_run(steps=<a few hundred>)` (TOOLS start_run).
- Mesh convergence: rerun at ≥ 2 resolutions; the result should stop changing
  (Manual §1.4, p. 2; Table 4.1, p. 11; Table 4.2, p. 14).

## 7. Conformal PEC and subpixel smoothing

- **Conformal (cut-cell) PEC** — on by default. Removes the first-order error in
  a line's impedance and the spurious higher-order mode a staircased conductor
  launches at a modal port. Costs slower voxelisation; barely-clipped cells are
  clamped for stability at a threshold the run summary reports. Restricts the
  run to the CPU (Manual §7.4, p. 28). Tools: `set_run_settings(conformal_pec=,
  conformal_area_threshold=)`.
- Not in effect when conductors lie exactly on grid lines (the staircase is
  already exact) (Manual §4.2.4, p. 14); not applied to a PEC background
  (Manual §7.5, p. 28).
- **Subpixel smoothing** — off by default; gives cells cut by a dielectric
  boundary an averaged, direction-dependent ε so results vary smoothly as the
  geometry moves; PEC unaffected (Manual §7.4, p. 28). Tool:
  `set_run_settings(subpixel=)`.
- **When to turn subpixel on, and its accuracy limits: not covered beyond the
  above — treat as proposal** (e.g. parametric sweeps of dielectric geometry,
  labelled as an inference).

## 8. Materials, lossy media and backend limits

- Constants are frequency-independent; no dispersion model (Manual §7.2,
  p. 27). The panel accepts ε_r ≥ 1; the tool accepts > 0 (Manual Table 7.1;
  TOOLS create_material).
- **Loss stability:** k = σΔt/(2ε₀ε_r) must stay < 1; above it the field flips
  sign every step — the run completes, looks normal, and is wrong. With 1 mm
  cells the limit is σ ≈ 9 S/m (ε_r = 1), ≈ 740 S/m (ε_r = 80). **Model metals
  as PEC**, not as large σ; a finer grid lowers Δt and k (Manual §7.3,
  p. 28). `validate_setup` warns on the lossy time step (TOOLS). None of this
  applies to a magnetostatic run: there a copper body at its real σ is correct
  (Manual §7.3, p. 28; see §13).
- Overlapping bodies of different materials: cell ownership not guaranteed →
  cut one from the other with `boolean` (Manual §7.1, p. 27).
- Unassigned bodies take no part in the simulation (Manual §3.3, p. 7).
- The modal-port mode solve assumes μ_r = 1 on the port plane (Z₀, L, v ignore
  μ_r); the full-wave run does use μ_r (Manual §7.2, p. 27; §8.3.1, p. 31).
- **Backends:** the solver supports only `numpy` (reference, much slower) and
  `numba` (multithreaded, ~10–12× faster, bit-identical) (README §Features;
  src `wavesim/simulation.py` `_load_backend`; Manual Table 12.2, p. 52).
  Conformal PEC or any lossy material restricts the run to CPU (Manual §7.3,
  p. 28; §7.4, p. 28; §12.3, p. 52). Electrostatic, magnetostatic and mode solves
  always run on CPU (Manual §12.3, p. 52). **No CUDA**: unsupported in v0.3 and
  removed from Wavesim; the agent config accepts only `auto|numba|numpy` (Manual §12.3,
  p. 52; TOOLS set_config). Tool: `set_config(key="backend", value="numba")`.
- Numba sweet spot ~4–6 threads (memory-bound stencil) (README §Quickstart) —
  not exposed by any tool.

## 9. Ports: lumped vs modal/TEM vs SPICE

Summary; rules and pitfalls in [references/ports.md](./references/ports.md).

- **Modal port** (`add_modal_port`) — feed/terminate a transmission line whose
  PEC cross-section cuts a domain face; exact matched TEM termination down to
  DC; records V, I and Z(f). The line must reach the face and end there (Manual
  §8.3, p. 30–31).
- **Lumped port** (`add_lumped_port`) — R/L/C (+ optional V/I source) on a
  straight line across a gap; delivers exactly the typed value; the gap's own
  cell capacitance sits in parallel (Manual §8.4, p. 33).
- **SPICE** (`add_spice_line_port`, `add_modal_port(drive_mode="spice")`) —
  only for nonlinear / many-component circuits; a plain R/L/C belongs in a
  lumped port; needs PySpice + ngspice; experimental (Manual App. A.2, p. 55).
- **Gaussian beam** (`add_gaussian_beam`) — illuminate scatterers/apertures;
  keep the beam inside the face; launch not amplitude-calibrated (Manual
  App. A.1, p. 54–55).

## 10. Port matrix and S-parameters

- The Z matrix (V = Z I) is a property of the structure; N ports → N runs, each
  driving one port with all other sources silenced; needs ≥ 2 modal/lumped
  ports and no SPICE port (Manual App. A.3, p. 55–56). Tools:
  `configure_port_matrix`, `run_port_matrix`.
- Check reciprocity error and drive conditioning (> 10¹⁰ → gap) before trusting
  a band (Manual App. A.3, p. 56).
- Not de-embedded: includes the line between plane and component and a lumped
  port's cell capacitance (Manual App. A.3, p. 56).
- The matrix itself is not an S-matrix; `export_results` derives S from it as
  S = (Z − Z₀I)(Z + Z₀I)⁻¹ with a real Z₀, 50 Ω unless `export_results(z0=)`,
  and writes Touchstone files. A modal port's own Z_ref is not used. An ordinary
  run gives one-port `.s1p` files with every other port in its own termination;
  only a port matrix gives the full `.sNp` (Manual App. A.3, p. 56; App. C.3,
  p. 61; TOOLS export_results). Ask the user for the reference impedance (a modal
  port's own Z_ref is its mode Z₀ — Manual §8.3.3, p. 32).

More: [references/ports.md](./references/ports.md#port-matrix-z--y-and-s-parameters).

## 11. Monitors and probes

| Monitor | Measures | Tool | Citation |
|---|---|---|---|
| Probe | one component Ex…Hz or \|E\| / \|H\| at a point (snapped to a cell); cheapest | `add_probe(position=, component=)` | Manual §8.5, p. 34 |
| Snapshot | 2-D slice movie of E, H or S = E×H (all 3 components); ES: one φ, E or D frame; MS: one B (default), H, A or J frame | `add_snapshot(field=, normal=, offset=, record_interval=)` | Manual §8.5, p. 34; §9.2, p. 38; §10.2, p. 42 |
| Energy | total EM energy vs time; interior (excl. PML, default) and/or whole domain; one per document | `add_energy_monitor(interior=, full=)` | Manual §5.3, p. 19; §8.5, p. 34 |
| Dissipation | ohmic P = Σ σ\|E\|² dV; zero if nothing is lossy; one per document; keep to interior | `add_dissipation_monitor(interior=, full=)` | Manual §8.5, p. 34; TOOLS |
| Voltage | V = ∫E·dl along an open path, first → last point | `add_voltage_monitor(path=)` | Manual §5.3, p. 19–20; §8.5, p. 35 |
| Current | I = ∮H·dl around a closed loop, right-hand rule; MS: one value, the static loop integral | `add_current_monitor(path= \| circle=)` | Manual §5.3, p. 19–20; §8.5, p. 35; §10.7, p. 45 |
| Field along curve | φ / E / D vs distance along a curve (electrostatic only) | `add_field_line_monitor` | Manual §9.6, p. 40 |
| Ports | modal/lumped/SPICE ports record their own V(t), I(t) → Z(f) | — | Manual §8.3.3, p. 32; §11.1, p. 46 |

- Nothing is saved that no monitor asked for (except port records) (Manual
  §8.5, p. 33).
- Snapshot frames are interpolated to cell centres at one instant, so S is a
  true Poynting vector (Manual §8.1, p. 30). Choose `record_interval` with the
  output size in mind (Manual §8.5, p. 34).
- Electrostatic runs ignore probes; energy/voltage/current monitors record
  nothing (Manual §9.2, p. 38). Magnetostatic runs are the same, except that
  each current monitor gives its loop integral once (Manual §5.3, p. 19; §10.2,
  p. 42).
- Re-point a path monitor with `set_monitor_path` (TOOLS).

## 12. Electrostatic mode

- Solves ∇·(ε∇φ) = 0 with PEC conductors at fixed potential or fixed charge;
  returns φ, E, charges and the capacitance matrix (Manual §1.3, p. 1; §9.1,
  p. 37). Tool: `set_solver_mode(mode="electrostatic", extract_capacitance=,
  unset_conductors=)`.
- Conductors: `set_potential(body=, mode="potential"|"floating"|"default",
  volts=, charge=, unset_default=)`; touching bodies are one piece of metal
  with one condition; conflicts are refused (Manual §9.3, p. 38–39).
- Mesh: thinnest bounding-box dimension of any body ÷ cells per feature (10);
  re-derived when bodies change; fine cells are cheap (no Δt) (Manual §6.4,
  p. 24; §9.4, p. 39–40). Tool: `set_mesh(cells_per_feature=)`.
- **A conductor touching a Ground face is shorted to it**; extraction then
  fails, and a floating body there is refused. Fix: Symmetry on those faces,
  more spacing, or `extract_capacitance=false` (Manual §9.4, p. 39).
- Capacitance extraction: one extra solve per conductor (each at 1 V, others at
  0 V); needs ≥ 2 conductors; independent of the set potentials (Manual §9.2,
  p. 38).
- Quote the **mutual** matrix for a two-terminal capacitor; the Maxwell diagonal
  also contains the capacitance to the box (example 1.742 pF vs 1.024 pF mutual)
  (Manual §4.2.3, p. 13; §9.1, p. 37). All faces Symmetry → Maxwell rows sum to
  zero; mutual values stay exact (Manual §9.4, p. 39).
- Sanity check: W = ½ Σ Qᵢ Vᵢ (Manual §9.1, p. 37; §4.2.3, p. 13).
- Sources, ports and probes are ignored in ES mode (Manual §9.2, p. 38).

## 13. Magnetostatic mode

- Solves ∇×(μ⁻¹∇×A) = J for DC currents; returns B, H, A, J, each source's flux
  linkage, circuit resistances, the field energy and the inductance matrix
  (Manual §1.3, p. 1; §10.1, p. 41). Tool:
  `set_solver_mode(mode="magnetostatic", extract_inductance=)`. No time axis,
  absorber or waveform; point sources, modal/lumped ports and probes are ignored;
  energy and voltage monitors record nothing (Manual §10.2, p. 42).
- **Two sources.** *Set Current* (`add_current_loop`): a filament around a closed
  curve, for the field of a known current and for **mutual** inductance. Its
  **self-inductance depends on the mesh and is not a result** (nor is any
  coupling coefficient that uses it). *Current Port* (`add_current_port`): a
  current across a gap in a real conductor, for **self-inductance** and
  resistance (Manual §10.1, p. 41; §10.3, p. 42; §10.4, p. 42–43).
- **Current Port rules:** two flat faces facing each other across a gap that
  holds no metal. Positive current leaves A, crosses the gap to B and returns
  B → A through PEC, current-carrying bodies or the flux walls; with no return
  path the solver refuses. A gap thinner than a cell is rounded to one layer; a
  gap holding no whole cell leaves the port out (Manual §10.4, p. 43).
- **Two kinds of conductor, two different inductances.** PEC expels the field:
  external inductance, the high-frequency limit (exported as `hf`). A body of
  finite σ carries DC current through its whole section: internal part included,
  and a DC resistance (exported as `dc`). They are not two estimates of one
  number; a round wire's internal part is 50 nH/m (Manual §10.1, p. 41; §10.7,
  p. 45).
- **`carries_current`:** `auto` = only above 1000 S/m (a metal); `conductor` =
  any σ > 0 (this is how a resistor is made); `insulator` = never. In series with
  a port, σ sets the resistance, not the current; an all-PEC circuit reports no
  R (Manual §10.5, p. 43).
- **Voltage drive** gives I = V/R, so it needs a conductive body in the circuit;
  an all-PEC circuit is refused (Manual §10.5, p. 43).
- **A static field induces no current.** A conductor that no Current Port's
  circuit reaches carries none, whatever flows nearby (Manual §10.5, p. 44).
- **There is no open boundary.** A flux wall lowers every inductance, symmetry
  raises it; the free-space value lies between. Run once with each and grow the
  spacing until they agree. Ring example: 101 % apart at 6 mm spacing, 29 % at
  12 mm, 6.6 % at 24 mm, 1.2 % at 48 mm; clearance ≈ 1.5 × the structure's size for 1 % (Manual
  §10.6, p. 44; §4.3.4 Table 4.3, p. 16). Tool:
  `set_domain(spacing=, ms_boundaries="flux wall" | "symmetry")`.
- **Affordable large box:** few cells per feature plus `refine_body` on the
  conductors (graded mesh) (Manual §4.3.4, p. 16; §10.6, p. 44). Cell size rule as
  in electrostatics: thinnest feature ÷ 10 (Manual §10.6, p. 44).
- On the high side of each axis the solve ends one background cell inside the
  box; this matters for a small box with a coarse background (Manual §10.6, p. 44).
- **Cost:** one source: extraction is free. N sources: N solves, each at 1 A, so
  the matrix does not depend on the currents set (which fix only the slices and
  the flux linkages). Voltage drive with other sources but without extraction
  costs one extra solve. Heavier than electrostatics: three unknowns per node
  (Manual §10.2, p. 42; §10.5, p. 43–44).
- **Checks on any run:** W = ½∫J·A = ½∫B·H; a current monitor around a conductor
  must read the current it encloses (exact when the curve follows the cell
  centres, a few percent off for a circle); R = ℓ/(σA) where the geometry gives
  it (Manual §10.7, p. 45; §4.3.3, p. 15).
- A slices show one of many equivalent potentials (only its curl is physical); J
  does not include the surface current on PEC (Manual §10.1, p. 41; §10.7, p. 45).

## 14. Common failure modes and fixes

Top items; the full table (symptom → cause → fix → tool → citation) is in
[references/failure-modes.md](./references/failure-modes.md).

- Coarse line cross-section → Z₀ off by several % → `refine_body` (Manual §4.1.3).
- Waveform f_max ≠ Simulation f_max → energy above the meshed band (Manual §8.2).
- Body ends inside the PML / zero spacing on a radiating face → reflections that
  look like a poor absorber (Manual §6.3).
- Line not reaching, or passing through, a modal port → wrong Z, long ringing
  (Manual §8.3).
- σ too large (k > 1) → silently wrong; use PEC (Manual §7.3).
- Energy plateau → run too short or field trapped (Manual §4.1.4).
- ES conductor touching a Ground face (Manual §9.4).
- MS inductance quoted from one boundary type in a small box (Manual §10.6).
- Graded mesh > 10 M cells coarsened silently (Manual §6.8).
