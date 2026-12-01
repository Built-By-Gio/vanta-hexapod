# Credits

Leg, body, stiffener and battery-mount geometry: **ggldnl, Hexapod-Hardware**
https://github.com/ggldnl/Hexapod-Hardware. Licensed CERN-OHL-W-2.0 (https://ohwr.org/cern_ohl_w_v2.txt).

Unchanged from his repo: hexapod.urdf.

Modified for VANTA (the changes are in `3_CAD/source/build_v5.py`, `bracket_b_alu.py` and `body2.py`):
- **base:** honeycomb windows in the servo-pocket walls, 4 columns for the electronics plate, self-tap holes for the inner tabs and stiffener corners, logo pocket in the front.
- **top_stiffeners:** corner holes opened to clear the base columns.
- **bottom_stiffeners:** head counterbores, so M3×10 reaches.
- **battery_mount:** honeycomb floor.
- **femur:** honeycomb windows in the side rails, self-tap tab holes.
- **tibia:** counterbored clearance holes for the bracket A screws.
- **bracket_A → bracket_A_capped:** pin side lengthened 4.5mm, 623 bearing boss and axle, coxa (clearance) and femur/tibia (self-tap) variants.
- **bracket_B → bracket_B_alu:** for a 25T aluminium disc horn, used on every joint.

New (VANTA): servo caps, electronics plate, Pi deck, mech hull, leg armour, branding, software changes.

If you share this build, keep this notice and the source files with it, as the licence asks.
