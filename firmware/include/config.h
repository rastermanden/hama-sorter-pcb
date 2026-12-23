#pragma once
#include <stdint.h>

namespace Config {

constexpr const char* FW_VERSION = "1.2.0";

// --- Module 3: 6x6 = 36-Bin XY Stage Kinematics (cad/params_m3.py) ---
constexpr uint8_t BIN_COLS          = 6;
constexpr uint8_t BIN_ROWS          = 6;
constexpr uint8_t BIN_COUNT         = BIN_COLS * BIN_ROWS; // 36
constexpr uint8_t UNKNOWN_BIN       = 35;                  // Default reject/unknown bin (#35)
constexpr float   BIN_PITCH_MM      = 32.0f;               // 6 x 32 mm = 192 mm grid (160 mm active span)
constexpr float   DEFAULT_HOME_X_MM = 4.0f;                // Default offset from X_END to bin col 0 center
constexpr float   DEFAULT_HOME_Y_MM = 4.0f;                // Default offset from Y_END to bin row 0 center
constexpr float   X_MAX_TRAVEL_MM   = 185.0f;              // Hard software travel limit
constexpr float   Y_MAX_TRAVEL_MM   = 175.0f;              // Hard software travel limit

// GT2 20T pulley (40 mm/rev), 200 full-steps/rev, 16x microstepping => 80.0 steps/mm
constexpr uint16_t MICROSTEPS       = 16;
constexpr float    XY_STEPS_PER_MM  = 80.0f;
constexpr float    XY_MAX_SPEED_MMS = 160.0f;              // mm/s
constexpr float    XY_HOME_SPEED_MMS= 40.0f;               // mm/s
constexpr float    XY_ACCEL_MMSS    = 1200.0f;             // mm/s^2

// --- Module 2: 12-Pocket Bead Wheel Kinematics (cad/params.py) ---
constexpr uint8_t  WHEEL_POCKETS            = 12;          // 30.0 deg per pocket
constexpr uint8_t  MEASURE_TO_DROP_POCKETS  = 3;           // 03:00 -> 06:00 = 90 deg = 3 pockets
constexpr uint32_t WHEEL_STEPS_PER_REV      = 200UL * MICROSTEPS; // 3200 steps/rev
constexpr uint16_t WHEEL_UNJAM_STEPS        = 133;         // ~15 deg reverse pulse
constexpr uint8_t  WHEEL_MAX_UNJAM_RETRIES  = 3;
constexpr uint32_t WHEEL_STEP_US            = 650;         // ~1538 steps/s (~0.17 s/pocket)

// --- TMC2209 Driver Defaults ---
constexpr float    TMC_R_SENSE       = 0.11f;              // Standard StepStick 0.11 Ohm sense resistors
constexpr uint16_t TMC_X_MA          = 800;
constexpr uint16_t TMC_Y_MA          = 800;
constexpr uint16_t TMC_FEED_MA       = 600;
constexpr float    TMC_HOLD_MULT     = 0.5f;
constexpr uint8_t  TMC_FEED_SGTHRS   = 60;                 // StallGuard4 threshold (0..255)
constexpr uint16_t TMC_FEED_SG_MIN   = 35;                 // SG_RESULT below this triggers auto-unjam

// --- Module 1: Bowl Feeder Bipolar SPWM (DRV8870DDAR) ---
constexpr uint32_t SPWM_CARRIER_HZ      = 20000;           // 20 kHz silent ultrasonic carrier
constexpr uint8_t  SPWM_PWM_BITS        = 10;              // 0..1023 duty
constexpr uint32_t SPWM_TICK_HZ         = 10000;           // 10 kHz DDS phase update timer
constexpr float    SPWM_MIN_FREQ_HZ     = 60.0f;
constexpr float    SPWM_MAX_FREQ_HZ     = 120.0f;
constexpr float    SPWM_DEFAULT_FREQ_HZ = 80.0f;
constexpr float    SPWM_MAX_AMP_PCT     = 90.0f;
constexpr float    SPWM_DEFAULT_AMP_PCT = 45.0f;
constexpr float    SPWM_THROTTLE_RATIO  = 0.35f;           // Reduce amplitude when chute has a bead waiting
constexpr uint32_t SPWM_SOFTSTART_MS    = 400;
constexpr float    SPWM_SHAKE_AMP_PCT   = 100.0f;          // Full-amplitude shake burst (bypasses 90 % cap)

// --- M1 exit-chute feed sensor (IR333-A + PT334-6C light barrier) ---
constexpr uint32_t FEED_MIN_BREAK_MS        = 3;           // Shorter glitches are ignored
constexpr uint32_t FEED_STARVE_TIMEOUT_MS   = 4000;        // No bead at M1 exit -> escalate
constexpr float    FEED_AMP_STEP_PCT        = 10.0f;       // Amplitude increment per escalation
constexpr float    FEED_AMP_CAP_PCT         = 85.0f;       // Escalation amplitude ceiling
constexpr float    FEED_SWEEP_MIN_HZ        = 60.0f;
constexpr float    FEED_SWEEP_MAX_HZ        = 120.0f;
constexpr float    FEED_SWEEP_STEP_HZ       = 5.0f;
constexpr uint32_t FEED_SWEEP_DWELL_MS      = 350;         // Measure bead rate at each sweep step
constexpr uint32_t FEED_POST_AMP_WAIT_MS    = 1500;        // Observe after amplitude bump before sweep
constexpr uint32_t FEED_SHAKE_MS            = 300;         // Shake burst duration
constexpr uint8_t  FEED_ESC_ROUNDS_MAX      = 2;           // Alarm after 2 full escalation rounds
constexpr float    FEED_RATE_HIGH_HZ        = 8.0f;        // Beads/s above this -> throttle feeder
constexpr uint32_t FEED_M2_BLOCK_MS         = 4000;        // Feed sees beads, wheel gate sees none
constexpr uint32_t FEED_SAMPLE_PERIOD_MS    = 1;
constexpr int32_t  FEED_ENTER_ABS           = 18;          // Min ADC-count attenuation to enter break
constexpr int32_t  FEED_EXIT_ABS            = 10;          // Hysteresis release threshold
constexpr float    FEED_ENTER_FRAC          = 0.045f;      // Transparent beads: small attenuation
constexpr float    FEED_EXIT_FRAC           = 0.022f;
constexpr float    FEED_BASELINE_ALPHA      = 0.0025f;     // Slow baseline tracker (dust / LED drift)
constexpr uint16_t FEED_BASELINE_WARMUP     = 40;          // Samples before detection is armed

// --- Sensor Board: AS7341 + Cree 5000K LEDs + ITR8307 ---
constexpr uint8_t  AS7341_I2C_ADDR         = 0x39;
constexpr uint32_t I2C_CLOCK_HZ            = 400000;
constexpr uint16_t LED_SETTLE_MS           = 15;
constexpr uint16_t BEAD_GATE_DEBOUNCE_MS   = 25;
constexpr uint16_t DROP_SETTLE_MS          = 110;          // Gravity drop time through Ø6.8 mm chute
constexpr float    DEFAULT_MATCH_THRESHOLD = 0.18f;        // Max Euclidean distance in unit-normalized 8D space
constexpr uint16_t MIN_CLEAR_COUNTS        = 150;          // Below this => pocket is empty (dark chamber)

// --- Built-in Wi-Fi Webserver & mDNS ---
constexpr const char* WIFI_AP_SSID      = "HamaSorter";
constexpr const char* WIFI_AP_PASS      = "hamasorter";
constexpr const char* WIFI_MDNS_HOST    = "hamasorter";
constexpr uint32_t    WIFI_STA_TIMEOUT_MS = 8000;

} // namespace Config
