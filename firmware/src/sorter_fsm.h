#pragma once
#include <stdint.h>
#include "bowl_spwm.h"
#include "motion_xy.h"
#include "color_sensor.h"
#include "sorter_math.h"

enum class SorterState : uint8_t {
    IDLE = 0,
    HOMING,
    FEEDING,
    MEASURING,
    MOVING_XY,
    DROPPING,
    PAUSED_JAM,
    ERROR
};

class SorterFsm {
public:
    SorterFsm(BowlSpwm& bowl, MotionXY& motion, ColorSensor& sensor);

    void start();
    void stop();
    void tick();

    SorterState getState() const { return state_; }
    const char* getStateName() const;

    uint32_t getTotalSorted() const { return totalSorted_; }
    uint32_t getUnknownCount() const { return unknownCount_; }
    uint32_t getBinCount(uint8_t bin) const { return (bin < Config::BIN_COUNT) ? binCounts_[bin] : 0; }
    uint8_t  getInFlightCount() const { return ring_.inFlightCount(); }
    float    getBeadsPerMin() const;

    void recordMeasurement(const float norm[8], uint16_t clearVal, const SorterMath::MatchResult& match);
    bool hasLastMeasurement() const { return hasLastMeas_; }
    const float* getLastNorm() const { return lastNorm_; }
    uint16_t getLastClear() const { return lastClear_; }
    const SorterMath::MatchResult& getLastMatch() const { return lastMatch_; }

    uint32_t getDropSeq() const { return dropSeq_; }
    int8_t   getLastDropBin() const { return lastDropBin_; }

    void printStatus() const;

private:
    BowlSpwm&    bowl_;
    MotionXY&    motion_;
    ColorSensor& sensor_;

    SorterMath::WheelRingBuffer ring_;
    SorterState state_ = SorterState::IDLE;

    uint32_t stateEnteredMs_ = 0;
    int8_t   pendingDropBin_ = SorterMath::WheelRingBuffer::EMPTY;

    uint32_t totalSorted_ = 0;
    uint32_t unknownCount_ = 0;
    uint32_t binCounts_[Config::BIN_COUNT]{};

    static constexpr uint8_t DROP_HIST_SIZE = 64;
    uint32_t dropTimesMs_[DROP_HIST_SIZE]{};
    uint8_t  dropHistHead_ = 0;
    uint8_t  dropHistCount_ = 0;
    uint32_t dropSeq_ = 0;
    int8_t   lastDropBin_ = -1;

    bool                    hasLastMeas_ = false;
    float                   lastNorm_[8]{};
    uint16_t                lastClear_ = 0;
    SorterMath::MatchResult lastMatch_{};
};
