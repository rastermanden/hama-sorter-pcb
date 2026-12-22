#pragma once
#include <stdint.h>
#include "config.h"

// Hardware-independent IR light-barrier core (native tests + ESP32 firmware).
// signal = LED-on/off differential ADC (higher = more IR reaching PT334-6C).
class FeedSensorCore {
public:
    void reset();

    // Process one differential sample. Returns true on a counted bead event.
    bool process(uint32_t nowMs, int32_t signal);

    int32_t  raw() const { return lastSignal_; }
    int32_t  baseline() const { return static_cast<int32_t>(baseline_ + 0.5f); }
    float    baselineF() const { return baseline_; }
    bool     isBlocked() const { return blocked_; }
    uint32_t beadCount() const { return beadCount_; }
    uint32_t lastBeadMs() const { return lastBeadMs_; }
    uint32_t idleMs(uint32_t nowMs) const;
    float    beadRateHz(uint32_t nowMs) const;
    bool     armed() const { return warmup_ >= Config::FEED_BASELINE_WARMUP; }

private:
    int32_t enterThreshold() const;
    int32_t exitThreshold() const;

    float    baseline_ = 0.0f;
    int32_t  lastSignal_ = 0;
    bool     blocked_ = false;
    uint32_t blockStartMs_ = 0;
    uint32_t lastBeadMs_ = 0;
    uint32_t beadCount_ = 0;
    uint16_t warmup_ = 0;
    bool     haveSample_ = false;

    static constexpr uint8_t RATE_HIST = 32;
    uint32_t beadTimesMs_[RATE_HIST]{};
    uint8_t  rateHead_ = 0;
    uint8_t  rateCount_ = 0;
};

enum class FeedEscAction : uint8_t {
    NONE = 0,
    AMP_UP,
    SWEEP_STEP,
    SHAKE,
    STARVED
};

enum class FeedEscStage : uint8_t {
    IDLE = 0,
    WAIT_AFTER_AMP,
    SWEEPING,
    SHAKING,
    WAIT_NEXT_ROUND,
    STARVED
};

// FEEDING escalation: timeout -> amp +10 % (cap 85 %) -> sweep 60-120 Hz -> shake.
// Two full rounds without a bead -> STARVED. A bead resets the sequence.
// Wheel jam pauses the timers so escalation does not advance while PAUSED_JAM.
class FeedEscalator {
public:
    void reset(float baseAmpPct, float baseFreqHz, uint32_t nowMs);
    void onBead(uint32_t nowMs);
    void setPaused(bool paused, uint32_t nowMs);

    FeedEscAction tick(uint32_t nowMs, uint32_t idleMs, float beadRateHz);

    uint8_t       level() const { return level_; }
    uint8_t       roundsCompleted() const { return roundsCompleted_; }
    FeedEscStage  stage() const { return stage_; }
    float         ampPct() const { return ampPct_; }
    float         freqHz() const { return freqHz_; }
    float         bestFreqHz() const { return bestFreqHz_; }
    bool          starved() const { return stage_ == FeedEscStage::STARVED; }
    bool          paused() const { return paused_; }

private:
    void beginRound(uint32_t nowMs);
    void noteSweepSample(float beadRateHz);

    float         baseAmpPct_ = Config::SPWM_DEFAULT_AMP_PCT;
    float         baseFreqHz_ = Config::SPWM_DEFAULT_FREQ_HZ;
    float         ampPct_ = Config::SPWM_DEFAULT_AMP_PCT;
    float         freqHz_ = Config::SPWM_DEFAULT_FREQ_HZ;
    float         bestFreqHz_ = Config::SPWM_DEFAULT_FREQ_HZ;
    float         bestRateHz_ = -1.0f;
    float         sweepHz_ = Config::FEED_SWEEP_MIN_HZ;

    FeedEscStage  stage_ = FeedEscStage::IDLE;
    uint8_t       level_ = 0;
    uint8_t       roundsCompleted_ = 0;
    bool          paused_ = false;
    uint32_t      stageEnteredMs_ = 0;
    uint32_t      lastBeadMs_ = 0;
    uint32_t      pauseStartedMs_ = 0;
    uint32_t      pausedAccumMs_ = 0;
    bool          shakeIssued_ = false;
};

#ifdef ARDUINO
class FeedSensor {
public:
    void begin();
    void poll();

    FeedSensorCore&       core() { return core_; }
    const FeedSensorCore& core() const { return core_; }

    int32_t  raw() const { return core_.raw(); }
    int32_t  baseline() const { return core_.baseline(); }
    float    beadRateHz() const;
    uint32_t idleMs() const;
    uint32_t beadCount() const { return core_.beadCount(); }
    bool     consumeBeadEvent();
    bool     isBlocked() const { return core_.isBlocked(); }

    void setLed(bool on);

private:
    int32_t sampleDifferential();

    FeedSensorCore core_;
    uint32_t lastSampleMs_ = 0;
    bool     pendingEvent_ = false;
    bool     ledOn_ = false;
};
#endif
