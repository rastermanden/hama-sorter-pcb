#include "feed_sensor.h"
#include <math.h>

void FeedSensorCore::reset() {
    baseline_ = 0.0f;
    lastSignal_ = 0;
    blocked_ = false;
    blockStartMs_ = 0;
    lastBeadMs_ = 0;
    beadCount_ = 0;
    warmup_ = 0;
    haveSample_ = false;
    rateHead_ = 0;
    rateCount_ = 0;
    for (uint8_t i = 0; i < RATE_HIST; ++i) beadTimesMs_[i] = 0;
}

int32_t FeedSensorCore::enterThreshold() const {
    int32_t frac = static_cast<int32_t>(baseline_ * Config::FEED_ENTER_FRAC + 0.5f);
    return (frac > Config::FEED_ENTER_ABS) ? frac : Config::FEED_ENTER_ABS;
}

int32_t FeedSensorCore::exitThreshold() const {
    int32_t frac = static_cast<int32_t>(baseline_ * Config::FEED_EXIT_FRAC + 0.5f);
    return (frac > Config::FEED_EXIT_ABS) ? frac : Config::FEED_EXIT_ABS;
}

uint32_t FeedSensorCore::idleMs(uint32_t nowMs) const {
    if (lastBeadMs_ == 0) return nowMs;
    return nowMs - lastBeadMs_;
}

float FeedSensorCore::beadRateHz(uint32_t nowMs) const {
    if (rateCount_ == 0) return 0.0f;
    uint32_t n = 0;
    for (uint8_t i = 0; i < rateCount_; ++i) {
        if (nowMs - beadTimesMs_[i] <= 1000UL) ++n;
    }
    return static_cast<float>(n);
}

bool FeedSensorCore::process(uint32_t nowMs, int32_t signal) {
    lastSignal_ = signal;
    if (!haveSample_) {
        baseline_ = static_cast<float>(signal);
        haveSample_ = true;
        lastBeadMs_ = nowMs;
        warmup_ = 1;
        return false;
    }

    if (!blocked_) {
        // Slow tracker only while the beam is clear so a passing bead cannot pull baseline down.
        baseline_ += Config::FEED_BASELINE_ALPHA * (static_cast<float>(signal) - baseline_);
    }

    if (warmup_ < Config::FEED_BASELINE_WARMUP) {
        ++warmup_;
        lastBeadMs_ = nowMs; // do not escalate during warmup
        return false;
    }

    const int32_t atten = baseline() - signal;
    bool event = false;

    if (!blocked_) {
        if (atten >= enterThreshold()) {
            blocked_ = true;
            blockStartMs_ = nowMs;
        }
    } else if (atten <= exitThreshold()) {
        const uint32_t dur = nowMs - blockStartMs_;
        blocked_ = false;
        if (dur >= Config::FEED_MIN_BREAK_MS) {
            ++beadCount_;
            lastBeadMs_ = nowMs;
            beadTimesMs_[rateHead_] = nowMs;
            rateHead_ = static_cast<uint8_t>((rateHead_ + 1) % RATE_HIST);
            if (rateCount_ < RATE_HIST) ++rateCount_;
            event = true;
        }
    }
    return event;
}

void FeedEscalator::reset(float baseAmpPct, float baseFreqHz, uint32_t nowMs) {
    baseAmpPct_ = baseAmpPct;
    baseFreqHz_ = baseFreqHz;
    ampPct_ = baseAmpPct;
    freqHz_ = baseFreqHz;
    bestFreqHz_ = baseFreqHz;
    bestRateHz_ = -1.0f;
    sweepHz_ = Config::FEED_SWEEP_MIN_HZ;
    stage_ = FeedEscStage::IDLE;
    level_ = 0;
    roundsCompleted_ = 0;
    paused_ = false;
    stageEnteredMs_ = nowMs;
    lastBeadMs_ = nowMs;
    pauseStartedMs_ = 0;
    pausedAccumMs_ = 0;
    shakeIssued_ = false;
}

void FeedEscalator::onBead(uint32_t nowMs) {
    lastBeadMs_ = nowMs;
    if (stage_ == FeedEscStage::STARVED) return;
    // Restore the pre-escalation amplitude; keep the best frequency found so far.
    ampPct_ = baseAmpPct_;
    freqHz_ = bestFreqHz_;
    stage_ = FeedEscStage::IDLE;
    level_ = 0;
    roundsCompleted_ = 0;
    pausedAccumMs_ = 0;
    stageEnteredMs_ = nowMs;
    shakeIssued_ = false;
    sweepHz_ = Config::FEED_SWEEP_MIN_HZ;
    bestRateHz_ = -1.0f;
}

void FeedEscalator::setPaused(bool paused, uint32_t nowMs) {
    if (paused == paused_) return;
    if (paused) {
        paused_ = true;
        pauseStartedMs_ = nowMs;
    } else {
        paused_ = false;
        pausedAccumMs_ += (nowMs - pauseStartedMs_);
        // Do not immediately escalate after a jam clear.
        lastBeadMs_ = nowMs;
        stageEnteredMs_ = nowMs;
        if (stage_ != FeedEscStage::STARVED) {
            stage_ = FeedEscStage::IDLE;
        }
    }
}

void FeedEscalator::beginRound(uint32_t nowMs) {
    ampPct_ += Config::FEED_AMP_STEP_PCT;
    if (ampPct_ > Config::FEED_AMP_CAP_PCT) ampPct_ = Config::FEED_AMP_CAP_PCT;
    stage_ = FeedEscStage::WAIT_AFTER_AMP;
    stageEnteredMs_ = nowMs;
    level_ = static_cast<uint8_t>(roundsCompleted_ * 3 + 1);
}

void FeedEscalator::noteSweepSample(float beadRateHz) {
    if (beadRateHz > bestRateHz_) {
        bestRateHz_ = beadRateHz;
        bestFreqHz_ = freqHz_;
    }
}

FeedEscAction FeedEscalator::tick(uint32_t nowMs, uint32_t idleMs, float beadRateHz) {
    if (paused_ || stage_ == FeedEscStage::STARVED) {
        return FeedEscAction::NONE;
    }

    switch (stage_) {
        case FeedEscStage::IDLE: {
            if (idleMs >= Config::FEED_STARVE_TIMEOUT_MS) {
                beginRound(nowMs);
                return FeedEscAction::AMP_UP;
            }
            return FeedEscAction::NONE;
        }
        case FeedEscStage::WAIT_AFTER_AMP: {
            if (idleMs < Config::FEED_STARVE_TIMEOUT_MS) {
                return FeedEscAction::NONE;
            }
            if ((nowMs - stageEnteredMs_) >= Config::FEED_POST_AMP_WAIT_MS) {
                sweepHz_ = Config::FEED_SWEEP_MIN_HZ;
                freqHz_ = sweepHz_;
                bestRateHz_ = -1.0f;
                bestFreqHz_ = sweepHz_;
                stage_ = FeedEscStage::SWEEPING;
                stageEnteredMs_ = nowMs;
                level_ = static_cast<uint8_t>(roundsCompleted_ * 3 + 2);
                return FeedEscAction::SWEEP_STEP;
            }
            return FeedEscAction::NONE;
        }
        case FeedEscStage::SWEEPING: {
            noteSweepSample(beadRateHz);
            if ((nowMs - stageEnteredMs_) < Config::FEED_SWEEP_DWELL_MS) {
                return FeedEscAction::NONE;
            }
            sweepHz_ += Config::FEED_SWEEP_STEP_HZ;
            if (sweepHz_ > Config::FEED_SWEEP_MAX_HZ + 0.01f) {
                freqHz_ = bestFreqHz_;
                stage_ = FeedEscStage::SHAKING;
                stageEnteredMs_ = nowMs;
                shakeIssued_ = false;
                level_ = static_cast<uint8_t>(roundsCompleted_ * 3 + 3);
                return FeedEscAction::SWEEP_STEP; // apply best frequency, shake follows next tick
            }
            freqHz_ = sweepHz_;
            stageEnteredMs_ = nowMs;
            return FeedEscAction::SWEEP_STEP;
        }
        case FeedEscStage::SHAKING: {
            if (!shakeIssued_) {
                shakeIssued_ = true;
                return FeedEscAction::SHAKE;
            }
            if ((nowMs - stageEnteredMs_) >= Config::FEED_SHAKE_MS) {
                ++roundsCompleted_;
                if (roundsCompleted_ >= Config::FEED_ESC_ROUNDS_MAX) {
                    stage_ = FeedEscStage::STARVED;
                    level_ = static_cast<uint8_t>(Config::FEED_ESC_ROUNDS_MAX * 3 + 1);
                    return FeedEscAction::STARVED;
                }
                stage_ = FeedEscStage::WAIT_NEXT_ROUND;
                stageEnteredMs_ = nowMs;
                lastBeadMs_ = nowMs; // start a fresh starve window before round 2
            }
            return FeedEscAction::NONE;
        }
        case FeedEscStage::WAIT_NEXT_ROUND: {
            if (idleMs >= Config::FEED_STARVE_TIMEOUT_MS) {
                beginRound(nowMs);
                return FeedEscAction::AMP_UP;
            }
            return FeedEscAction::NONE;
        }
        case FeedEscStage::STARVED:
            return FeedEscAction::NONE;
    }
    return FeedEscAction::NONE;
}

#ifdef ARDUINO
#include <Arduino.h>
#include "pins.h"

void FeedSensor::begin() {
    pinMode(Pins::FEED_IR_EN, OUTPUT);
    digitalWrite(Pins::FEED_IR_EN, LOW);
    ledOn_ = false;
    pinMode(Pins::FEED_GATE, INPUT);
    analogReadResolution(12);
    analogSetPinAttenuation(Pins::FEED_GATE, ADC_11db);
    core_.reset();
    lastSampleMs_ = 0;
    pendingEvent_ = false;
    setLed(true);
}

void FeedSensor::setLed(bool on) {
    ledOn_ = on;
    digitalWrite(Pins::FEED_IR_EN, on ? HIGH : LOW);
}

int32_t FeedSensor::sampleDifferential() {
    // Ambient sample with LED off, then IR sample with LED on.
    setLed(false);
    delayMicroseconds(600);
    int32_t adcOff = analogRead(Pins::FEED_GATE);
    setLed(true);
    delayMicroseconds(600);
    int32_t adcOn = analogRead(Pins::FEED_GATE);
    // Phototransistor + pull-up: more IR -> lower ADC. Differential IR signal:
    return adcOff - adcOn;
}

void FeedSensor::poll() {
    uint32_t now = millis();
    if (lastSampleMs_ != 0 && (now - lastSampleMs_) < Config::FEED_SAMPLE_PERIOD_MS) {
        return;
    }
    lastSampleMs_ = now;
    int32_t signal = sampleDifferential();
    if (core_.process(now, signal)) {
        pendingEvent_ = true;
    }
}

float FeedSensor::beadRateHz() const {
    return core_.beadRateHz(millis());
}

uint32_t FeedSensor::idleMs() const {
    return core_.idleMs(millis());
}

bool FeedSensor::consumeBeadEvent() {
    bool e = pendingEvent_;
    pendingEvent_ = false;
    return e;
}
#endif
