#pragma once
#include <stdint.h>
#include <stddef.h>
#include <math.h>
#include <string.h>
#include "config.h"

// ============================================================================
// Pure C++17 Hardware-Independent Core Math & Tracking
// Shared verbatim between ESP32-S3 firmware and host C++ unit tests.
// ============================================================================

namespace SorterMath {

// ----------------------------------------------------------------------------
// 1. 6x6 = 36-Bin XY Coordinate Math
// ----------------------------------------------------------------------------
struct BinCoord {
    uint8_t bin;
    uint8_t col;
    uint8_t row;
    float x_mm;
    float y_mm;
    bool valid;
};

inline BinCoord computeBinCoord(uint8_t bin,
                                float homeOffsetX = Config::DEFAULT_HOME_X_MM,
                                float homeOffsetY = Config::DEFAULT_HOME_Y_MM) {
    BinCoord c{};
    c.bin = bin;
    if (bin >= Config::BIN_COUNT) {
        c.valid = false;
        return c;
    }
    c.col = static_cast<uint8_t>(bin % Config::BIN_COLS);
    c.row = static_cast<uint8_t>(bin / Config::BIN_COLS);
    c.x_mm = homeOffsetX + static_cast<float>(c.col) * Config::BIN_PITCH_MM;
    c.y_mm = homeOffsetY + static_cast<float>(c.row) * Config::BIN_PITCH_MM;
    c.valid = (c.x_mm >= 0.0f && c.x_mm <= Config::X_MAX_TRAVEL_MM &&
               c.y_mm >= 0.0f && c.y_mm <= Config::Y_MAX_TRAVEL_MM);
    return c;
}

// ----------------------------------------------------------------------------
// 2. 12-Pocket Bead Wheel Ring Buffer (3:00 measure -> 6:00 drop = 3 pockets)
// ----------------------------------------------------------------------------
class WheelRingBuffer {
public:
    static constexpr uint8_t POCKETS = Config::WHEEL_POCKETS;               // 12
    static constexpr uint8_t DROP_OFFSET = Config::MEASURE_TO_DROP_POCKETS; // 3
    static constexpr int8_t  EMPTY = -1;

    WheelRingBuffer() { reset(); }

    void reset() {
        for (uint8_t i = 0; i < POCKETS; ++i) {
            slots_[i] = EMPTY;
        }
        measureIdx_ = 0;
    }

    // Record the measured destination bin for the pocket currently at 3:00.
    void setAtMeasure(int8_t binId) {
        slots_[measureIdx_] = binId;
    }

    int8_t getAtMeasure() const {
        return slots_[measureIdx_];
    }

    // Peek which bin will arrive at 6:00 drop chute on the NEXT 1-pocket advance.
    // Right now that bead sits at 5:00 (2 pockets ahead of 3:00 in travel direction).
    int8_t peekNextDrop() const {
        uint8_t idx = static_cast<uint8_t>((measureIdx_ + POCKETS - (DROP_OFFSET - 1)) % POCKETS);
        return slots_[idx];
    }

    // Advance the wheel clockwise by 1 pocket (30 deg).
    // Returns the binId of the bead that just arrived at 6:00 and dropped (or EMPTY).
    int8_t advanceOnePocket() {
        // The pocket that was at 5:00 moves to 6:00 and drops now.
        uint8_t dropIdx = static_cast<uint8_t>((measureIdx_ + POCKETS - (DROP_OFFSET - 1)) % POCKETS);
        int8_t dropped = slots_[dropIdx];
        slots_[dropIdx] = EMPTY;

        // Next pocket moves into 3:00 measurement station.
        measureIdx_ = static_cast<uint8_t>((measureIdx_ + 1) % POCKETS);
        // Clear any stale tag on the newly arriving pocket before measurement.
        slots_[measureIdx_] = EMPTY;
        return dropped;
    }

    // Count how many measured beads are currently in transit between 3:00 and 6:00.
    uint8_t inFlightCount() const {
        uint8_t n = 0;
        for (uint8_t offset = 0; offset < DROP_OFFSET; ++offset) {
            uint8_t idx = static_cast<uint8_t>((measureIdx_ + POCKETS - offset) % POCKETS);
            if (slots_[idx] != EMPTY) {
                ++n;
            }
        }
        return n;
    }

    int8_t slotAtOffset(uint8_t pocketsAheadOfMeasure) const {
        uint8_t idx = static_cast<uint8_t>((measureIdx_ + POCKETS - (pocketsAheadOfMeasure % POCKETS)) % POCKETS);
        return slots_[idx];
    }

private:
    int8_t slots_[POCKETS];
    uint8_t measureIdx_ = 0;
};

// Exact Bresenham/fractional step accumulator for 3200 / 12 = 266.6667 steps/pocket.
// Guarantees ZERO cumulative angular drift over arbitrary revolutions.
class WheelStepAccumulator {
public:
    explicit WheelStepAccumulator(uint32_t stepsPerRev = Config::WHEEL_STEPS_PER_REV,
                                  uint8_t pockets = Config::WHEEL_POCKETS)
        : stepsPerRev_(stepsPerRev), pockets_(pockets), rem_(0) {}

    void reset() { rem_ = 0; }

    uint32_t nextPocketSteps() {
        uint32_t total = stepsPerRev_ + rem_;
        uint32_t steps = total / pockets_;
        rem_ = total % pockets_;
        return steps;
    }

private:
    uint32_t stepsPerRev_;
    uint8_t  pockets_;
    uint32_t rem_;
};

// ----------------------------------------------------------------------------
// 3. 256-Point Sinusoidal SPWM LUT (True Bipolar Zero-DC-Bias H-Bridge)
// ----------------------------------------------------------------------------
struct SpwmLut {
    static constexpr size_t SIZE = 256;
    static constexpr int16_t SCALE = 1000;
    int16_t table[SIZE];

    SpwmLut() {
        constexpr double kTwoPi = 6.28318530717958647692;
        // Generate first half [0..127] and mirror-negate into [128..255]
        // so exact half-wave symmetry guarantees DC sum == 0 identically.
        for (size_t i = 0; i < SIZE / 2; ++i) {
            double angle = (kTwoPi * static_cast<double>(i)) / static_cast<double>(SIZE);
            int16_t val = static_cast<int16_t>(lround(sin(angle) * static_cast<double>(SCALE)));
            table[i] = val;
            table[i + SIZE / 2] = static_cast<int16_t>(-val);
        }
    }

    int32_t sum() const {
        int32_t s = 0;
        for (size_t i = 0; i < SIZE; ++i) s += table[i];
        return s;
    }
};

struct HBridgeDuty {
    uint16_t in1;
    uint16_t in2;
};

// Map signed LUT sample [-1000..+1000] and amplitude [0..1.0] to DRV8870 IN1/IN2 PWM duties.
// Slow-decay / brake mode (not coast/fast decay):
//   positive half: IN1 = 1, IN2 PWM with duty (1-d)  — IN2 low = drive, high = brake
//   negative half: IN2 = 1, IN1 PWM with duty (1-d)
//   zero amplitude / zero sample: both high = brake
// Fast decay (IN1=IN2=0 in off-time) gave ~34 % lower RMS current, extra diode heat,
// and pumped energy back onto +24 V toward SMBJ28A.
inline HBridgeDuty mapBipolarDuty(int16_t lutSample, float ampFrac, uint16_t maxDuty) {
    if (ampFrac <= 0.0f || lutSample == 0) {
        return {maxDuty, maxDuty};
    }
    if (ampFrac > 1.0f) ampFrac = 1.0f;
    float mag = (fabsf(static_cast<float>(lutSample)) / static_cast<float>(SpwmLut::SCALE)) * ampFrac;
    uint16_t duty = static_cast<uint16_t>(lroundf(mag * static_cast<float>(maxDuty)));
    if (duty > maxDuty) duty = maxDuty;
    uint16_t brakeDuty = static_cast<uint16_t>(maxDuty - duty); // PWM (1-d)
    if (lutSample > 0) {
        return {maxDuty, brakeDuty};
    }
    return {brakeDuty, maxDuty};
}

// ----------------------------------------------------------------------------
// 4. AS7341 8-Channel Visible Spectral Normalization & Classification
// ----------------------------------------------------------------------------
struct SpectralRaw {
    uint16_t ch[8];   // F1(415nm), F2(445), F3(480), F4(515), F5(555), F6(590), F7(630), F8(680)
    uint16_t clear;
    uint16_t nir;
};

struct ColorProfile {
    uint8_t bin;
    bool    valid;
    char    name[16];
    float   norm[8];  // CLEAR-scaled & L2-normalized 8-channel reflectance vector
};

struct MatchResult {
    uint8_t bin;
    bool    isUnknown;
    float   euclideanDist;
    float   cosineSim;
    char    matchedName[16];
};

// Normalize F1..F8 by CLEAR (if available) and L2-norm so slight LED/distance variations cancel out.
inline bool normalizeSpectrum(const SpectralRaw& raw, float outNorm[8]) {
    float tmp[8];
    float denom = (raw.clear > 0) ? static_cast<float>(raw.clear) : 1.0f;
    float sumSq = 0.0f;
    for (int i = 0; i < 8; ++i) {
        tmp[i] = static_cast<float>(raw.ch[i]) / denom;
        sumSq += tmp[i] * tmp[i];
    }
    if (sumSq <= 1e-12f) {
        for (int i = 0; i < 8; ++i) outNorm[i] = 0.0f;
        return false;
    }
    float invL2 = 1.0f / sqrtf(sumSq);
    for (int i = 0; i < 8; ++i) {
        outNorm[i] = tmp[i] * invL2;
    }
    return true;
}

inline MatchResult classifySpectrum(const float sampleNorm[8],
                                    const ColorProfile* profiles,
                                    size_t profileCount,
                                    float maxEuclideanDist = Config::DEFAULT_MATCH_THRESHOLD,
                                    uint8_t unknownBin = Config::UNKNOWN_BIN) {
    MatchResult best{};
    best.bin = unknownBin;
    best.isUnknown = true;
    best.euclideanDist = 999.0f;
    best.cosineSim = -1.0f;
    strncpy(best.matchedName, "UNKNOWN", sizeof(best.matchedName) - 1);

    for (size_t p = 0; p < profileCount; ++p) {
        if (!profiles[p].valid) continue;
        float distSq = 0.0f;
        float dot = 0.0f;
        for (int i = 0; i < 8; ++i) {
            float d = sampleNorm[i] - profiles[p].norm[i];
            distSq += d * d;
            dot += sampleNorm[i] * profiles[p].norm[i];
        }
        float dist = sqrtf(distSq);
        if (dist < best.euclideanDist) {
            best.euclideanDist = dist;
            best.cosineSim = dot;
            best.bin = profiles[p].bin;
            strncpy(best.matchedName, profiles[p].name, sizeof(best.matchedName) - 1);
            best.matchedName[sizeof(best.matchedName) - 1] = '\0';
        }
    }

    if (best.euclideanDist <= maxEuclideanDist) {
        best.isUnknown = false;
    } else {
        best.bin = unknownBin;
        best.isUnknown = true;
        strncpy(best.matchedName, "UNKNOWN", sizeof(best.matchedName) - 1);
    }
    return best;
}

} // namespace SorterMath
