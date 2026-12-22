#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstring>
#include "sorter_math.h"

static int g_pass = 0;
static int g_fail = 0;

#define EXPECT_TRUE(cond, msg) do { \
    if (cond) { ++g_pass; } \
    else { ++g_fail; std::fprintf(stderr, "FAIL: %s (line %d)\n", msg, __LINE__); } \
} while (0)

#define EXPECT_NEAR(a, b, eps, msg) do { \
    if (std::fabs((a) - (b)) <= (eps)) { ++g_pass; } \
    else { ++g_fail; std::fprintf(stderr, "FAIL: %s: got %.6f, expected %.6f (line %d)\n", msg, (double)(a), (double)(b), __LINE__); } \
} while (0)

static void testBinCoordinates() {
    // All 36 bins: exact (X, Y) with home offset (4.0, 4.0) mm and 32.0 mm pitch
    for (uint8_t b = 0; b < 36; ++b) {
        auto c = SorterMath::computeBinCoord(b, 4.0f, 4.0f);
        uint8_t expectedCol = b % 6;
        uint8_t expectedRow = b / 6;
        EXPECT_TRUE(c.valid, "bin valid");
        EXPECT_TRUE(c.col == expectedCol && c.row == expectedRow, "col/row match");
        EXPECT_NEAR(c.x_mm, 4.0f + expectedCol * 32.0f, 1e-5, "bin X exact");
        EXPECT_NEAR(c.y_mm, 4.0f + expectedRow * 32.0f, 1e-5, "bin Y exact");
    }
    // Corner checks
    auto c0 = SorterMath::computeBinCoord(0, 4.0f, 4.0f);
    auto c35 = SorterMath::computeBinCoord(35, 4.0f, 4.0f);
    EXPECT_NEAR(c0.x_mm, 4.0f, 1e-5, "bin 0 X=4.0");
    EXPECT_NEAR(c0.y_mm, 4.0f, 1e-5, "bin 0 Y=4.0");
    EXPECT_NEAR(c35.x_mm, 164.0f, 1e-5, "bin 35 X=164.0");
    EXPECT_NEAR(c35.y_mm, 164.0f, 1e-5, "bin 35 Y=164.0");
    EXPECT_NEAR(c35.x_mm - c0.x_mm, 160.0f, 1e-5, "active X span = 160.0 mm");
    EXPECT_NEAR(c35.y_mm - c0.y_mm, 160.0f, 1e-5, "active Y span = 160.0 mm");

    // Out-of-range bin rejected
    auto bad = SorterMath::computeBinCoord(36, 4.0f, 4.0f);
    EXPECT_TRUE(!bad.valid, "bin 36 invalid");
    // Out-of-travel offset rejected
    auto overX = SorterMath::computeBinCoord(35, 30.0f, 4.0f); // 30 + 160 = 190 > 185
    EXPECT_TRUE(!overX.valid, "X > 185mm rejected");
}

static void testWheelRingBuffer() {
    SorterMath::WheelRingBuffer ring;
    EXPECT_TRUE(ring.inFlightCount() == 0, "empty initially");

    // Pipeline trace: Bead A (bin 7), Bead B (bin 12), Bead C (bin 3), Bead D (bin 29)
    // Cycle 0: measure A at 3:00
    ring.setAtMeasure(7);
    EXPECT_TRUE(ring.peekNextDrop() == SorterMath::WheelRingBuffer::EMPTY, "cycle 0: 5:00 empty");

    // Advance 1 (A -> 4:00), measure B at 3:00
    EXPECT_TRUE(ring.advanceOnePocket() == SorterMath::WheelRingBuffer::EMPTY, "adv 1 drops empty");
    ring.setAtMeasure(12);
    EXPECT_TRUE(ring.peekNextDrop() == SorterMath::WheelRingBuffer::EMPTY, "cycle 1: 5:00 empty");

    // Advance 2 (A -> 5:00, B -> 4:00), measure C at 3:00
    EXPECT_TRUE(ring.advanceOnePocket() == SorterMath::WheelRingBuffer::EMPTY, "adv 2 drops empty");
    ring.setAtMeasure(3);
    EXPECT_TRUE(ring.peekNextDrop() == 7, "cycle 2: A(7) is at 5:00 ready to drop!");

    // Advance 3 (A drops at 6:00! B -> 5:00, C -> 4:00), measure D at 3:00
    EXPECT_TRUE(ring.advanceOnePocket() == 7, "adv 3 drops A(7) at exact 3rd pocket!");
    ring.setAtMeasure(29);
    EXPECT_TRUE(ring.peekNextDrop() == 12, "cycle 3: B(12) ready to drop next");

    // Advance 4 -> B(12) drops
    EXPECT_TRUE(ring.advanceOnePocket() == 12, "adv 4 drops B(12)");
    // Advance 5 -> C(3) drops
    EXPECT_TRUE(ring.advanceOnePocket() == 3, "adv 5 drops C(3)");
    // Advance 6 -> D(29) drops
    EXPECT_TRUE(ring.advanceOnePocket() == 29, "adv 6 drops D(29)");
    // Advance 7 -> empty
    EXPECT_TRUE(ring.advanceOnePocket() == SorterMath::WheelRingBuffer::EMPTY, "adv 7 drops empty");
    EXPECT_TRUE(ring.inFlightCount() == 0, "pipeline flushed clean");

    // Verify zero cumulative angular drift over 100 full revolutions (1200 pockets)
    SorterMath::WheelStepAccumulator acc(3200, 12);
    uint32_t totalSteps = 0;
    for (int i = 0; i < 1200; ++i) {
        uint32_t s = acc.nextPocketSteps();
        EXPECT_TRUE(s == 266 || s == 267, "each pocket 266 or 267 steps");
        totalSteps += s;
    }
    EXPECT_TRUE(totalSteps == 320000, "100 revs == exact 320,000 steps (0 drift)");
}

static void testSpectralClassifier() {
    SorterMath::ColorProfile profiles[36]{};

    // Synthetic Hama Midi profiles: Red (bin 0), Blue (bin 1), Yellow (bin 2)
    SorterMath::SpectralRaw rawRed   = {{100, 110, 130, 150, 220, 600, 1800, 2200}, 5200, 300};
    SorterMath::SpectralRaw rawBlue  = {{1900, 2100, 1600, 700, 250, 120, 100, 90}, 6900, 200};
    SorterMath::SpectralRaw rawYel   = {{120, 150, 350, 1100, 1800, 1950, 1400, 600}, 7500, 250};

    profiles[0].bin = 0; profiles[0].valid = true; std::strcpy(profiles[0].name, "RED");
    SorterMath::normalizeSpectrum(rawRed, profiles[0].norm);

    profiles[1].bin = 1; profiles[1].valid = true; std::strcpy(profiles[1].name, "BLUE");
    SorterMath::normalizeSpectrum(rawBlue, profiles[1].norm);

    profiles[2].bin = 2; profiles[2].valid = true; std::strcpy(profiles[2].name, "YELLOW");
    SorterMath::normalizeSpectrum(rawYel, profiles[2].norm);

    // Brightness-invariant test: Red bead at 0.65x brightness still matches Bin 0 with ~0 distance!
    SorterMath::SpectralRaw dimRed = {{65, 72, 85, 98, 143, 390, 1170, 1430}, 3380, 195};
    float normDimRed[8]{};
    EXPECT_TRUE(SorterMath::normalizeSpectrum(dimRed, normDimRed), "normalize dim red");
    auto mRed = SorterMath::classifySpectrum(normDimRed, profiles, 36);
    EXPECT_TRUE(!mRed.isUnknown && mRed.bin == 0, "dim red matches Bin 0 (RED)");
    EXPECT_TRUE(mRed.euclideanDist < 0.01f, "dim red distance < 0.01");
    EXPECT_TRUE(mRed.cosineSim > 0.999f, "dim red cosine > 0.999");

    // Blue match
    float normBlue[8]{};
    SorterMath::normalizeSpectrum(rawBlue, normBlue);
    auto mBlue = SorterMath::classifySpectrum(normBlue, profiles, 36);
    EXPECT_TRUE(!mBlue.isUnknown && mBlue.bin == 1, "blue matches Bin 1 (BLUE)");

    // Unknown green bead should route to UNKNOWN_BIN (35)
    SorterMath::SpectralRaw rawGreen = {{100, 150, 400, 2100, 2300, 300, 110, 90}, 5600, 200};
    float normGreen[8]{};
    SorterMath::normalizeSpectrum(rawGreen, normGreen);
    auto mGreen = SorterMath::classifySpectrum(normGreen, profiles, 36);
    EXPECT_TRUE(mGreen.isUnknown && mGreen.bin == Config::UNKNOWN_BIN, "untrained green -> UNKNOWN_BIN (35)");
}

static void testSpwmLutSymmetry() {
    SorterMath::SpwmLut lut;
    EXPECT_TRUE(lut.sum() == 0, "SPWM LUT DC sum == 0");
    EXPECT_TRUE(lut.table[0] == 0, "LUT[0] == 0");
    EXPECT_TRUE(lut.table[64] == 1000, "LUT[64] == +1000");
    EXPECT_TRUE(lut.table[128] == 0, "LUT[128] == 0");
    EXPECT_TRUE(lut.table[192] == -1000, "LUT[192] == -1000");

    // Exact half-wave antisymmetry and bipolar H-bridge zero DC average
    int32_t netDuty = 0;
    for (size_t i = 0; i < 256; ++i) {
        EXPECT_TRUE(lut.table[i] == -lut.table[(i + 128) & 255], "exact half-wave antisymmetry");
        auto d = SorterMath::mapBipolarDuty(lut.table[i], 0.60f, 1023);
        // Slow decay: at least one input is HIGH (drive or brake). Never both LOW (coast).
        EXPECT_TRUE(d.in1 == 1023 || d.in2 == 1023, "slow-decay: one side held HIGH");
        netDuty += static_cast<int32_t>(d.in1) - static_cast<int32_t>(d.in2);
    }
    EXPECT_TRUE(netDuty == 0, "bipolar H-bridge net DC duty == 0");
}

static void testBipolarSlowDecayMapping() {
    constexpr uint16_t MAXD = 1023;

    auto z = SorterMath::mapBipolarDuty(0, 0.60f, MAXD);
    EXPECT_TRUE(z.in1 == MAXD && z.in2 == MAXD, "zero sample -> both HIGH/brake");
    auto za = SorterMath::mapBipolarDuty(800, 0.0f, MAXD);
    EXPECT_TRUE(za.in1 == MAXD && za.in2 == MAXD, "zero amplitude -> both HIGH/brake");

    // Positive half: IN1 held HIGH, IN2 PWM with (1-d)
    auto p = SorterMath::mapBipolarDuty(1000, 0.60f, MAXD);
    uint16_t dutyP = static_cast<uint16_t>(lroundf(0.60f * MAXD));
    EXPECT_TRUE(p.in1 == MAXD, "positive half IN1 = 1");
    EXPECT_TRUE(p.in2 == static_cast<uint16_t>(MAXD - dutyP), "positive half IN2 PWM (1-d)");

    // Negative half mirrored: IN2 held HIGH, IN1 PWM with (1-d)
    auto n = SorterMath::mapBipolarDuty(-1000, 0.60f, MAXD);
    EXPECT_TRUE(n.in2 == MAXD, "negative half IN2 = 1");
    EXPECT_TRUE(n.in1 == static_cast<uint16_t>(MAXD - dutyP), "negative half IN1 PWM (1-d)");
    EXPECT_TRUE(p.in1 == n.in2 && p.in2 == n.in1, "positive/negative mapping is mirrored");

    // Full-scale peak: drive leg HIGH, other leg LOW (no brake interval)
    auto peak = SorterMath::mapBipolarDuty(1000, 1.0f, MAXD);
    EXPECT_TRUE(peak.in1 == MAXD && peak.in2 == 0, "full +peak: IN1=1 IN2=0 drive");
    auto npeak = SorterMath::mapBipolarDuty(-1000, 1.0f, MAXD);
    EXPECT_TRUE(npeak.in2 == MAXD && npeak.in1 == 0, "full -peak: IN2=1 IN1=0 drive");
}

int run_sorter_math_tests() {
    testBinCoordinates();
    testWheelRingBuffer();
    testSpectralClassifier();
    testSpwmLutSymmetry();
    testBipolarSlowDecayMapping();
    std::printf("Unit tests finished: %d passed, %d failed\n", g_pass, g_fail);
    return (g_fail == 0) ? 0 : 1;
}

#ifndef PIO_UNIT_TESTING
int main() {
    return run_sorter_math_tests();
}
#endif
