"""
Parametric dimensions for Module 3 (Style B XY Moving 6x6 = 36-Bin Frame + Elevated M1/M2 Bridge)
for the Hama Midi (5 mm) Bead Color Sorter.

Imports shared M1/M2 coordinates from params.py and elevates M1+M2 by M3_DECK_Z_TOP
so Module 2's vertical drop tube sits directly above the exact center of the 6x6 bin stage.

Global Coordinate System (all units mm):
  Z = 0.0                : Tabletop (bottom of 3 mm MDF base plate)
  Z = M3_BASE_T (3.0)    : Top of MDF base plate
  Z = M3_DECK_Z_BOT (114): Underside of 3 mm smoked acrylic M1/M2 bridge deck
  Z = M3_DECK_Z_TOP (117): Top surface of bridge deck (M1+M2 Z=0 sits here!)
  (X_DROP, Y_DROP)       : (172.0, -84.9) mm — fixed drop-tube centerline from Module 2
"""
import params as P

# --- Fixed Drop-Tube Target (inherited from Module 2) ---
X_DROP = P.M2_DROP_X        # 172.0 mm
Y_DROP = P.M2_DROP_Y        # -84.9 mm
DROP_PASS_HOLE_D = 12.0     # clearance pass-through hole in 3 mm acrylic bridge deck

# --- 6x6 = 36 Removable Color Bins ---
BIN_COLS = 6
BIN_ROWS = 6
BIN_PITCH = 32.0            # 6 x 32 = 192 mm grid
BIN_OUTER_W = 30.5          # 30.5 x 30.5 mm outer footprint (0.3 mm per-side slip fit)
BIN_H = 36.0                # 36.0 mm tall
BIN_WALL = 1.4              # internal cavity ~27.7 x 27.7 x 34.0 mm (~26.1 cm^3, ~160 beads)
BIN_FLOOR_T = 2.0

# --- 6x6 Bin Carrier Tray (fits Bambu Lab P1S in 1 piece) ---
TRAY_W = 200.0              # 200.0 x 200.0 mm outer
TRAY_FLOOR_T = 3.0
TRAY_WALL_H = 10.0          # above tray floor -> total tray height 13.0 mm
TRAY_DIV_H = 7.0            # internal grid divider height above floor
TRAY_DIV_T = 1.2
TRAY_MOUNT_PITCH = 80.0     # 4x M3 mounting pattern to Y carriage block

# --- XY Travel Envelope ---
STROKE_ACTIVE = (BIN_COLS - 1) * BIN_PITCH   # 160.0 mm (5 x 32.0 mm)
STROKE_NOMINAL = 168.0                       # +/- 84.0 mm (4.0 mm endstop/overtravel margin per side)
HALF_STROKE_ACTIVE = STROKE_ACTIVE / 2.0     # 80.0 mm
HALF_STROKE_NOMINAL = STROKE_NOMINAL / 2.0   # 84.0 mm

# --- Vertical Stackup (Z from tabletop = 0.0) ---
M3_BASE_T = 3.0                              # 3 mm MDF base plate (Z = 0..3)
M3_X_ROD_Z = 22.0                            # Ø8 mm X-axis steel rods centerline
M3_Y_ROD_Z = 48.0                            # Ø8 mm Y-axis steel rods centerline
M3_TRAY_Z_BOT = 68.0                         # underside of 6x6 bin carrier tray
M3_BIN_Z_BOT = M3_TRAY_Z_BOT + TRAY_FLOOR_T  # 71.0 mm (bins sit on tray floor)
M3_BIN_Z_TOP = M3_BIN_Z_BOT + BIN_H          # 107.0 mm (top rim of all 36 bins)
M3_DROP_CLEARANCE = 7.0                      # 7.0 mm air gap between bin rim and bridge deck underside
M3_DECK_T = 3.0                              # 3 mm smoked acrylic bridge deck
M3_DECK_Z_BOT = M3_BIN_Z_TOP + M3_DROP_CLEARANCE   # 114.0 mm
M3_DECK_Z_TOP = M3_DECK_Z_BOT + M3_DECK_T          # 117.0 mm (M1+M2 sit here!)
M3_PILLAR_H = M3_DECK_Z_BOT - M3_BASE_T            # 111.0 mm

# --- Linear Motion Hardware (Ø8 mm hardened steel rods + LM8UU + GT2) ---
ROD_D = 8.0
ROD_FIT_D = 8.15            # snug press/clamp fit for Ø8 mm rod
LM8UU_OD = 15.2             # 15.0 mm nominal + 0.2 mm print clearance
LM8UU_LEN = 24.0

# X-axis stage (fixed to MDF base plate)
X_ROD_LEN = 320.0
X_ROD_X0 = X_DROP - X_ROD_LEN / 2.0          # 12.0 mm
X_ROD_X1 = X_DROP + X_ROD_LEN / 2.0          # 332.0 mm
X_ROD_SPACING = 140.0
X_ROD_Y0 = Y_DROP - X_ROD_SPACING / 2.0      # -154.9 mm
X_ROD_Y1 = Y_DROP + X_ROD_SPACING / 2.0      # -14.9 mm
X_BELT_Y = Y_DROP                            # belt runs down centerline between X rods

# Y-axis stage (rides on X carriage)
Y_ROD_LEN = 300.0
Y_ROD_Y0 = Y_DROP - Y_ROD_LEN / 2.0          # -234.9 mm
Y_ROD_Y1 = Y_DROP + Y_ROD_LEN / 2.0          # +65.1 mm
Y_ROD_SPACING = 80.0                         # +/- 40.0 mm around X_tray
Y_CARRIAGE_X_SPAN = 104.0
Y_CARRIAGE_Y_SPAN = 96.0
Y_LM8UU_SPACING = 64.0

# --- Laser-Cut Structural Plates (Atomstack A40 Max <= 800 x 400 mm) ---
# Base plate (3 mm MDF): 500 x 390 mm
BASE_X0 = -105.0
BASE_X1 = 395.0                              # width = 500.0 mm
BASE_Y0 = -275.0
BASE_Y1 = 115.0                              # depth = 390.0 mm

# Elevated M1/M2 Bridge Deck (3 mm smoked acrylic): 500 x 340 mm
DECK_X0 = -105.0
DECK_X1 = 395.0                              # width = 500.0 mm
DECK_Y0 = -235.0
DECK_Y1 = 105.0                              # depth = 340.0 mm

# 6x Bridge Pillars (identical 3D-printed part, 24 x 28 x 111 mm)
# Left-outer supports M1 heavy cast concrete base; Left-inner & Right flank the XY stage cleanly
PILLAR_W = 24.0
PILLAR_D = 28.0
PILLAR_POSITIONS = [
    (-90.0, -80.0),    # Left-outer rear (under M1 cast base)
    (-90.0,  80.0),    # Left-outer front (under M1 cast base)
    (-34.0, -218.0),   # Left-inner rear (10 mm clear of tray at -12 mm overtravel)
    (-34.0,  88.0),    # Left-inner front
    (378.0, -218.0),   # Right rear (10 mm clear of tray at +356 mm overtravel)
    (378.0,  88.0),    # Right front
]

# M2 Base Mounting Holes on Bridge Deck (matching M2 housing_body)
M2_BASE_HOLES = [
    (122.0, -100.9),
    (216.0, -100.9),
    (122.0,  -72.9),
    (216.0,  -72.9),
]

# M2 Controller Tray Mounting Holes on Bridge Deck
M2_TRAY_HOLES = [
    (124.0, -209.9),
    (220.0, -209.9),
    (124.0, -151.9),
    (220.0, -151.9),
]

# Endstop Microswitch mounting (standard 9.5 mm M2.5 pitch)
ENDSTOP_PITCH = 9.5


def tray_center_for_bin(col: int, row: int):
    """Return required (X_tray, Y_tray) so bin (col, row) sits directly under (X_DROP, Y_DROP)."""
    dx = (col - (BIN_COLS - 1) / 2.0) * BIN_PITCH
    dy = (row - (BIN_ROWS - 1) / 2.0) * BIN_PITCH
    return (X_DROP - dx, Y_DROP - dy)


def bin_center_in_global(col: int, row: int, x_tray: float, y_tray: float):
    """Return global (X, Y) of bin (col, row) when tray is at (x_tray, y_tray)."""
    dx = (col - (BIN_COLS - 1) / 2.0) * BIN_PITCH
    dy = (row - (BIN_ROWS - 1) / 2.0) * BIN_PITCH
    return (x_tray + dx, y_tray + dy)
