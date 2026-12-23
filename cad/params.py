"""
Master parametric dimensions and shared global coordinate system for
Hama Midi (5 mm) Bead Color Sorter — Style B (Compact Lab Style)
Modules 1 (Hybrid Bowl Feeder) & 2 (Anti-Jam Dark-Chamber Color Module).

Global Coordinate System (all units mm):
  Z = 0.0  : Tabletop / bottom of TPU vibration-isolation feet
  Module 1 : Bowl centered at (X=0.0, Y=0.0)
             Spiral climbs CCW ending at theta = -90 deg (X=0.0, Y=-R_TRACK)
             Exit tangent chute runs strictly along +X at Y = M2_Y (-84.9 mm)
  Module 2 : Bead wheel axis parallel to Y, centered at (M2_X, M2_Y, M2_Z_WHEEL)
             Wheel rotates clockwise in X-Z plane:
               12:00 (+Z) = Inlet from M1 exit chute
               01:00      = Soft TPU 95A anti-jam wiper lip
               02:40      = ITR8307 IR bead-presence gate (U3)
               03:00 (+X) = AS7341 spectral sensor (U1) + 2x Cree 5000K LEDs (D1, D2)
               06:00 (-Z) = Vertical gravity drop chute to Module 3 XY bin matrix
               09:00 (-X) = WHEEL_HOME endstop mount
"""
import math

# --- Hama Midi Bead ---
BEAD_OD = 5.0
BEAD_LEN = 5.0
BEAD_ID = 2.5

# --- Printer & Fastener Clearances (Bambu Lab P1S, 0.4 mm nozzle) ---
M3_CLEAR = 3.4
M3_INSERT_D = 4.2
M3_INSERT_DEPTH = 5.5
M25_CLEAR = 2.8
M25_INSERT_D = 3.5
M25_INSERT_DEPTH = 4.5
M6_CLEAR = 6.5
MIN_WALL = 2.0

# --- Module 1: Hybrid Bowl Feeder (centered at X=0, Y=0) ---
M1_X = 0.0
M1_Y = 0.0

# Rubber feet (4x TPU 95A)
M1_FOOT_OD = 18.0
M1_FOOT_H = 6.0
M1_FOOT_RECESS = 3.0       # recessed 3 mm into base bottom -> base starts at Z = 3.0
M1_FOOT_R = 76.0
M1_FOOT_ANGLES = [45.0, 135.0, 225.0, 315.0]

# Castable base shell
M1_BASE_Z0 = M1_FOOT_H - M1_FOOT_RECESS   # 3.0 mm
M1_BASE_H = 48.0                          # top deck at Z = 51.0 mm
M1_BASE_Z1 = M1_BASE_Z0 + M1_BASE_H       # 51.0 mm
M1_BASE_OD = 190.0
M1_BASE_R = M1_BASE_OD / 2.0              # 95.0 mm
M1_BASE_CAVITY_R = 64.0                   # hollow castable concrete/plaster + steel scrap fill

# Pot electromagnet (24V, fits Ø40x20 via adapter OR Ø50x22 directly)
M1_MAG_POCKET_D = 52.0
M1_MAG_STD_D = 40.0
M1_MAG_STD_H = 20.0
M1_MAG_TOP_Z = 65.0                       # top pole face of pot electromagnet (protrudes cleanly on center pedestal)

# Steel armature disc bolted under bowl center
M1_AIR_GAP = 1.50                         # Fraens adjustable 1.0-1.5 mm air gap
M1_ARMATURE_D = 45.0
M1_ARMATURE_T = 3.0
M1_ARMATURE_Z0 = M1_MAG_TOP_Z + M1_AIR_GAP            # 66.5 mm
M1_ARMATURE_Z1 = M1_ARMATURE_Z0 + M1_ARMATURE_T       # 69.5 mm

# 3x Angled flexure legs at 120 deg
M1_LEG_ANGLES = [30.0, 150.0, 270.0]
M1_LEG_R = 78.0
M1_LEG_TILT_DEG = 22.0
M1_LEG_THICK = 2.2
M1_LEG_WIDTH = 16.0

# Compact Hama Midi Spiral Bowl
M1_BOWL_Z0 = 71.0                         # underside of bowl
M1_BOWL_H = 60.0                          # top rim at Z = 131.0 mm
M1_BOWL_Z1 = M1_BOWL_Z0 + M1_BOWL_H       # 131.0 mm
M1_BOWL_OD = 185.0
M1_BOWL_R = M1_BOWL_OD / 2.0              # 92.5 mm
M1_BOWL_WALL = 4.5
M1_BOWL_INNER_R = M1_BOWL_R - M1_BOWL_WALL  # 88.0 mm

# Helical ramp (6.2 mm track width, 8 deg inward tilt, 1.25 turns CCW ending at -90 deg)
M1_TRACK_W = 6.2
M1_TRACK_R_OUT = M1_BOWL_INNER_R          # 88.0 mm
M1_TRACK_R_IN = M1_TRACK_R_OUT - M1_TRACK_W  # 81.8 mm
M1_TRACK_R_MID = 0.5 * (M1_TRACK_R_OUT + M1_TRACK_R_IN)  # 84.9 mm
M1_SPIRAL_Z_START = 77.0
M1_SPIRAL_Z_END = 122.0                   # deltaZ = 45.0 mm over 1.25 turns -> ~3.9 deg climb angle
M1_SPIRAL_TURNS = 1.25

# Exit tangent chute (runs along +X at Y = -M1_TRACK_R_MID = -84.9 mm)
M1_CHUTE_Y = -M1_TRACK_R_MID              # -84.9 mm
M1_CHUTE_X_START = 0.0
M1_CHUTE_X_KNEE = 26.0                    # short horizontal tangent transition
M1_CHUTE_X_END = 122.5                    # ends 1.5 mm before Module 2 inlet (vibration isolation!)
M1_CHUTE_Z_START = M1_SPIRAL_Z_END        # 122.0 mm (track floor)
M1_CHUTE_Z_END = 104.0                    # ~9.6 deg downward gravity slope (smooth, no bouncing)
M1_CHUTE_INNER_W = 6.0
M1_CHUTE_WALL = 2.5

# M1 exit-chute IR light barrier (IR333-A + PT334-6C, 5 mm THT)
# Sensor sits on the straight ~9.6 deg gravity section between knee and chute end.
M1_SENSOR_X = 60.0                        # between M1_CHUTE_X_KNEE 26 and M1_CHUTE_X_END 122.5
M1_SENSOR_Z_OFF = 2.5                     # above chute floor = Hama Midi bead centre
M1_SENSOR_APERTURE = 1.5                  # optical aperture through each inner wall (flush, no protrusion)
M1_SENSOR_LED_D = 5.0                     # 5 mm THT housing
M1_SENSOR_POCKET_D = 5.1                  # 0.1 mm slip fit for the 5 mm housings
M1_SENSOR_POCKET_DEPTH = 6.0              # pocket depth from outer boss face
M1_SENSOR_BOSS_D = 10.0                   # outer boss so 6 mm pocket leaves a flush inner wall
M1_SENSOR_INNER_WALL = 1.2                # remaining wall between pocket floor and bead path
M1_SENSOR_WIRE_W = 3.2                    # underside wire channel width
M1_SENSOR_WIRE_D = 1.8                    # underside wire channel depth

# Vibration isolation air gap between M1 chute and M2 inlet funnel
M1_M2_ISO_GAP = 1.50

# --- Module 2: Anti-Jam Dark-Chamber Color Module & Bead Wheel ---
M2_Y = M1_CHUTE_Y                         # -84.9 mm (exact 0.00 mm Y alignment with M1 exit chute)
M2_X = 172.0                              # wheel center X
M2_Z_WHEEL = 56.0                         # wheel center Z (drop chute exits at Z = 0.0)

# Bead Wheel
M2_WHEEL_OD = 76.0
M2_WHEEL_R = M2_WHEEL_OD / 2.0            # 38.0 mm
M2_WHEEL_THICK = 6.2                      # Y from M2_Y - 3.1 to M2_Y + 3.1
M2_WHEEL_POCKETS = 12                     # 30 deg pitch
M2_POCKET_W = 5.8                         # 5.0 mm bead + 0.8 mm clearance
M2_POCKET_DEPTH = 6.0                     # bead center at R = 34.5 mm (recessed 1.0 mm inside rim)
M2_BEAD_ORBIT_R = 34.5                    # bead center radius in wheel

# Inlet funnel start (mated to M1 exit chute across 1.50 mm vibration-isolation gap)
M2_INLET_X = M1_CHUTE_X_END + M1_M2_ISO_GAP   # 124.0 mm
M2_INLET_Z = M1_CHUTE_Z_END - 0.5             # 103.5 mm (0.5 mm step-down prevents snagging)

# Vertical drop chute at 6 o'clock (for Module 3 XY bin frame)
M2_DROP_X = M2_X                          # 172.0 mm
M2_DROP_Y = M2_Y                          # -84.9 mm
M2_DROP_Z_EXIT = 0.0                      # flush bottom exit (sits on Module 3 bridge)
M2_DROP_BORE_D = 6.8                      # 5.0 mm bead + 1.8 mm clearance

# Exact Sensor Board (sensor-board/hama_sensor_board.kicad_pcb)
# Origin (0, 0) at bottom-left; size 36.0 x 26.0 mm, thickness 1.6 mm
SENSOR_PCB_W = 36.0
SENSOR_PCB_H = 26.0
SENSOR_PCB_T = 1.6
SENSOR_PCB_HOLES = [(3.0, 3.0), (33.0, 3.0), (3.0, 23.0), (33.0, 23.0)]  # M2.5 (30 x 20 mm pitch)
SENSOR_U1_XY = (18.0, 15.5)               # AS7341-DLGM
SENSOR_D1_XY = (10.0, 15.5)               # Cree 5000K CRI90 LED left
SENSOR_D2_XY = (26.0, 15.5)               # Cree 5000K CRI90 LED right
SENSOR_U3_XY = (18.0, 22.0)               # ITR8307/TR8 IR bead-presence gate
SENSOR_J1_X_RANGE = (8.0, 28.0)           # 7-pin JST-XH connector span
SENSOR_J1_Y_CENTER = 4.8

# Sensor board placement in global coordinates (mounted vertically at 3 o'clock facing -X):
#   pcb_x -> global Y : y = M2_Y + (pcb_x - 18.0)
#   pcb_y -> global Z : z = M2_Z_WHEEL + (pcb_y - 15.5)
#   F.Cu face at X = M2_SENSOR_PCB_X (facing -X toward bead outer sidewall at M2_X + M2_BEAD_ORBIT_R + 2.5)
M2_BEAD_OUTER_X = M2_X + M2_BEAD_ORBIT_R + BEAD_OD / 2.0   # 172.0 + 34.5 + 2.5 = 209.0 mm
M2_OPTICAL_WD = 7.0                                         # 7.0 mm optical working distance (sweet spot 6-8 mm)
M2_SENSOR_PCB_X = M2_BEAD_OUTER_X + M2_OPTICAL_WD           # 216.0 mm

# NEMA 17 Stepper Motor (mounted on -Y side of Module 2 housing)
NEMA17_SIZE = 42.3
NEMA17_LEN = 40.0
NEMA17_BOLT_PITCH = 31.0
NEMA17_PILOT_D = 22.5
NEMA17_SHAFT_D = 5.15
M2_NEMA_MOUNT_Y = M2_Y - 12.0             # motor mounting face Y = -96.9 mm

# Style B Smoked Acrylic Side Window (on +Y front face of Module 2 housing)
M2_ACRYLIC_T = 3.0
M2_ACRYLIC_Y0 = M2_Y + 5.5                # front housing face Y = -79.4 mm

# Main Controller PCB (main-controller/hama_main_controller.kicad_pcb)
MAIN_PCB_W = 108.0
MAIN_PCB_H = 70.0
MAIN_PCB_T = 1.6
MAIN_PCB_HOLES = [(4.0, 4.0), (104.0, 4.0), (4.0, 66.0), (104.0, 66.0)]  # M3 (100 x 62 mm pitch)
MAIN_TRAY_CX = M2_X                       # centered in X behind Module 2
MAIN_TRAY_CY = M2_Y - 96.0                # clear behind NEMA 17 (NEMA ends at M2_Y - 52.0 = -136.9; tray front at -142 mm)
MAIN_TRAY_Z0 = 0.0
MAIN_TRAY_PCB_Z = 8.0                     # 6.4 mm standoffs + 1.6 mm base floor

def sensor_pcb_to_global(px: float, py: float, dz_from_fcu: float = 0.0):
    """Map Sensor Board (px, py) mm to global (X, Y, Z)."""
    return (
        M2_SENSOR_PCB_X + dz_from_fcu,
        M2_Y + (px - SENSOR_U1_XY[0]),
        M2_Z_WHEEL + (py - SENSOR_U1_XY[1]),
    )
