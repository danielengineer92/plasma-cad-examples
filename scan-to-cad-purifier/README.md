# Scan to CAD | Air purifier

The two 24-second MP4s show an AI-assisted exterior reconstruction in Plasma CAD 0.2.10. The 4:5 version is framed for a mobile feed. The square edit uses a different layout so the viewport stays visible. Both have original music and sound design, with the story shown in text.

## Files

- `CAD/Air-purifier.plsmpart` is the edited model saved by Plasma CAD. Open it to see the feature tree.
- `CAD/Before.plsmpart` is the script-generated model before the slot edit.
- `CAD/Air-purifier.step` contains the exported solid. `CAD/Air-purifier.stl` is the closed final mesh in millimeters.
- `Rebuild/Purifier.stl` is the cropped and aligned reference scan. It is an open reference surface.
- `Rebuild/rebuild.py` is the AI-written, purifier-specific modeling script. It uses the included Plasma CAD part builder.
- `Evidence` contains real views from the app and the feature states on reopening.

## Reproduce the build

In a fresh copy of the Rebuild directory, use Python 3 with NumPy and SciPy installed.

```sh
python rebuild.py Purifier.stl
```

This writes `Purifier.plsmpart` with 44 mm intake slots. Open that file in Plasma CAD. Double-click **Intake slots**, change **Distance** to **68 mm**, apply and save a copy. The finished file in CAD already has that edit. Running the script with `--slots 68` creates the revised design directly. The script overwrites its own output, so keep your changed part under a different name.

## What was measured

The source STL contained 1,692,298 triangles, including the room and table. We isolated 87,770 triangles around the purifier, aligned the housing and calibrated the envelope to the owner's 10 in height and 6 in width. The width and depth from the fitted footprint differed by about 0.1%, so the model uses a 6 in depth. The overall design is 152.4 × 152.4 × 254 mm, including the control cap.

The script fits rounded corners to the side-wall samples. The swirl pattern, slat count, controls and small radii are design approximations guided by the owner's photo. The housing is an exterior study. It omits the cord, label, fan, filters, internals and electronics. The vents are modeled as recesses. This is not a drawing for manufacture or an exact replica.

## Checks

All nine native features rebuilt successfully after the edit and a fresh open. The edit rebuilt one feature and reused the other eight. Comparing the two exported STLs found 80 separate slot end faces at each chosen height. The final STL has 26,620 triangles, and every edge is shared by exactly two triangles. The STEP file contains one manifold solid.

## Ad accuracy

The photo and KIRI scan are supplied assets. The sweeping light is an animation of the textured capture and cropped STL. The command display condenses actual output from the script. The feature sequence, field close-ups and rotation are captures from the running app. The dark opening and closing renders use the final CAD export. The demonstration uses an external AI agent, custom Python code and reference material. Avoid claims of automatic one-click conversion, a built-in scanner, or an AI subscription bundled with Plasma CAD.
