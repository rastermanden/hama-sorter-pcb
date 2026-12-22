#include "sorter_fsm.h"
#include <Arduino.h>
#include <string.h>
#include "config.h"

SorterFsm::SorterFsm(BowlSpwm& bowl, MotionXY& motion, ColorSensor& sensor, FeedSensor& feed)
    : bowl_(bowl), motion_(motion), sensor_(sensor), feed_(feed) {}

const char* SorterFsm::getStateName() const {
    switch (state_) {
        case SorterState::IDLE:         return "IDLE";
        case SorterState::HOMING:       return "HOMING";
        case SorterState::FEEDING:      return "FEEDING";
        case SorterState::MEASURING:    return "MEASURING";
        case SorterState::MOVING_XY:    return "MOVING_XY";
        case SorterState::DROPPING:     return "DROPPING";
        case SorterState::PAUSED_JAM:   return "PAUSED_JAM";
        case SorterState::FEED_STARVED: return "FEED_STARVED";
        case SorterState::FEED_BLOCKED: return "FEED_BLOCKED";
        case SorterState::ERROR:        return "ERROR";
    }
    return "UNKNOWN";
}

void SorterFsm::recordMeasurement(const float norm[8], uint16_t clearVal, const SorterMath::MatchResult& match) {
    for (int i = 0; i < 8; ++i) lastNorm_[i] = norm[i];
    lastClear_ = clearVal;
    lastMatch_ = match;
    hasLastMeas_ = true;
}

float SorterFsm::getBeadsPerMin() const {
    if (dropHistCount_ == 0) return 0.0f;
    uint32_t now = millis();
    uint32_t count = 0;
    for (uint8_t i = 0; i < dropHistCount_; ++i) {
        if (now - dropTimesMs_[i] <= 60000UL) {
            ++count;
        }
    }
    return static_cast<float>(count);
}

void SorterFsm::enterFeeding(uint32_t nowMs) {
    savedFeedAmpPct_ = bowl_.getTargetAmpPct();
    savedFeedFreqHz_ = bowl_.getFreqHz();
    escalator_.reset(savedFeedAmpPct_, savedFeedFreqHz_, nowMs);
    lastWheelGateMs_ = nowMs;
    lastFeedBeadMs_ = 0;
    bowl_.start();
    state_ = SorterState::FEEDING;
    stateEnteredMs_ = nowMs;
}

void SorterFsm::enterStarved() {
    bowl_.stop();
    sensor_.setLed(false);
    state_ = SorterState::FEED_STARVED;
    stateEnteredMs_ = millis();
    Serial.println("[FSM] FEED_STARVED: Føder tom/blokeret — bowl stoppet. Fyld skålen og kør 'start'.");
}

void SorterFsm::enterBlocked() {
    bowl_.stop();
    sensor_.setLed(false);
    state_ = SorterState::FEED_BLOCKED;
    stateEnteredMs_ = millis();
    Serial.println("[FSM] FEED_BLOCKED: Blokering M1→M2 — føder ser perler, hjul-gate ser ingen.");
}

void SorterFsm::applyEscalation(uint32_t nowMs) {
    FeedEscAction act = escalator_.tick(nowMs, feed_.idleMs(), feed_.beadRateHz());
    switch (act) {
        case FeedEscAction::AMP_UP:
            bowl_.setParams(escalator_.freqHz(), escalator_.ampPct());
            Serial.printf("[FEED] Escalate amp -> %.0f%% (level %u)\n",
                          escalator_.ampPct(), escalator_.level());
            break;
        case FeedEscAction::SWEEP_STEP:
            bowl_.setFreq(escalator_.freqHz());
            bowl_.setParams(escalator_.freqHz(), escalator_.ampPct());
            Serial.printf("[FEED] Sweep %.1f Hz (best %.1f Hz, level %u)\n",
                          escalator_.freqHz(), escalator_.bestFreqHz(), escalator_.level());
            break;
        case FeedEscAction::SHAKE:
            bowl_.shakeBurst(Config::FEED_SHAKE_MS);
            Serial.println("[FEED] Shake burst 300 ms @ 100%");
            break;
        case FeedEscAction::STARVED:
            enterStarved();
            break;
        case FeedEscAction::NONE:
            break;
    }
}

void SorterFsm::start() {
    if (state_ != SorterState::IDLE && state_ != SorterState::PAUSED_JAM &&
        state_ != SorterState::ERROR && state_ != SorterState::FEED_STARVED &&
        state_ != SorterState::FEED_BLOCKED) {
        return;
    }
    if (!sensor_.isInitialized()) {
        Serial.println("[FSM] ERROR: AS7341 not initialized — run 'diag' first.");
        state_ = SorterState::ERROR;
        return;
    }
    if (!motion_.isHomed()) {
        state_ = SorterState::HOMING;
    } else {
        enterFeeding(millis());
    }
    stateEnteredMs_ = millis();
    Serial.printf("[FSM] Started -> %s\n", getStateName());
}

void SorterFsm::stop() {
    bowl_.stop();
    sensor_.setLed(false);
    state_ = SorterState::IDLE;
    stateEnteredMs_ = millis();
    Serial.println("[FSM] Stopped -> IDLE");
}

void SorterFsm::tick() {
    feed_.poll();
    const uint32_t now = millis();
    const bool feedEvent = feed_.consumeBeadEvent();
    if (feedEvent) {
        lastFeedBeadMs_ = now;
        escalator_.onBead(now);
        if (state_ == SorterState::FEEDING) {
            bowl_.setParams(escalator_.freqHz(), escalator_.ampPct());
        }
    }

    // Live queue-full throttling for the bowl feeder whenever running
    bool beadWaiting = sensor_.isBeadAtGate();
    if (beadWaiting) lastWheelGateMs_ = now;
    bool feedTooFast = feed_.beadRateHz() >= Config::FEED_RATE_HIGH_HZ;
    bowl_.setQueueThrottled(beadWaiting || feedTooFast);

    switch (state_) {
        case SorterState::IDLE:
        case SorterState::PAUSED_JAM:
        case SorterState::FEED_STARVED:
        case SorterState::FEED_BLOCKED:
        case SorterState::ERROR:
            if (state_ == SorterState::PAUSED_JAM) {
                escalator_.setPaused(true, now);
            }
            return;

        case SorterState::HOMING: {
            Serial.println("[FSM] Homing X, Y, WHEEL...");
            if (!motion_.homeAll()) {
                Serial.println("[FSM] Homing failed! Check endstops (run 'diag').");
                state_ = SorterState::ERROR;
                return;
            }
            ring_.reset();
            enterFeeding(millis());
            break;
        }

        case SorterState::FEEDING: {
            escalator_.setPaused(false, now);

            // Distinct M1→M2 blockage: exit sensor sees beads, wheel gate stays empty.
            bool feedRecently = (lastFeedBeadMs_ != 0) &&
                                ((now - lastFeedBeadMs_) < Config::FEED_M2_BLOCK_MS);
            bool gateSilent = (now - lastWheelGateMs_) >= Config::FEED_M2_BLOCK_MS;
            if (feedRecently && gateSilent) {
                enterBlocked();
                return;
            }

            applyEscalation(now);
            if (state_ != SorterState::FEEDING) return;

            if (!beadWaiting && ring_.inFlightCount() == 0) {
                return;
            }
            pendingDropBin_ = ring_.peekNextDrop();
            if (pendingDropBin_ != SorterMath::WheelRingBuffer::EMPTY) {
                state_ = SorterState::MOVING_XY;
                stateEnteredMs_ = millis();
            } else {
                state_ = SorterState::DROPPING;
                stateEnteredMs_ = millis();
            }
            break;
        }

        case SorterState::MOVING_XY: {
            if (pendingDropBin_ >= 0 && pendingDropBin_ < Config::BIN_COUNT) {
                if (!motion_.moveToBin(static_cast<uint8_t>(pendingDropBin_))) {
                    Serial.printf("[FSM] ERROR: Invalid bin %d\n", pendingDropBin_);
                    stop();
                    state_ = SorterState::ERROR;
                    return;
                }
            }
            state_ = SorterState::DROPPING;
            stateEnteredMs_ = millis();
            break;
        }

        case SorterState::DROPPING: {
            WheelStepResult res = motion_.stepWheelOnePocket();
            if (res == WheelStepResult::JAMMED) {
                bowl_.stop();
                escalator_.setPaused(true, millis());
                state_ = SorterState::PAUSED_JAM;
                Serial.println("[FSM] PAUSED_JAM: Bead wheel jammed after 3 auto-unjam retries! Clear jam & run 'start'.");
                return;
            }
            int8_t droppedBin = ring_.advanceOnePocket();
            if (droppedBin >= 0 && droppedBin < Config::BIN_COUNT) {
                ++binCounts_[droppedBin];
                ++totalSorted_;
                if (droppedBin == Config::UNKNOWN_BIN) {
                    ++unknownCount_;
                }
                dropTimesMs_[dropHistHead_] = millis();
                dropHistHead_ = static_cast<uint8_t>((dropHistHead_ + 1) % DROP_HIST_SIZE);
                if (dropHistCount_ < DROP_HIST_SIZE) ++dropHistCount_;
                lastDropBin_ = droppedBin;
                ++dropSeq_;
                Serial.printf("[DROP] Bin %u | total=%lu | bin_count=%lu | unknown=%lu\n",
                              static_cast<unsigned>(droppedBin),
                              static_cast<unsigned long>(totalSorted_),
                              static_cast<unsigned long>(binCounts_[droppedBin]),
                              static_cast<unsigned long>(unknownCount_));
                delay(Config::DROP_SETTLE_MS);
            }
            state_ = SorterState::MEASURING;
            stateEnteredMs_ = millis();
            break;
        }

        case SorterState::MEASURING: {
            SorterMath::SpectralRaw raw{};
            float norm[8] = {0};
            if (sensor_.readSpectrum(raw, norm) && raw.clear >= Config::MIN_CLEAR_COUNTS) {
                SorterMath::MatchResult m = sensor_.classify(norm);
                ring_.setAtMeasure(static_cast<int8_t>(m.bin));
                recordMeasurement(norm, raw.clear, m);
                Serial.printf("[MEASURE] Bin %2u (%s) | dist=%.3f cos=%.3f | CLR=%u | N=%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f\n",
                              m.bin, m.matchedName, m.euclideanDist, m.cosineSim, raw.clear,
                              norm[0], norm[1], norm[2], norm[3], norm[4], norm[5], norm[6], norm[7]);
            } else {
                ring_.setAtMeasure(SorterMath::WheelRingBuffer::EMPTY);
            }
            state_ = SorterState::FEEDING;
            stateEnteredMs_ = millis();
            break;
        }
    }
}

void SorterFsm::printStatus() const {
    Serial.printf("=== Hama Sorter v%s ===\n", Config::FW_VERSION);
    Serial.printf("  State:      %s (in-flight pockets: %u)\n", getStateName(), ring_.inFlightCount());
    Serial.printf("  Position:   X=%.2f mm, Y=%.2f mm (homed=%s, offset=%.2f,%.2f)\n",
                  motion_.getPosX(), motion_.getPosY(), motion_.isHomed() ? "YES" : "NO",
                  motion_.getHomeOffsetX(), motion_.getHomeOffsetY());
    Serial.printf("  Bowl SPWM:  %s | %.1f Hz | target=%.0f%% eff=%.0f%% %s\n",
                  bowl_.isRunning() ? "ON" : "OFF",
                  bowl_.getFreqHz(), bowl_.getTargetAmpPct(), bowl_.getEffectiveAmpPct(),
                  bowl_.isThrottled() ? "(THROTTLED)" : "");
    Serial.printf("  Feed IR:    raw=%ld base=%ld rate=%.1f/s idle=%lu ms esc=%u\n",
                  static_cast<long>(feed_.raw()), static_cast<long>(feed_.baseline()),
                  feed_.beadRateHz(), static_cast<unsigned long>(feed_.idleMs()),
                  escalator_.level());
    Serial.printf("  Sorted:     total=%lu | unknown(bin %u)=%lu | jam_recoveries=%lu\n",
                  static_cast<unsigned long>(totalSorted_), Config::UNKNOWN_BIN,
                  static_cast<unsigned long>(unknownCount_),
                  static_cast<unsigned long>(motion_.getJamRecoveries()));
    bool anyBin = false;
    for (uint8_t b = 0; b < Config::BIN_COUNT; ++b) {
        if (binCounts_[b] > 0) {
            if (!anyBin) { Serial.print("  Per-bin:   "); anyBin = true; }
            Serial.printf(" [%u]=%lu", b, static_cast<unsigned long>(binCounts_[b]));
        }
    }
    if (anyBin) Serial.println();
}
