import numpy as np, trimesh
from manifold3d import Manifold as M, Mesh, set_circular_segments

set_circular_segments(48)
SRC = '/root/.claude/uploads/f873892d-18ea-59ba-8c21-94cd140819e8/a5e723e8-VANTA_Top_Deck.stl'
OUT = '/tmp/claude-0/-home-claude/f873892d-18ea-59ba-8c21-94cd140819e8/scratchpad/deck4/'

deck_t = trimesh.load(SRC)
deck = M(Mesh(vert_properties=np.asarray(deck_t.vertices, np.float32), tri_verts=np.asarray(deck_t.faces, np.uint32)))

TOP = 59.7            # deck top
FRONT = 53.5          # front edge of the deck's tongue (|x| <= 14)
TILT = 10.0           # lens looks 10 deg up
WALL_T, WALL_W, WALL_H = 3.0, 42.0, 50.0
BOARD_Z0 = 69.0       # board bottom edge (and its back-side parts, once tilted) clear the BNO085 pocket (tops out at Z65.1)
STAND, HOLE, PILOT = 5.0, 32.6, 0.85
WIN = 26.0            # window for the lens; the M2 standoffs sit outside it


def box(x0, x1, y0, y1, z0, z1):
    return M.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl_y(x, y0, y1, z, r):
    return M.cylinder(y1 - y0, r).rotate([-90, 0, 0]).translate([x, y0, z])


# wall built upright with its front face on y=0 and its base on z=0, then tilted back about the base front edge
hw, base_hw = WALL_W / 2, 14.0
wall = M.extrude(__import__('manifold3d').CrossSection([[(-base_hw, 0), (base_hw, 0), (hw, hw - base_hw), (hw, WALL_H), (-hw, WALL_H), (-hw, hw - base_hw)]]), WALL_T)
wall = wall.rotate([90, 0, 0]).translate([0, 0, 0])            # extruded along +y -> now the profile is in XZ, thickness y 0..-3
wall = wall.translate([0, 0, 0])
bc = BOARD_Z0 - TOP + 37 / 2                                    # board centre height above the deck top
wall = wall - box(-WIN / 2, WIN / 2, -WALL_T - 1, 1, bc - WIN / 2, bc + WIN / 2)
for sx in (-1, 1):
    for sz in (-1, 1):
        x, z = sx * HOLE / 2, bc + sz * HOLE / 2
        wall = wall + cyl_y(x, -WALL_T - STAND, -WALL_T + 0.1, z, 2.6)
        wall = wall - cyl_y(x, -WALL_T - STAND - 1, 1, z, PILOT)
wall = wall.rotate([TILT, 0, 0])                               # top leans back (-y)
wall = wall.translate([0, FRONT, TOP])

# foot: fills under the board behind the wall so the wall is anchored to the deck shoulder, not just the thin tongue
foot = box(-14, 14, 44.0, FRONT - 0.5, TOP - 0.5, BOARD_Z0 - 4.0)
foot = foot - box(-9.5, 9.5, 44.0 - 1, FRONT, TOP - 1, BOARD_Z0)     # keep it light: two side legs
out = deck + wall + foot


def tm(m):
    g = m.to_mesh()
    return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=False)


res = tm(out)
print('bounds', res.bounds.round(1).tolist(), 'watertight', res.is_watertight, 'vol cm3', round(res.volume / 1000, 1))
res.export(OUT + 'VANTA_Top_Deck_cam_inplace.stl')

# board + its back side parts (5 mm) as a block, to check it clears the deck and the BNO pocket
brd = box(-18.5, 18.5, -WALL_T - STAND - 1.6 - 5, -WALL_T - STAND, bc - 18.5, bc + 18.5).rotate([TILT, 0, 0]).translate([0, FRONT, TOP])
print('board+parts overlap with deck:', round((brd ^ deck).volume(), 2), 'mm3')
print('board bounds', np.round(brd.bounding_box(), 1))
tm(brd).export(OUT + 'board_ghost.stl')
print('board+parts overlap with new part:', round((brd ^ (wall + foot)).volume(), 2), 'mm3')

# snap lugs for the hull: small tabs sticking out of the deck's sides; the hull's flex tabs hook under them
LUGS = [(-35.0), (16.8)]          # y where the deck edge is solid and the skirt below has room for the lug to pass
lugs = None
for y in LUGS:
    for sx in (-1, 1):
        l = box(min(sx * 29.0, sx * 36.2), max(sx * 29.0, sx * 36.2), y - 2.5, y + 2.5, TOP - 3.0, TOP)
        lugs = l if lugs is None else lugs + l
res2 = tm(out + lugs)
print('with lugs: bounds', res2.bounds.round(1).tolist(), 'watertight', res2.is_watertight)
res2.export(OUT + 'VANTA_Top_Deck_cam_inplace.stl')
