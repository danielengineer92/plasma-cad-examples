"""NEMA 17 motor mount plate, written by an AI agent, built by Plasma CAD from this script."""
from cadpart import Part, rounded_rect, rounded_rect_perimeter, slot, C

W = 70.0        # plate width and depth, mm
T = 6.0         # thickness
R = 8.0         # corner radius
BORE = 22.5     # motor pilot bore
PITCH = 31.0    # NEMA 17 bolt square
M3 = 3.4        # clearance holes
SLOT_W, SLOT_L = 5.5, 10.0   # corner slots for belt tension

p = Part("Motor plate", "NEMA 17 motor mount plate", material="Aluminum6061")
base = p.extrude(p.sketch("Plate", Part.XY, rounded_rect(W, W, R)), T, name="Plate")
p.fillet(base, [((0, W / 2, T), rounded_rect_perimeter(W, W, R))], 1.5, name="Edge fillet")
p.appearance(base, (0.13, 0.36, 0.78))
h = PITCH / 2
holes = [C((0, 0), BORE / 2)] + [C((x, y), M3 / 2) for x in (-h, h) for y in (-h, h)]
p.cut(p.sketch("Motor holes", Part.offset_xy(T), holes), T, name="Motor holes", through_all=True)
s = W / 2 - 8.0
slots = []
for x in (-s, s):
    slots += slot(x, -SLOT_L / 2 - 14, x, SLOT_L / 2 - 14, SLOT_W) + slot(x, -SLOT_L / 2 + 14, x, SLOT_L / 2 + 14, SLOT_W)
p.cut(p.sketch("Tension slots", Part.offset_xy(T), slots), T, name="Tension slots", through_all=True)
p.save("motor-plate.cadpart")
print("generated motor-plate.cadpart:", len(p.doc["features"]), "features")
