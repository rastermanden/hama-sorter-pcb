#include "sorter_fsm.h"
#include <Arduino.h>
#include "config.h"

SorterFsm::SorterFsm(BowlSpwm& bowl, MotionXY& motion, ColorSensor& sensor)
    : bowl_(bowl), motion_(motion), sensor_(sensor) {}

const char* SorterFsm::getStateName() const {
    switch (state_) {
        case SorterState::IDLE:       return "IDLE";
        case SorterState::HOMING:     return "HOMING";
        case SorterState::FEEDING:    return "FEEDING";
        case SorterState::MEASURING:  return "MEASURING";
        case SorterState::MOVING_XY:  return "MOVING_XY";
        case SorterState::DROPPING:   return "DROPPING";
        case SorterState::PAUSED_JAM: return "PAUSED_JAM";
        case SorterState::ERROR:      return "ERROR";
    }
    return "UNKNOWN";
}

void SorterFsm::start() {
    if (state_ != SorterState::IDLE && state_ != SorterState::PAUSED_JAM) return;
    if (!sensor_.isInitialized()) {
        Serial.println("[FSM] ERROR: AS7341 not initialized — run 'diag' first.");
        state_ = SorterState::ERROR;
        return;
    }
    if (!motion_.isHomed()) {
        state_ = SorterState::HOMING;
    } else {
        bowl_.start();
        state_ = SorterState::FEEDING;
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
    // Live queue-full throttling for the bowl feeder whenever running
    bool beadWaiting = sensor_.isBeadAtGate();
    bowl_.setQueueThrottled(beadWaiting);

    switch (state_) {
        case SorterState::IDLE:
        case SorterState::PAUSED_JAM:
        case SorterState::ERROR:
            return;

        case SorterState::HOMING: {
            Serial.println("[FSM] Homing X, Y, WHEEL...");
            if (!motion_.homeAll()) {
                Serial.println("[FSM] Homing failed! Check endstops (run 'diag').");
                state_ = SorterState::ERROR;
                return;
            }
            ring_.reset();
            bowl_.start();
            state_ = SorterState::FEEDING;
            stateEnteredMs_ = millis();
            break;
        }

        case SorterState::FEEDING: {
            // Only advance if a bead is waiting at the IR gate OR there are beads already in flight to flush
            if (!beadWaiting && ring_.inFlightCount() == 0) {
                return;
            }
            // Check which bead sits at 5:00 and will drop into 6:00 on the next pocket advance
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
            // Advance bead wheel 1 pocket (30 deg):
            //   - Pocket at 5:00 moves into 6:00 and drops into the positioned XY bin
            //   - Pocket at 2:00/2:40 moves into 3:00 measurement station
            WheelStepResult res = motion_.stepWheelOnePocket();
            if (res == WheelStepResult::JAMMED) {
                bowl_.stop();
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
                // Wait briefly for bead to finish falling through Ø6.8 mm chute before XY moves again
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
                Serial.printf("[MEASURE] Bin %2u (%s) | dist=%.3f cos=%.3f | CLR=%u\n",
                              m.bin, m.matchedName, m.euclideanDist, m.cosineSim, raw.clear);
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
