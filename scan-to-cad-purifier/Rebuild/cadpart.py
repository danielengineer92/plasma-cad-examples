"""Tiny builder for Plasma CAD .cadpart files (format_version 12 = 0.2.6's latest).

FORMAT_VERSION matters: files marked older than 4 get MIGRATED on open, e.g. an
EdgeFlange MaterialInside is relabelled BendOutside (flange 6 mm too deep).
Version 12 builds every pre-2026-12-16 part identically (20 parts checked).

    from cadpart import Part, L, A, C
    p = Part("Name")
    sk = p.sketch("Profile", Part.XZ, [L((0,0),(50,0)), ...])
    p.revolve(sk)                       # around the sketch's vertical axis
    top = p.sketch("Top", Part.offset_xy(30), [C((0,0),5)])
    p.cut(top, 10)                      # cuts DOWN from the sketch plane
    p.save("path/part.cadpart")

Robustness built in:
- IDs are STABLE: the same part name + item name gives the same id on every
  run (uuid5), so references (fillet owners, appearances) survive regeneration.
- `save()` VALIDATES first and refuses to write a broken part: open profiles,
  bad arcs, duplicate names, references to missing features/sketches.
- DRAFT mode: `p.cut(..., heavy=True)` marks expensive detail; with
  PCAD_DRAFT=1 in the environment (pcadqa `go --draft`) those features are
  saved suppressed, so iterating on the rest rebuilds in seconds.

Sketch coords: XY plane -> world (x, y); XZ plane -> world (x, z), so a
revolve about sketch [0,1] spins around world Z. Profiles are found from
shared endpoints; no constraints are needed. Arcs run CCW start -> end.
"""
import json, math, os, uuid

L = lambda a, b: {"Line": {"start": [float(a[0]), float(a[1])], "end": [float(b[0]), float(b[1])]}}
A = lambda c, s, e: {"Arc": {"center": [float(c[0]), float(c[1])], "start": [float(s[0]), float(s[1])], "end": [float(e[0]), float(e[1])]}}
C = lambda c, r: {"Circle": {"center": [float(c[0]), float(c[1])], "radius": float(r)}}

def rect(x0, y0, x1, y1):
    q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return [L(q[i], q[(i + 1) % 4]) for i in range(4)]

_NS = uuid.UUID("6b1f6d2e-6c1a-4b8e-9a77-0d3c5ad1c0de")
DRAFT = os.environ.get("PCAD_DRAFT") == "1"


def rounded_rect(w, d, r, cx=0.0, cy=0.0):
    """Closed rounded rectangle (4 lines + 4 CCW arcs), centered."""
    x, y = w / 2, d / 2
    if r <= 0:
        return rect(cx - x, cy - y, cx + x, cy + y)
    P = lambda a, b: (cx + a, cy + b)
    return [L(P(-x + r, -y), P(x - r, -y)), A(P(x - r, -y + r), P(x - r, -y), P(x, -y + r)),
            L(P(x, -y + r), P(x, y - r)),   A(P(x - r, y - r), P(x, y - r), P(x - r, y)),
            L(P(x - r, y), P(-x + r, y)),   A(P(-x + r, y - r), P(-x + r, y), P(-x, y - r)),
            L(P(-x, y - r), P(-x, -y + r)), A(P(-x + r, -y + r), P(-x, -y + r), P(-x + r, -y))]


def rounded_rect_perimeter(w, d, r):
    """Edge length of a rounded rectangle: the `measure` for a fillet on it."""
    return 2 * (w - 2 * r) + 2 * (d - 2 * r) + 2 * math.pi * r


def draft_path(path):
    b, e = os.path.splitext(path)
    return path if b.endswith(".draft") else b + ".draft" + e


FORMAT_VERSION = 12  # PART_FORMAT_LATEST in Plasma CAD 0.2.6
MATERIALS = ("Steel", "StainlessSteel", "Aluminum", "Aluminum6061", "Brass", "Copper", "Titanium",
             "Abs", "Pla", "Nylon", "Oak")  # anything else crashes Plasma CAD on open


def slot(x0, y0, x1, y1, w):
    """Stadium slot (full round ends) from centre (x0,y0) to (x1,y1), width w."""
    L_, r = math.hypot(x1 - x0, y1 - y0), w / 2
    if L_ < 1e-9:
        return [C((x0, y0), r)]
    ux, uy = (x1 - x0) / L_, (y1 - y0) / L_; nx, ny = -uy, ux
    a0, a1 = (x0 + nx * r, y0 + ny * r), (x0 - nx * r, y0 - ny * r)
    b0, b1 = (x1 + nx * r, y1 + ny * r), (x1 - nx * r, y1 - ny * r)
    return [L(a1, b1), A((x1, y1), b1, b0), L(b0, a0), A((x0, y0), a0, a1)]


def polar(n, radius, start_deg=0.0, cx=0.0, cy=0.0):
    """n points evenly on a circle (bolt circles, hole rings)."""
    return [(cx + radius * math.cos(math.radians(start_deg + 360 * i / n)),
             cy + radius * math.sin(math.radians(start_deg + 360 * i / n))) for i in range(n)]


def hex_grid(pitch, inside_r, cx=0.0, cy=0.0):
    """Centres of a hexagonal grid clipped to a circle of radius inside_r."""
    pts, row, dy = [], 0, pitch * math.sqrt(3) / 2
    n = int(inside_r / dy) + 1
    for j in range(-n, n + 1):
        off = (pitch / 2) if j % 2 else 0.0
        for i in range(-n - 1, n + 2):
            x, y = i * pitch + off, j * dy
            if math.hypot(x, y) <= inside_r:
                pts.append((cx + x, cy + y))
    return pts


def rot_rect(cx, cy, w, h, deg):
    """Rectangle w x h centred at (cx,cy), rotated deg."""
    c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    q = [(cx + x * c - y * s_, cy + x * s_ + y * c) for x, y in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2))]
    return [L(q[i], q[(i + 1) % 4]) for i in range(4)]


def polyline(pts, closed=True):
    """Lines through points (closed by default)."""
    n = len(pts) if closed else len(pts) - 1
    return [L(pts[i], pts[(i + 1) % len(pts)]) for i in range(n)]


class PartError(Exception):
    pass

class Part:
    XY = {"Reference": "XY"}
    XZ = {"Reference": "XZ"}
    YZ = {"Reference": "YZ"}

    @staticmethod
    def offset_xy(d):
        """Plane z = d (normal +Z). Sketch (a,b) -> world (a, b, d)."""
        return {"Offset": {"base": {"Reference": "XY"}, "distance": float(d)}}

    @staticmethod
    def offset_xz(d):
        """XZ normal is -Y, so offset d puts the plane at y = -d. Sketch (a,b) -> world (a, -d, b)."""
        return {"Offset": {"base": {"Reference": "XZ"}, "distance": float(d)}}

    @staticmethod
    def offset_yz(d):
        """YZ normal is +X: plane x = d. Sketch (a,b) -> world (d, a, b)."""
        return {"Offset": {"base": {"Reference": "YZ"}, "distance": float(d)}}

    def __init__(self, name, description="", material="Steel"):
        self._name = name
        self._used = {}
        self._heavy = set()
        self.open_sketches = set()
        self.doc = {
            "meta": {"name": name, "description": description}, "units": "Millimeters",
            "custom_properties": {}, "revision_table": [], "material": material,
            "custom_materials": [], "assigned_custom_material": None, "parameters": {},
            "sketches": {}, "sketches_3d": {}, "reference_meshes": {}, "features": [],
            "body_names": {}, "body_visibility": {}, "datum_visibility": {}, "body_appearances": {},
            "body_materials": {}, "body_appearance_overrides": [], "sheet_bodies": [],
            "surface_bodies": [], "curve_bodies": [], "sheet_params": None, "gauge_table": [],
            "bend_allowance_table": [], "bend_deduction_table": [], "bends": [],
            "configurations": {}, "active_config": None, "rollback_index": None,
            "named_views": {}, "globals": {}, "dimension_equations": {}}

    def _id(self, *key):
        """Stable id: same part + same key -> same uuid every run."""
        k = "|".join(map(str, (self._name,) + key))
        n = self._used.get(k, 0); self._used[k] = n + 1
        return str(uuid.uuid5(_NS, f"{k}|{n}"))

    def sketch(self, name, plane, geos, open_ok=False):
        """open_ok=True: an open chain on purpose (sheet-metal base flange, bend/jog/weldment line)."""
        if not geos:
            raise PartError(f"sketch {name!r} is empty")
        o = self._id("sketch-origin", name)
        ents = {o: {"geo": {"Point": {"pos": [0.0, 0.0]}}, "construction": True, "fixed": True}}
        for i, g in enumerate(geos):
            ents[self._id("ent", name, i)] = {"geo": g, "construction": False, "fixed": False}
        sid = self._id("sketch", name)
        self.doc["sketches"][sid] = {"name": name, "plane": plane, "visible": False, "sketch": {
            "entities": ents, "constraints": {}, "dimension_drivers": {}, "origin": o,
            "revolve_axis": None, "driven": []}}
        if open_ok:
            self.open_sketches.add(sid)
        return sid

    def feature(self, name, d, heavy=False):
        fid = self._id("feature", name)
        self.doc["features"].append({"id": fid, "name": name, "def": d, "suppressed": bool(heavy and DRAFT)})
        if heavy:
            self._heavy.add(fid)
        return fid

    def _ext(self, sk, dist, reverse):
        return {"sketch": sk, "distance": float(dist), "reverse": reverse, "selected_contours": None,
                "start": "SketchPlane", "end": "Blind", "direction_2": False, "distance_2": 10.0, "end_2": "Blind"}

    def extrude(self, sk, dist, name="Boss-Extrude", reverse=False, new_body=False, heavy=False, symmetric=False):
        """symmetric=True: dist is the TOTAL thickness, centred on the sketch plane."""
        d = self._ext(sk, dist, reverse); d.update(symmetric=bool(symmetric), merge_result=not new_body)
        return self.feature(name, {"ExtrudeBoss": d}, heavy)

    def cut(self, sk, dist, name="Cut-Extrude", reverse=True, through_all=False, heavy=False):
        d = self._ext(sk, dist, reverse); d["through_all"] = through_all
        return self.feature(name, {"ExtrudeCut": d}, heavy)

    def revolve(self, sk, name="Revolve", axis_origin=(0, 0), axis_dir=(0, 1), angle=2 * math.pi, cut=False):
        return self.feature(name, {"Revolve": {"sketch": sk, "axis_origin": list(map(float, axis_origin)),
            "axis_dir": list(map(float, axis_dir)), "angle": float(angle), "merge_result": True, "cut": cut}})

    def circular_pattern(self, feature, count, name="CirPattern", axis_dir=(0, 0, 1)):
        # Slow: one boolean per copy. For many small cuts, draw them all in one sketch instead.
        return self.feature(name, {"CircularPattern": {"feature": feature, "axis_origin": [0.0, 0.0, 0.0],
            "axis_dir": list(map(float, axis_dir)), "count": int(count), "total_angle": 2 * math.pi,
            "axis_ref": None, "target_body": None}})

    def chamfer(self, owner, edges, distance, name="Chamfer", heavy=False):
        """Equal-distance chamfer, edges given like fillet()."""
        return self.feature(name, {"Chamfer": {"edges": self._edges(owner, edges), "distance": float(distance),
                                               "angle": None}}, heavy)

    @staticmethod
    def _edges(owner, edges):
        return [{"owning_feature": owner, "kind": "Edge",
                 "hint": {"point": [float(v) for v in pt], "direction": None, "measure": float(m), "index_at_creation": 0}}
                for pt, m in edges]

    def fillet(self, owner, edges, radius, name="Fillet", heavy=False):
        """Fillet edges written straight into the file (no UI, no preview wait).
        owner: id of the feature that CREATED the edge (e.g. the body extrude).
        edges: [(point_on_edge_xyz, edge_length_mm), ...]. Plasma CAD finds each edge
        by the owner + nearest point, and checks the length. Put fillets right after the
        body feature, before detail cuts: they rebuild fast there and the edge is simple."""
        return self.feature(name, {"Fillet": {"edges": self._edges(owner, edges), "radius": float(radius),
                                              "per_edge_radii": None, "end_radius": None}}, heavy)

    def appearance(self, body_feature, color, roughness=0.45):
        """Display color of the body started by `body_feature` (RGB 0..1)."""
        self.doc["body_appearances"][body_feature] = {"color": [float(c) for c in color], "roughness": float(roughness)}

    def check(self):
        """Return a list of problems (empty = fine). Cheap: catches what would
        otherwise only show up as a failed rebuild inside Plasma CAD."""
        errs = []
        d = self.doc
        m = d.get("material")
        if isinstance(m, str) and m not in MATERIALS:
            errs.append(f"material {m!r} is not valid (Plasma CAD crashes on open); use one of {MATERIALS}")
        revolved = {next(iter(f["def"].values())).get("sketch") for f in d["features"] if "Revolve" in f["def"]}
        names = [f["name"] for f in d["features"]]
        dup = {n for n in names if names.count(n) > 1}
        if dup:
            errs.append(f"duplicate feature names {sorted(dup)} (they also collide as ids)")
        fids = {f["id"] for f in d["features"]}
        key = lambda p: (round(p[0], 5), round(p[1], 5))
        for sid, sk in d["sketches"].items():
            ends = {}
            for e in sk["sketch"]["entities"].values():
                g = e["geo"]
                if e.get("construction"):
                    continue
                if "Line" in g:
                    a, b = g["Line"]["start"], g["Line"]["end"]
                    if math.dist(a, b) < 1e-6:
                        errs.append(f"sketch {sk['name']!r}: zero-length line at {a}")
                elif "Arc" in g:
                    c, a, b = g["Arc"]["center"], g["Arc"]["start"], g["Arc"]["end"]
                    if sid in revolved and (abs(a[0]) < 1e-6 or abs(b[0]) < 1e-6) and abs(c[0]) < 1e-6:
                        errs.append(f"sketch {sk['name']!r}: arc ends ON the revolve axis at {a if abs(a[0]) < 1e-6 else b}: "
                                    "rebuild works but STL export fails (degenerate triangle); end it on a small flat (x >= 0.5)")
                    if abs(math.dist(c, a) - math.dist(c, b)) > 1e-4:
                        errs.append(f"sketch {sk['name']!r}: arc start/end not on one circle (center {c})")
                else:
                    if "Circle" in g and g["Circle"]["radius"] <= 0:
                        errs.append(f"sketch {sk['name']!r}: circle radius <= 0")
                    continue
                for p in (a, b):
                    ends[key(p)] = ends.get(key(p), 0) + 1
            odd = [p for p, n in ends.items() if n % 2]
            if odd and sid not in self.open_sketches:
                errs.append(f"sketch {sk['name']!r}: profile not closed, loose ends at {odd[:4]}")
        for f in d["features"]:
            body = next(iter(f["def"].values()))
            if isinstance(body, dict):
                if "sketch" in body and body["sketch"] not in d["sketches"]:
                    errs.append(f"{f['name']}: sketch missing")
                for e in body.get("edges") or []:
                    if e["owning_feature"] not in fids:
                        errs.append(f"{f['name']}: edge owner feature missing")
                if "feature" in body and body["feature"] not in fids:
                    errs.append(f"{f['name']}: patterned feature missing")
        for k in d["body_appearances"]:
            if k not in fids:
                errs.append("appearance on a missing body feature")
        return errs

    def save(self, path):
        errs = self.check()
        if errs:
            raise PartError("part not saved, fix these first:\n  " + "\n  ".join(errs))
        if DRAFT:
            # never overwrite the real part with a draft: write <name>.draft.cadpart beside it
            path = draft_path(path)
            print(f"DRAFT: {len(self._heavy)} heavy feature(s) suppressed -> {os.path.basename(path)}")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"format_version": FORMAT_VERSION, "document": self.doc}, f, indent=2)
        return path
