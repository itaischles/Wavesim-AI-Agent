# What the Wavesim tools can and cannot build

Feasibility reference for the specification phase. Source: `docs/TOOLS.md`
(90 tools) and `docs/MISSING_TOOLS.md`. "No tool" means the agent has no
tool for it — not necessarily that Wavesim cannot do it. Report anything in the
"No tool" lists with the *Missing tool* template.

## Geometry

| Available | Tool | Bindable to PARAMS |
|---|---|---|
| Box | `create_box` | length/width/height, position components, rotation angle |
| Cylinder (full or sector) | `create_cylinder` | radius or diameter, height, position, angle |
| Sphere | `create_sphere` | radius, position |
| Cone / frustum | `create_cone` | radii, height, position, angle |
| Torus | `create_torus` | radii, position |
| Wedge (ramp, trapezoidal prism) | `create_wedge` | all ten bounds, position |
| Extruded polygon (patch, taper, pad) | `create_extruded_polygon` | height, offset — **vertices are not bindable** |
| Boolean fuse / cut / common | `boolean` | follows its inputs |
| Mirror | `mirror` | base point |
| Linear / polar array | `linear_array`, `polar_array` | count, spacing / count, angle, centre |
| Fillet / chamfer | `fillet`, `chamfer` | **not bindable** (evaluated once) |
| Move / rotate | `transform` | **not bindable** (relative one-off); refused on bound placements |
| STEP import | `import_step` | file must be inside the project (e.g. `imports/`) |
| Measure, validity + overlaps | `measure`, `check_geometry` | — |

**No tool:** loft, sweep along a path, revolve of a profile, sketches / splines /
arbitrary curves for solids, helix, text, shell/thickness, offset surfaces.
Workarounds to *offer* (user decides): approximate with cones/wedges/booleans/
arrays, or import a STEP made elsewhere.

## Materials
Isotropic `eps`, `mu`, `sigma` (S/m) or PEC (`create_material`, `set_material`,
bindable). `carries_current` (`auto` / `conductor` / `insulator`) decides whether a
body carries DC current in magnetostatics. Background medium via `set_domain(background=...)`.
**No tool:** dispersive (Debye/Drude/Lorentz) models, anisotropic tensors,
magnetic conductivity, frequency-dependent tables.

## Excitation and ports (FDTD only)
- Soft point source of one field component: `add_source` (Ex…Hz).
- Gaussian beam / plane-wave-like illumination from a domain face:
  `add_gaussian_beam` (not amplitude-calibrated).
- Lumped R/L/C port, optional Thevenin/Norton drive: `add_lumped_port`.
- Modal (TEM) port on a domain face: `add_modal_port` (waveform or SPICE drive).
- SPICE co-simulation: `add_spice_line_port`, `add_modal_port(drive_mode="spice")`
  (legacy `add_spice_tem_port`) — needs PySpice + ngspice; untested on the build
  machine. The **netlist file** must be provided by the user (the agent cannot
  write files).
- Waveforms (`excitation` dict): `gaussian` (`fmax`), `gaussian_sine`
  (`frequency`, `fmax`), `sine`, `sinusoid` (ramped CW, `ramp_cycles`), `rect`
  (`start_time`, `rise_time`, `flat_time`, `fall_time`); `amplitude`, `phase`.
- N-port Z/S matrix: `configure_port_matrix` + `run_port_matrix` (≥ 2 lumped or
  modal ports; not with SPICE ports).
**No tool:** TFSF plane wave, waveguide modes other than the TEM/dominant mode
solve, user-defined arbitrary waveforms from a file, current sheet sources.

## Electrostatic
`set_solver_mode('electrostatic', extract_capacitance=..., unset_conductors=...)`,
`set_potential` (PEC bodies: potential / floating charge), `es_boundaries`
(`ground` / `symmetry`) in `set_domain`, snapshots `phi`/`E`/`D`,
`add_field_line_monitor`.

## Magnetostatic
`set_solver_mode('magnetostatic', extract_inductance=...)`; DC sources:
`add_current_loop` (filament around a closed curve, points or a circle) and
`add_current_port` (current or voltage drive across a gap between two flat faces
of a conductor); `carries_current` on materials; `ms_boundaries` (`flux wall` /
`symmetry`) in `set_domain`; snapshots `B`/`H`/`A`/`J`; current monitors give ∮H·dl.
Results: inductance matrix, coupling, DC resistance, flux linkage, field energy.
**No tool:** frequency-dependent (skin-effect, eddy-current) inductance or
resistance, nonlinear/saturating materials, permanent magnets, force/torque, open
boundaries (bracket with the two wall types instead), a voltage-driven loop.

## Monitors
Point probe (`Ex…Hz`, `|E|`, `|H|`), field snapshot plane (E, H, Poynting S;
GIF animation), total energy (interior/full), ohmic dissipation, voltage
∫E·dl along a path, current ∮H·dl around a loop, field along a curve
(electrostatic only).
**No tool:** far-field / radiation pattern / directivity / gain, RCS,
frequency-domain (DFT) field monitors, flux through a surface, Q-factor
extraction, SAR, 3D volume field export.

## Mesh and domain
Cell size / cells per wavelength / cells per feature (`set_mesh`), graded
non-uniform grid, min cell, curvature refinement, per-body refinement
(`refine_body`), subpixel smoothing + conformal PEC (`set_run_settings`),
padding per face, PML/PEC per face (static modes have their own walls), PML cells, background (`set_domain`).
**No tool:** PMC walls, periodic / Bloch boundaries.

## Runs and outputs
Single run (`start_run`, optional `steps`/`duration`), port matrix, one-parameter
sweep with explicit values (`run_sweep`), cancel, archive. Exports: CSV time
series and spectra, port impedance, Touchstone `.sNp`, S/Z CSV, capacitance and
charges, inductance, coupling and source tables, PNG plots, GIF (MP4 with ffmpeg), `summary.md`, `manifest.json`,
sweep `summary.md` + `results.csv`. Setup panels and result windows as images:
`capture_window`.
**No tool:** multi-parameter / nested sweeps, optimisation loops, custom
post-processing (fitting, de-embedding, custom plots), restarting a run from a
saved state.
