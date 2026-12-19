# Plasma CAD guide for AI agents

The same guide is on the website at https://plasma-cad.com/learn/ai-agent-guide.

Read this page if a person asks you to make a part for [Plasma CAD](https://plasma-cad.com). It tells you how to write a part file that opens in the app with an editable feature tree. The person then opens the file, changes dimensions and keeps working by hand.

**The short version:** write a Python script that uses [`motor-plate-script/cadpart.py`](motor-plate-script/cadpart.py), run it, and give the person the `.plsmpart` file it saves. Don't write the JSON by hand. The helper creates stable ids, fills in every required field and refuses to save a broken part.

## 1. What a part file is

- A Plasma CAD part is plain JSON: `{"format_version": 12, "document": {...}}`.
- Both `.cadpart` and `.plsmpart` files open with **File > Open** in Plasma CAD 0.2.10 or newer.
- Units are millimeters. If the person gives inches, convert them (1 in = 25.4 mm).
- The document holds **sketches** (2D outlines on a plane) and **features** (operations that use those sketches, in order). Plasma CAD rebuilds the solid from the features every time the file opens.

## 2. The workflow

1. Copy `cadpart.py` from [`motor-plate-script`](motor-plate-script) next to your script.
2. Write the script: create a `Part`, add sketches and features, then call `save()`.
3. Run it with `python your_script.py`. If `save()` raises `PartError`, fix each problem it lists and run it again.
4. Tell the person to open the file in Plasma CAD and check the feature tree. Ask them to report any feature that shows as failed.

Keep the script. Changing a variable and running it again is the easiest way to make the next revision.

## 3. A complete example

A shortened version of [`motor-plate-script/make_motor_plate.py`](motor-plate-script/make_motor_plate.py), without the tension slots. The full script's 4 features rebuilt in Plasma CAD in about 0.1 s.

```python
from cadpart import Part, rounded_rect, rounded_rect_perimeter, slot, C

W, T, R = 70.0, 6.0, 8.0            # plate size, thickness, corner radius (mm)
BORE, PITCH, M3 = 22.5, 31.0, 3.4   # NEMA 17 pilot bore, bolt square, clearance hole

p = Part("Motor plate", "NEMA 17 motor mount plate", material="Aluminum6061")
base = p.extrude(p.sketch("Plate", Part.XY, rounded_rect(W, W, R)), T, name="Plate")
p.fillet(base, [((0, W / 2, T), rounded_rect_perimeter(W, W, R))], 1.5, name="Edge fillet")
p.appearance(base, (0.13, 0.36, 0.78))

h = PITCH / 2
holes = [C((0, 0), BORE / 2)] + [C((x, y), M3 / 2) for x in (-h, h) for y in (-h, h)]
p.cut(p.sketch("Motor holes", Part.offset_xy(T), holes), T, name="Motor holes", through_all=True)
p.save("motor-plate.plsmpart")
```

## 4. What the helper gives you

**Sketch geometry.** Each sketch is a list of these:

| Call | Makes |
| --- | --- |
| `L((x0, y0), (x1, y1))` | A line |
| `A(center, start, end)` | An arc, running counterclockwise from start to end |
| `C(center, r)` | A full circle |
| `rect(x0, y0, x1, y1)` | A rectangle from two corners |
| `rounded_rect(w, d, r, cx=0, cy=0)` | A rectangle with rounded corners |
| `slot(x0, y0, x1, y1, w)` | A slot with round ends, from center to center |
| `polyline(points)` | Lines through the points, closed by default |
| `rot_rect(cx, cy, w, h, deg)` | A rotated rectangle |
| `polar(n, radius)` | n points on a circle, for bolt circles |
| `hex_grid(pitch, inside_r)` | Hole centers on a hex grid inside a circle |

**Planes.** `Part.XY`, `Part.XZ`, `Part.YZ`, and offsets: `Part.offset_xy(d)` is the plane z = d. On XZ, a sketch's (a, b) is world (x, z).

**Features.** Each call returns the feature id.

| Call | Does |
| --- | --- |
| `p.sketch(name, plane, geos)` | Adds a sketch and returns its id |
| `p.extrude(sketch, dist, name=...)` | Adds material. `symmetric=True` centers it on the plane. `new_body=True` keeps it separate. |
| `p.cut(sketch, dist, name=..., through_all=False)` | Removes material, cutting down from the sketch plane |
| `p.revolve(sketch, name=...)` | Spins a profile around the sketch's vertical axis. `cut=True` removes material instead. |
| `p.fillet(owner, edges, radius)` | Rounds edges |
| `p.chamfer(owner, edges, distance)` | Bevels edges |
| `p.circular_pattern(feature, count)` | Repeats a feature around the Z axis |
| `p.appearance(body_feature, (r, g, b))` | Sets the display color, 0 to 1 |

**Materials** must be one of: `Steel`, `StainlessSteel`, `Aluminum`, `Aluminum6061`, `Brass`, `Copper`, `Titanium`, `Abs`, `Pla`, `Nylon`, `Oak`. Any other name stops the file from opening.

## 5. Rules that prevent failed features

- **Close every profile.** Line and arc ends must meet exactly. `save()` lists any loose ends.
- **Name every feature and sketch differently.** Names become ids, so duplicates collide.
- **Fillets and chamfers find edges by a point and a length.** `owner` is the feature that created the edge, usually the body extrude. Give a point that lies on the edge and the edge's length in mm. Put fillets right after the body feature, before the detail cuts.
- **Cut from the top face.** Put the hole sketch on `Part.offset_xy(thickness)` and use `through_all=True` for through holes.
- **Draw many identical cuts in one sketch** instead of using a circular pattern of a single cut. It rebuilds much faster.
- **Revolve profiles must not touch the axis with an arc end.** End them on a small flat at least 0.5 mm from the axis, or STL export fails.
- **Start simple.** Build the main body, run the script, then add holes, then fillets. That makes any failure easy to pin down.

## 6. Bigger examples

- [`scan-to-cad-purifier`](scan-to-cad-purifier): an AI-written script that rebuilt a phone scan of an air purifier as 9 editable features, using NumPy and SciPy to fit the scan. Read its README for what was measured and what was approximated.
- The other folders hold real part, assembly, sheet metal and drawing files saved by the app. Open them to see what finished files look like. Sheet metal, frames, assemblies and drawings are made in the app; the helper above covers solid parts.

## 7. What to tell the person

- The part opens in Plasma CAD 0.2.10 or newer, which is a free download for personal use at [plasma-cad.com](https://plasma-cad.com).
- Every feature can be edited in the app. Double-click one to change its dimensions.
- These are models, not checked drawings for manufacture. They should check every dimension before cutting material.
