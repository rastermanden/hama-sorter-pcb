#include <cstdio>
#include <cstdlib>
#include <cmath>
#include "feed_sensor.h"
#include "config.h"

static int g_pass = 0;
static int g_fail = 0;

#define EXPECT_TRUE(cond, msg) do { \
    if (cond) { ++g_pass; } \
    else { ++g_fail; std::fprintf(stderr, "FAIL: %s (line %d)\n", msg, __LINE__); } \
} while (0)

static void warmupClear(FeedSensorCore& core, uint32_t& t, int32_t clearSignal) {
    core.reset();
    for (int i = 0; i < Config::FEED_BASELINE_WARMUP + 8; ++i) {
        core.process(t, clearSignal);
        ++t;
    }
}

static void hold(FeedSensorCore& core, uint32_t& t, int32_t signal, uint32_t ms, uint32_t* events) {
    for (uint32_t i = 0; i < ms; ++i) {
        if (core.process(t, signal) && events) ++(*events);
        ++t;
    }
}

static void testMinBreakTiming() {
    FeedSensorCore core;
    uint32_t t = 1000;
    const int32_t CLEAR = 2000;
    const int32_t BLOCK = 200;
    warmupClear(core, t, CLEAR);

    uint32_t events = 0;
    hold(core, t, BLOCK, 3, &events);   // 3 ms break
    hold(core, t, CLEAR, 4, &events);
    EXPECT_TRUE(events == 1, "3 ms break counts as one bead");
    EXPECT_TRUE(core.beadCount() == 1, "beadCount == 1 after 3 ms break");

    events = 0;
    hold(core, t, BLOCK, 1, &events);   // 1 ms glitch
    hold(core, t, CLEAR, 4, &events);
    EXPECT_TRUE(events == 0, "1 ms break does not count");
    EXPECT_TRUE(core.beadCount() == 1, "beadCount unchanged after 1 ms glitch");
}

static void testTransparentBeadOnce() {
    FeedSensorCore core;
    uint32_t t = 2000;
    const int32_t CLEAR = 2000;
    // Weak attenuation typical of a transparent Hama bead (~12 %)
    const int32_t WEAK = 1760;
    warmupClear(core, t, CLEAR);

    uint32_t events = 0;
    hold(core, t, WEAK, 6, &events);
    hold(core, t, CLEAR, 6, &events);
    EXPECT_TRUE(events == 1, "weak attenuation (transparent bead) gives exactly one event");
    EXPECT_TRUE(core.beadCount() == 1, "transparent bead counted once");
}

static void testSlowDustDriftNoFalseBeads() {
    FeedSensorCore core;
    uint32_t t = 3000;
    core.reset();
    uint32_t events = 0;
    // 20 s of slow dust / LED drift: 2000 -> 1600, no bead-like edges
    const int N = 20000;
    for (int i = 0; i < N; ++i) {
        int32_t signal = 2000 - (400 * i) / (N - 1);
        if (core.process(t, signal)) ++events;
        ++t;
    }
    EXPECT_TRUE(events == 0, "slow dust drift on baseline gives no false beads");
    EXPECT_TRUE(core.beadCount() == 0, "dust drift beadCount stays 0");
}

static void testEscalationOrderAndReset() {
    FeedEscalator esc;
    uint32_t t = 0;
    esc.reset(45.0f, 80.0f, t);

    auto idle = [&](uint32_t now) { return now - 0; };

    // Before timeout: nothing
    t = 3999;
    EXPECT_TRUE(esc.tick(t, idle(t), 0.0f) == FeedEscAction::NONE, "no escalate before 4 s");

    t = 4000;
    EXPECT_TRUE(esc.tick(t, idle(t), 0.0f) == FeedEscAction::AMP_UP, "timeout -> amplitude up");
    EXPECT_TRUE(esc.ampPct() >= 54.9f && esc.ampPct() <= 55.1f, "amp stepped +10 % to 55");
    EXPECT_TRUE(esc.level() == 1, "esc level 1 after first amp bump");

    t = 4000 + Config::FEED_POST_AMP_WAIT_MS;
    EXPECT_TRUE(esc.tick(t, idle(t), 0.0f) == FeedEscAction::SWEEP_STEP, "after amp wait -> sweep starts");
    EXPECT_TRUE(esc.freqHz() == Config::FEED_SWEEP_MIN_HZ, "sweep starts at 60 Hz");

    // Walk the sweep: 60,65,...,120 then best-frequency apply
    int sweepSteps = 1;
    bool sawShake = false;
    FeedEscAction last = FeedEscAction::SWEEP_STEP;
    for (int i = 0; i < 80; ++i) {
        t += Config::FEED_SWEEP_DWELL_MS;
        last = esc.tick(t, idle(t), (esc.freqHz() == 90.0f) ? 3.0f : 0.5f);
        if (last == FeedEscAction::SWEEP_STEP) ++sweepSteps;
        if (last == FeedEscAction::SHAKE) { sawShake = true; break; }
    }
    EXPECT_TRUE(sweepSteps >= 12, "sweep covers 60-120 Hz in 5 Hz steps");
    EXPECT_TRUE(sawShake, "sweep then shake burst");
    EXPECT_TRUE(esc.bestFreqHz() == 90.0f, "best frequency remembered by bead rate");

    t += Config::FEED_SHAKE_MS;
    last = esc.tick(t, idle(t), 0.0f);
    EXPECT_TRUE(esc.roundsCompleted() == 1, "one full escalation round completed");
    EXPECT_TRUE(!esc.starved(), "not starved after first round");

    // Round 2
    t += Config::FEED_STARVE_TIMEOUT_MS;
    last = esc.tick(t, Config::FEED_STARVE_TIMEOUT_MS, 0.0f);
    EXPECT_TRUE(last == FeedEscAction::AMP_UP, "round 2 starts with amplitude up");
    EXPECT_TRUE(esc.ampPct() <= Config::FEED_AMP_CAP_PCT + 0.01f, "amp capped at 85 %");

    t += Config::FEED_POST_AMP_WAIT_MS;
    last = esc.tick(t, Config::FEED_STARVE_TIMEOUT_MS, 0.0f);
    EXPECT_TRUE(last == FeedEscAction::SWEEP_STEP, "round 2 sweep");

    sawShake = false;
    for (int i = 0; i < 80; ++i) {
        t += Config::FEED_SWEEP_DWELL_MS;
        last = esc.tick(t, Config::FEED_STARVE_TIMEOUT_MS, 0.0f);
        if (last == FeedEscAction::SHAKE) { sawShake = true; break; }
    }
    EXPECT_TRUE(sawShake, "round 2 shake");
    t += Config::FEED_SHAKE_MS;
    last = esc.tick(t, Config::FEED_STARVE_TIMEOUT_MS, 0.0f);
    EXPECT_TRUE(last == FeedEscAction::STARVED || esc.starved(), "alarm after 2 full escalation rounds");

    // Reset on next bead from a fresh escalator mid-sequence
    FeedEscalator esc2;
    t = 0;
    esc2.reset(45.0f, 80.0f, t);
    t = 4000;
    EXPECT_TRUE(esc2.tick(t, 4000, 0.0f) == FeedEscAction::AMP_UP, "esc2 amp up");
    esc2.onBead(t + 10);
    EXPECT_TRUE(esc2.level() == 0, "bead resets escalation level");
    EXPECT_TRUE(esc2.ampPct() == 45.0f, "bead restores base amplitude");
    EXPECT_TRUE(esc2.stage() == FeedEscStage::IDLE, "bead returns escalator to IDLE");
    t = t + 10 + 1000;
    EXPECT_TRUE(esc2.tick(t, 1000, 2.0f) == FeedEscAction::NONE, "no escalate right after bead");
}

static void testWheelJamPausesEscalation() {
    FeedEscalator esc;
    uint32_t t = 0;
    esc.reset(45.0f, 80.0f, t);

    t = 2000;
    esc.setPaused(true, t);  // PAUSED_JAM
    t = 20000;
    EXPECT_TRUE(esc.tick(t, 20000, 0.0f) == FeedEscAction::NONE, "wheel jam pauses feeder escalation");
    EXPECT_TRUE(esc.level() == 0, "esc level stays 0 while jammed");
    EXPECT_TRUE(esc.paused(), "escalator reports paused");

    esc.setPaused(false, t);
    EXPECT_TRUE(!esc.paused(), "unpause after jam clear");
    EXPECT_TRUE(esc.tick(t + 100, 100, 0.0f) == FeedEscAction::NONE, "no immediate escalate after jam clear");
    t = t + Config::FEED_STARVE_TIMEOUT_MS;
    EXPECT_TRUE(esc.tick(t, Config::FEED_STARVE_TIMEOUT_MS, 0.0f) == FeedEscAction::AMP_UP,
                "escalation resumes after jam pause window");
}

#ifdef PIO_UNIT_TESTING
int run_sorter_math_tests();
#endif

int main() {
    testMinBreakTiming();
    testTransparentBeadOnce();
    testSlowDustDriftNoFalseBeads();
    testEscalationOrderAndReset();
    testWheelJamPausesEscalation();
    std::printf("Feed sensor tests finished: %d passed, %d failed\n", g_pass, g_fail);
#ifdef PIO_UNIT_TESTING
    if (run_sorter_math_tests() != 0) return 1;
#endif
    return (g_fail == 0) ? 0 : 1;
}
