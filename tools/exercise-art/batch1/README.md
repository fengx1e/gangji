# Batch 1 Exercise-Art Pipeline (18 Weekly Training Exercises)

Self-authored, legally distributable 3D exercise GIF pipeline built on top of our finalized V6 athletic character (`display/ex_0025-display.blend`, CC0 MPFB + CC BY 4.0 Diego Luján García écorché) and reusable anatomical grip module (`display/hand_grip.py`).

## Covered Exercises (18 New + `ex_0025` = 19 Total)

| Training Day | Exercise Keys | Group |
|---|---|---|
| 周一肩 (Shoulders) | `ex_0233`, `ex_0192`, `ex_2318`, `ex_0602` | `incline_cable`, `upper_machine` |
| 周二腿+手臂 (Legs & Arms) | `ex_0585`, `ex_0586`, `ex_0598`, `ex_0597`, `ex_0592`, `ex_0200`, `ex_0194` | `leg_machine`, `upper_machine`, `incline_cable` |
| 周四背 (Back) | `ex_0197`, `ex_0218`, `ex_0007`, `ex_0199` | `incline_cable` |
| 周五胸 (Chest) | `ex_0025` (V6 baseline), `ex_0314`, `ex_0596`, `ex_1301` | `incline_cable`, `upper_machine` |

## Architecture

- `rig_core.py`: Loads the finalized V6 character (`ex_0025-display.blend`), applies `catalog.js` 17-muscle weights automatically, provides world-space `BodyPoser` (proper `SO(3)` 2-bone leg IK, dual-bone twist-distributed arm IK with `hand_grip.py` stacked-wrist gripping), studio 3-point lighting, Cycles OptiX GPU rendering, and compact 360×360 FFmpeg palette GIF export (`24 frames @ 12 fps`, targeting `~180–260 KB` per GIF).
- `props.py`: Modular commercial-gym prop & selectorized machine builders (incline bench, dumbbells, cable towers, lat pulldown & seated row stations, braided rope / D-handle / straight bar / pro lat bar attachments, pec-deck / reverse-fly cams, lever press frames, preacher curl, leg extension, prone leg curl, and hip adduction / abduction sleds).
- `batch1_exercises.py`: Per-exercise choreography builders and CLI runner.

## Usage

Render QA stills (Start + Peak) for a subset or all exercises:

```powershell
& "D:\Applications\Blender\blender-4.5.14-windows-x64\blender.exe" -b --factory-startup --python-exit-code 1 `
  --python "tools/exercise-art/batch1/batch1_exercises.py" -- `
  --group all --out "D:\Documents\ChatGPT\exercise-art-preview\batch1" --stills-only
```

Render full looping 360×360 GIFs for specific exercises or all 18:

```powershell
& "D:\Applications\Blender\blender-4.5.14-windows-x64\blender.exe" -b --factory-startup --python-exit-code 1 `
  --python "tools/exercise-art/batch1/batch1_exercises.py" -- `
  --only ex_0314 ex_0233 --out "D:\Documents\ChatGPT\exercise-art-preview\batch1"
```

Pass `--save-blends` to additionally export individual `.blend` scene files under `<out>/blends/`.
