#pragma once
#include <stdint.h>
#include <TMCStepper.h>
#include <Preferences.h>
#include "sorter_math.h"

enum class WheelStepResult : uint8_t {
    OK = 0,
    UNJAMMED_OK = 1,
    JAMMED = 2
};

class MotionXY {
public:
    MotionXY();
    void begin();

    void enableAll(bool enable);
    bool homeAll();
    bool homeX();
    bool homeY();
    bool homeWheel();

    bool moveToMM(float xMm, float yMm);
    bool moveToBin(uint8_t bin);

    WheelStepResult stepWheelOnePocket();
    void unjamWheelPulse();

    // Endstop live states (true = triggered / active LOW)
    bool isXEndTriggered() const;
    bool isYEndTriggered() const;
    bool isWheelHomeTriggered() const;

    // Persistent home offset (NVS)
    void  setHomeOffset(float xMm, float yMm);
    float getHomeOffsetX() const { return homeOffsetX_; }
    float getHomeOffsetY() const { return homeOffsetY_; }

    float getPosX() const { return posX_; }
    float getPosY() const { return posY_; }
    bool  isHomed() const { return homed_; }
    uint32_t getJamRecoveries() const { return jamRecoveries_; }

    void printTmcDiagnostics();

private:
    void configureDriver(TMC2209Stepper& drv, uint16_t rmsMa, bool enableStallGuard);
    void stepAxisRaw(uint8_t stepPin, uint8_t dirPin, bool dirHigh, uint32_t steps, uint32_t stepDelayUs);

    TMC2209Stepper tmcX_;
    TMC2209Stepper tmcY_;
    TMC2209Stepper tmcFeed_;
    Preferences    prefs_;

    SorterMath::WheelStepAccumulator wheelAcc_;

    float    homeOffsetX_ = Config::DEFAULT_HOME_X_MM;
    float    homeOffsetY_ = Config::DEFAULT_HOME_Y_MM;
    float    posX_ = 0.0f;
    float    posY_ = 0.0f;
    bool     homed_ = false;
    uint32_t jamRecoveries_ = 0;
};
