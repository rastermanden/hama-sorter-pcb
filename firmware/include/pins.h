#pragma once
#include <stdint.h>

// ============================================================================
// Hama Midi Bead Color Sorter v1 — Main Controller Carrier-PCB Pinout
// Verified 1:1 against:
//   - main-controller/hama_main_controller.kicad_sch (U1: ESP32-S3-WROOM-1-N16R8)
//   - sensor-board/build_schematic.py (J1 7-pin JST-XH)
// ============================================================================

namespace Pins {

// --- X-Axis TMC2209 StepStick (U4, UART addr 0: MS1=GND, MS2=GND) ---
constexpr uint8_t X_STEP        = 4;   // U1 Pin 4  (IO4)
constexpr uint8_t X_DIR         = 5;   // U1 Pin 5  (IO5)
constexpr uint8_t X_EN          = 6;   // U1 Pin 6  (IO6)  - Active LOW

// --- Y-Axis TMC2209 StepStick (U5, UART addr 1: MS1=+3V3, MS2=GND) ---
constexpr uint8_t Y_STEP        = 7;   // U1 Pin 7  (IO7)
constexpr uint8_t Y_DIR         = 15;  // U1 Pin 8  (IO15)
constexpr uint8_t Y_EN          = 16;  // U1 Pin 9  (IO16) - Active LOW

// --- FEED Bead-Wheel TMC2209 StepStick (U6, UART addr 2: MS1=GND, MS2=+3V3) ---
constexpr uint8_t FEED_STEP     = 17;  // U1 Pin 10 (IO17)
constexpr uint8_t FEED_DIR      = 18;  // U1 Pin 11 (IO18)
constexpr uint8_t FEED_EN       = 8;   // U1 Pin 12 (IO8)  - Active LOW

// --- Shared Single-Wire TMC2209 PDN_UART Bus (1k R10 between TX and RX) ---
constexpr uint8_t TMC_UART_TX   = 38;  // U1 Pin 31 (IO38)
constexpr uint8_t TMC_UART_RX   = 39;  // U1 Pin 32 (IO39) -> PDN_UART of U4/U5/U6

// --- 24 V Bowl Feeder Bipolar H-Bridge (U8: DRV8870DDAR, 0.10R shunt) ---
constexpr uint8_t COIL_IN1      = 13;  // U1 Pin 21 (IO13) -> U8 Pin 3 (IN1) + D9 yellow LED
constexpr uint8_t COIL_IN2      = 40;  // U1 Pin 33 (IO40) -> U8 Pin 2 (IN2)

// --- 7-Pin JST-XH Sensor Bus (J9 <-> sensor-board J1) ---
constexpr uint8_t I2C_SDA       = 9;   // U1 Pin 17 (IO9)  - 4.7k pull-up R18
constexpr uint8_t I2C_SCL       = 10;  // U1 Pin 18 (IO10) - 4.7k pull-up R19
constexpr uint8_t LED_EN        = 11;  // U1 Pin 19 (IO11) - Active HIGH -> Q1 AO3400A gate
constexpr uint8_t BEAD_GATE     = 12;  // U1 Pin 20 (IO12) - ITR8307 collector, 10k pull-up, Active LOW

// --- M1 exit-chute feed sensor (J10 4-pin JST-XH — next main-board revision) ---
// GPIO1 = ADC1_CH0 (analog, works with Wi-Fi). GPIO2 drives IR LED via 100R.
// Verified free: existing map uses 4-18, 21, 38-40, 47, 48. IO19/20 = USB. IO35-37 = PSRAM.
constexpr uint8_t FEED_GATE     = 1;   // GPIO1 / ADC1_CH0 - PT334-6C collector, 10k pull-up + 100nF (on next PCB)
constexpr uint8_t FEED_IR_EN    = 2;   // GPIO2 - IR333-A anode via 100R, Active HIGH

// --- Endstops (J6/J7/J8: 10k pull-up + 100nF debounce, Active LOW when triggered) ---
constexpr uint8_t X_END         = 14;  // U1 Pin 22 (IO14)
constexpr uint8_t Y_END         = 21;  // U1 Pin 23 (IO21)
constexpr uint8_t WHEEL_HOME    = 47;  // U1 Pin 24 (IO47)

// --- Onboard Status LED (D7 blue LED via 1k R9 to GND) ---
constexpr uint8_t STATUS_LED    = 48;  // U1 Pin 25 (IO48) - Active HIGH

// --- TMC2209 Hardware UART Addresses (MS1/MS2 straps) ---
constexpr uint8_t TMC_ADDR_X    = 0;   // MS1=0, MS2=0
constexpr uint8_t TMC_ADDR_Y    = 1;   // MS1=1, MS2=0
constexpr uint8_t TMC_ADDR_FEED = 2;   // MS1=0, MS2=1

// Note: IO35, IO36, IO37 are reserved for Octal PSRAM on ESP32-S3-WROOM-1-N16R8.
// Note: IO19 (USB_D-) and IO20 (USB_D+) are used for native USB-C CDC Serial.

} // namespace Pins
