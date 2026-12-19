# SPICE Simulation Results (`ngspice` 44.2)

All circuits are located in `sim/` and verified with `ngspice -b`.

## 1. Bowl-Feeder Bipolar H-Bridge vs. Single MOSFET (`sim/coil_driver.cir`)

- **Load:** 24 V DC vibratory bowl-feeder electromagnet coil (`R = 10 Ω`, `L = 20 mH`, `τ = 2.0 ms`)
- **Drive:** `DRV8870DDAR` (`C86590`, 45 V / 3.6 A, `Rds(on) HS+LS = 565 mΩ`), 80 Hz sinusoidal SPWM (DDS, 10 kHz carrier, `m = 0.85`), `R_ISEN = 0.10 Ω` 1 W (`I_TRIP = 3.30 A @ VREF = 3.3 V`)
- **Baseline:** Single low-side MOSFET + `SS54` flyback diode at 80 Hz, 50% PWM

| Metric (steady-state, 25–50 ms) | DRV8870 Bipolar H-Bridge (SPWM) | Single MOSFET + Flyback |
|---|---|---|
| Coil current positive peak | **+1.291 A** | +2.296 A |
| Coil current negative peak | **-1.291 A** (active demagnetization) | +0.068 A (never reaches 0 A!) |
| Coil current RMS | **0.915 A** | — |
| Coil DC average current (flux bias) | **+1.3 µA (0.000 A)** | +1.180 A (heavy DC bias) |
| DRV8870 conduction loss | **0.473 W** (`Tj ≈ 45 °C` on 2-layer GND pour) | — |
| Shunt `R13` (`0.10 Ω 1W`) peak / avg power | **129.1 mV / 42.9 mW** (23× margin) | — |

**Conclusion:** Bipolar sinusoidal SPWM completely eliminates residual freewheeling current and DC magnetic saturation bias, reversing coil current symmetrically every half-cycle for smooth, continuous Hama Midi bead feeding (confirming Fraens Engineering's empirical findings).

## 2. Power Tree Thermal & Headroom (`sim/power_tree.cir`)

- **Worst-case load:** 420 mA on `+3V3` (ESP32-S3 Wi-Fi TX burst + logic) + 55 mA on `+5V` (sensor LEDs) = **480 mA** total on `+5V`
- `TPS5430DDAR` (24 V → 5 V, 3 A buck): `V_5V = 4.975 V`, `P_buck_loss = 0.326 W`, `Tj ≈ 38.0 °C`
- `AMS1117-3.3` (5 V → 3.3 V, 1 A LDO): `V_3V3 = 3.300 V`, dropout headroom = **+0.575 V** above 1.1 V dropout, `P_ldo = 0.728 W`, `Tj ≈ 65.1 °C`

## 3. Sensor-Board White LED Current Stability (`sim/sensor_leds.cir`)

- **Circuit:** 2× Cree `JB3030AWT` (5000K, >=90 CRI) + 2× `100 Ω` 0603 + `AO3400A` low-side switch from `+5V`
- `4.75 V (-5%)`: **21.18 mA / LED**
- `5.00 V (nom)`: **23.54 mA / LED** (**47.08 mA** total)
- `5.25 V (+5%)`: **25.92 mA / LED** (`P_R <= 67.2 mW` vs 100 mW 0603 rating; < ±2% drift on regulated TPS5430 5 V rail)
