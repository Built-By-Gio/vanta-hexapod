import numpy as np, trimesh
from manifold3d import Manifold as M, Mesh, CrossSection as CS, set_circular_segments

set_circular_segments(48)
D = '/mnt/user-data/uploads/Documents/Vanta Prototyping/'
OUT = '/tmp/claude-0/-home-claude/f873892d-18ea-59ba-8c21-94cd140819e8/scratchpad/deck4/'


def load(path):
    t = trimesh.load(path)
    t.merge_vertices()
    return M(Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))


def box(x0, x1, y0, y1, z0, z1):
    return M.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def oct_(hx, hy, c):
    return [(-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c)]


def prism(hx, hy, c, z0, z1):
    return CS([oct_(hx, hy, c)]).extrude(z1 - z0).translate([0, 0, z0])


old = load(D + 'deck_out/hull_TALL_slots_60.stl')
Z_CUT = 50.0          # keep the old hull below here: skirt, lip, screw bosses, battery notch, slot shapes
WALL = 2.0
OX, OY, OC = 39.5, 62.0, 10.0      # 1 mm wider each side than planned so the sides flex for the snap tabs
ROOF_IN = 112.0                    # tallest thing inside: camera wall top at Z108.9
ROOF_OUT = ROOF_IN + WALL
TOP_C = 8.0                        # 45 deg chamfer around the roof edge

lower = old ^ box(-60, 60, -70, 70, 0, Z_CUT)

# upper body: straight walls, then a 45 deg chamfer up to the flat roof
z_ch = ROOF_OUT - TOP_C
outer = prism(OX, OY, OC, Z_CUT - 1, z_ch) + \
    M.hull(prism(OX, OY, OC, z_ch - 0.01, z_ch) + prism(OX - TOP_C, OY - TOP_C, max(OC - TOP_C * 0.4, 2), ROOF_OUT - 0.01, ROOF_OUT))
inner = prism(OX - WALL, OY - WALL, OC - 0.8, Z_CUT - 2, z_ch) + \
    M.hull(prism(OX - WALL, OY - WALL, OC - 0.8, z_ch - 0.01, z_ch) + prism(OX - TOP_C - WALL * 0.6, OY - TOP_C - WALL * 0.6, max(OC - TOP_C * 0.4 - 0.8, 1.5), ROOF_IN - 0.01, ROOF_IN))
upper = outer - inner

hull = lower + upper
# leg braid slots, same tools that cut the hull you have now
hull = hull - load(D + 'deck_refs/wires/slot_tools.stl') - load(D + 'deck_refs/wires/corner_tools_60.stl')

cuts = []
# small lens hole: Ø15 inside opening out to Ø19 (lens barrel ~8 mm, so a few mm of wiggle room).
# Lens centre estimated from Waveshare's drawing (lens over the SD slot, ~9 mm below board centre with USB-C up):
# about (0, 55, 79.3) behind the wall, looking 10 deg up -> crosses the front wall at Z ~80.3.
LENS_Z = 80.3
cone = M.cylinder(12, 7.5, 9.5, 64).rotate([-90, 0, 0])           # along +y, widening outward
cuts.append(cone.rotate([10, 0, 0]).translate([0, OY - 7, LENS_Z - 0.9]))
cuts.append(box(-12, 12, -OY - 2, -OY + 6, 59, 74))                # ESP32 USB-C ports at the rear
for x, y in [(sx * 33.0, sy * 46.0) for sx in (-1, 1) for sy in (-1, 1)]:
    cuts.append(M.cylinder(30, 3.5).translate([x, y, ROOF_IN - 10]))   # screwdriver access to the hull screws
for sx in (-1, 1):
    for y in (-30, -15, 0, 15, 30):
        cuts.append(box(sx * OX - 4, sx * OX + 4, y - 1.5, y + 1.5, 90, 102))   # vents (the camera board gets warm)
hull = hull - sum(cuts[1:], cuts[0])

# snap tabs: a U-shaped cut frees a 9 mm wide tab in each side wall; a hook on its inside clicks under
# the deck's lug. Ramp underneath = it rides over the lug going on; 25 deg on top = a firm pull takes it off.
from manifold3d import CrossSection
IW = OX - WALL
hooks = []
for y in (-35.0, 16.8):
    for sx in (-1, 1):
        cut_u = (box(IW - 0.5, OX + 0.5, y - 5.5, y + 5.5, 50.5, 77) - box(IW - 1, OX + 1, y - 4.5, y + 4.5, 52.5, 80))
        hook = CrossSection([[(IW + 0.3, 52.5), (IW + 0.3, 57.2), (35.0, 56.0), (35.0, 55.2)]]).extrude(9.0).rotate([90, 0, 0]).translate([0, y + 4.5, 0])
        if sx < 0:
            cut_u = cut_u.mirror([1, 0, 0])
            hook = hook.mirror([1, 0, 0])
        hull = hull - cut_u + hook
        hooks.append(hook)
        # the old lower part's lip has to slide down past the deck's lug: give it a notch there
        notch = box(28.5, IW + 0.01, y - 3.6, y + 3.6, 40, Z_CUT + 0.5)
        hull = hull - (notch.mirror([1, 0, 0]) if sx < 0 else notch)


def tm(m):
    g = m.to_mesh()
    return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=False)


res = tm(hull)
print('hull bounds', res.bounds.round(1).tolist(), 'watertight', res.is_watertight, 'vol cm3', round(res.volume / 1000, 1))
print('height above the plate (Z24.2):', round(res.bounds[1][2] - 24.2, 1), 'mm   old hull:', 73.6)
res.export(OUT + 'VANTA_hull_v4_inplace.stl')

checks = {
    'top deck + camera wall': load(OUT + 'VANTA_Top_Deck_cam_inplace.stl'),
    'camera board + parts': load(OUT + 'board_ghost.stl'),
    'riser': load(D + 'deck_out/VANTA_Riser.stl'),
    'electronics plate': load(D + 'deck_refs/electronics_plate_inplace.stl'),
    'base': load(D + 'deck_refs/base.stl'),
}
for n, m in checks.items():
    print(f'overlap with {n}: {(hull ^ m).volume():.2f} mm3')
# what the old hull hit
print('old hull vs top deck + camera wall:', round((old ^ checks['top deck + camera wall']).volume(), 1), 'mm3')

# slide the hull down from 60 mm up: nothing but the hooks may touch the deck on the way (the hooks flex over the lugs)
deck = checks['top deck + camera wall']
body = hull - sum(hooks[1:], hooks[0]).translate([0, 0, 0])
worst = max(((body.translate([0, 0, dz]) ^ deck).volume(), dz) for dz in range(0, 61, 2))
print('install sweep, worst non-hook overlap:', round(worst[0], 2), 'mm3 at', worst[1], 'mm up')
for dz in range(0, 61, 2):
    ov = body.translate([0, 0, dz]) ^ deck
    if ov.volume() > 0.01:
        b = ov.bounding_box(); print(dz, round(ov.volume(), 2), np.round(b, 1))
