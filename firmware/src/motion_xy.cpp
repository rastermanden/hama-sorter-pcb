#include "motion_xy.h"
#include <Arduino.h>
#include <math.h>
#include "pins.h"
#include "config.h"

MotionXY::MotionXY()
    : tmcX_(&Serial1, Config::TMC_R_SENSE, Pins::TMC_ADDR_X),
      tmcY_(&Serial1, Config::TMC_R_SENSE, Pins::TMC_ADDR_Y),
      tmcFeed_(&Serial1, Config::TMC_R_SENSE, Pins::TMC_ADDR_FEED) {}

void MotionXY::begin() {
    pinMode(Pins::X_STEP, OUTPUT);
    pinMode(Pins::X_DIR, OUTPUT);
    pinMode(Pins::X_EN, OUTPUT);
    pinMode(Pins::Y_STEP, OUTPUT);
    pinMode(Pins::Y_DIR, OUTPUT);
    pinMode(Pins::Y_EN, OUTPUT);
    pinMode(Pins::FEED_STEP, OUTPUT);
    pinMode(Pins::FEED_DIR, OUTPUT);
    pinMode(Pins::FEED_EN, OUTPUT);

    // Endstops have external 10k pull-up + 100nF debounce on PCB (active LOW)
    pinMode(Pins::X_END, INPUT_PULLUP);
    pinMode(Pins::Y_END, INPUT_PULLUP);
    pinMode(Pins::WHEEL_HOME, INPUT_PULLUP);

    enableAll(false);

    // Load saved home offset from NVS
    prefs_.begin("hama_motion", false);
    homeOffsetX_ = prefs_.getFloat("hx", Config::DEFAULT_HOME_X_MM);
    homeOffsetY_ = prefs_.getFloat("hy", Config::DEFAULT_HOME_Y_MM);
    prefs_.end();

    // Initialize shared single-wire TMC2209 PDN_UART bus
    Serial1.begin(115200, SERIAL_8N1, Pins::TMC_UART_RX, Pins::TMC_UART_TX);
    delay(20);

    configureDriver(tmcX_, Config::TMC_X_MA, false);
    configureDriver(tmcY_, Config::TMC_Y_MA, false);
    configureDriver(tmcFeed_, Config::TMC_FEED_MA, true);

    enableAll(true);
}

void MotionXY::configureDriver(TMC2209Stepper& drv, uint16_t rmsMa, bool enableStallGuard) {
    drv.begin();
    drv.toff(4);
    drv.blank_time(24);
    drv.rms_current(rmsMa, Config::TMC_HOLD_MULT);
    drv.microsteps(Config::MICROSTEPS);
    drv.en_spreadCycle(false); // StealthChop quiet operation
    drv.pwm_autoscale(true);
    drv.pwm_autograd(true);
    drv.TPWMTHRS(0);
    if (enableStallGuard) {
        drv.TCOOLTHRS(0xFFFFF); // Enable StallGuard4 at all stepping speeds
        drv.SGTHRS(Config::TMC_FEED_SGTHRS);
    }
}

void MotionXY::enableAll(bool enable) {
    // TMC2209 EN is active LOW
    uint8_t lvl = enable ? LOW : HIGH;
    digitalWrite(Pins::X_EN, lvl);
    digitalWrite(Pins::Y_EN, lvl);
    digitalWrite(Pins::FEED_EN, lvl);
}

bool MotionXY::isXEndTriggered() const      { return digitalRead(Pins::X_END) == LOW; }
bool MotionXY::isYEndTriggered() const      { return digitalRead(Pins::Y_END) == LOW; }
bool MotionXY::isWheelHomeTriggered() const { return digitalRead(Pins::WHEEL_HOME) == LOW; }

void MotionXY::setHomeOffset(float xMm, float yMm) {
    homeOffsetX_ = xMm;
    homeOffsetY_ = yMm;
    prefs_.begin("hama_motion", false);
    prefs_.putFloat("hx", homeOffsetX_);
    prefs_.putFloat("hy", homeOffsetY_);
    prefs_.end();
}

void MotionXY::stepAxisRaw(uint8_t stepPin, uint8_t dirPin, bool dirHigh, uint32_t steps, uint32_t stepDelayUs) {
    digitalWrite(dirPin, dirHigh ? HIGH : LOW);
    delayMicroseconds(5);
    for (uint32_t i = 0; i < steps; ++i) {
        digitalWrite(stepPin, HIGH);
        delayMicroseconds(3);
        digitalWrite(stepPin, LOW);
        delayMicroseconds(stepDelayUs);
        if ((i & 0x3F) == 0) yield();
    }
}

bool MotionXY::homeX() {
    enableAll(true);
    const uint32_t maxSteps = static_cast<uint32_t>((Config::X_MAX_TRAVEL_MM + 15.0f) * Config::XY_STEPS_PER_MM);
    const uint32_t fastUs = static_cast<uint32_t>(1000000.0f / (Config::XY_HOME_SPEED_MMS * Config::XY_STEPS_PER_MM));

    digitalWrite(Pins::X_DIR, LOW); // Move toward X_END (0)
    delayMicroseconds(10);
    uint32_t count = 0;
    while (!isXEndTriggered() && count < maxSteps) {
        digitalWrite(Pins::X_STEP, HIGH);
        delayMicroseconds(3);
        digitalWrite(Pins::X_STEP, LOW);
        delayMicroseconds(fastUs);
        if ((++count & 0x3F) == 0) yield();
    }
    if (!isXEndTriggered()) return false;

    // Back off 4 mm and slow re-touch
    stepAxisRaw(Pins::X_STEP, Pins::X_DIR, true, static_cast<uint32_t>(4.0f * Config::XY_STEPS_PER_MM), fastUs);
    delay(30);
    digitalWrite(Pins::X_DIR, LOW);
    delayMicroseconds(10);
    count = 0;
    while (!isXEndTriggered() && count < static_cast<uint32_t>(8.0f * Config::XY_STEPS_PER_MM)) {
        digitalWrite(Pins::X_STEP, HIGH);
        delayMicroseconds(3);
        digitalWrite(Pins::X_STEP, LOW);
        delayMicroseconds(fastUs * 3);
        if ((++count & 0x1F) == 0) yield();
    }
    if (!isXEndTriggered()) return false;

    posX_ = 0.0f;
    return true;
}

bool MotionXY::homeY() {
    enableAll(true);
    const uint32_t maxSteps = static_cast<uint32_t>((Config::Y_MAX_TRAVEL_MM + 15.0f) * Config::XY_STEPS_PER_MM);
    const uint32_t fastUs = static_cast<uint32_t>(1000000.0f / (Config::XY_HOME_SPEED_MMS * Config::XY_STEPS_PER_MM));

    digitalWrite(Pins::Y_DIR, LOW); // Move toward Y_END (0)
    delayMicroseconds(10);
    uint32_t count = 0;
    while (!isYEndTriggered() && count < maxSteps) {
        digitalWrite(Pins::Y_STEP, HIGH);
        delayMicroseconds(3);
        digitalWrite(Pins::Y_STEP, LOW);
        delayMicroseconds(fastUs);
        if ((++count & 0x3F) == 0) yield();
    }
    if (!isYEndTriggered()) return false;

    // Back off 4 mm and slow re-touch
    stepAxisRaw(Pins::Y_STEP, Pins::Y_DIR, true, static_cast<uint32_t>(4.0f * Config::XY_STEPS_PER_MM), fastUs);
    delay(30);
    digitalWrite(Pins::Y_DIR, LOW);
    delayMicroseconds(10);
    count = 0;
    while (!isYEndTriggered() && count < static_cast<uint32_t>(8.0f * Config::XY_STEPS_PER_MM)) {
        digitalWrite(Pins::Y_STEP, HIGH);
        delayMicroseconds(3);
        digitalWrite(Pins::Y_STEP, LOW);
        delayMicroseconds(fastUs * 3);
        if ((++count & 0x1F) == 0) yield();
    }
    if (!isYEndTriggered()) return false;

    posY_ = 0.0f;
    return true;
}

bool MotionXY::homeWheel() {
    enableAll(true);
    const uint32_t maxSteps = Config::WHEEL_STEPS_PER_REV + 200;
    digitalWrite(Pins::FEED_DIR, HIGH); // Clockwise forward
    delayMicroseconds(10);
    uint32_t count = 0;
    while (!isWheelHomeTriggered() && count < maxSteps) {
        digitalWrite(Pins::FEED_STEP, HIGH);
        delayMicroseconds(3);
        digitalWrite(Pins::FEED_STEP, LOW);
        delayMicroseconds(Config::WHEEL_STEP_US * 2);
        if ((++count & 0x3F) == 0) yield();
    }
    wheelAcc_.reset();
    return isWheelHomeTriggered();
}

bool MotionXY::homeAll() {
    bool okX = homeX();
    bool okY = homeY();
    bool okW = homeWheel();
    homed_ = okX && okY;
    return okX && okY && okW;
}

bool MotionXY::moveToMM(float xMm, float yMm) {
    if (xMm < 0.0f || xMm > Config::X_MAX_TRAVEL_MM ||
        yMm < 0.0f || yMm > Config::Y_MAX_TRAVEL_MM) {
        return false;
    }

    int32_t curXSteps = lroundf(posX_ * Config::XY_STEPS_PER_MM);
    int32_t curYSteps = lroundf(posY_ * Config::XY_STEPS_PER_MM);
    int32_t tgtXSteps = lroundf(xMm * Config::XY_STEPS_PER_MM);
    int32_t tgtYSteps = lroundf(yMm * Config::XY_STEPS_PER_MM);

    int32_t dx = tgtXSteps - curXSteps;
    int32_t dy = tgtYSteps - curYSteps;
    uint32_t ax = static_cast<uint32_t>(abs(dx));
    uint32_t ay = static_cast<uint32_t>(abs(dy));
    uint32_t major = (ax > ay) ? ax : ay;
    if (major == 0) return true;

    digitalWrite(Pins::X_DIR, (dx >= 0) ? HIGH : LOW);
    digitalWrite(Pins::Y_DIR, (dy >= 0) ? HIGH : LOW);
    delayMicroseconds(5);

    // Bresenham coordinated XY motion with smooth trapezoidal ramp
    const uint32_t minUs = static_cast<uint32_t>(1000000.0f / (Config::XY_MAX_SPEED_MMS * Config::XY_STEPS_PER_MM));
    const uint32_t startUs = minUs * 4;
    const uint32_t rampSteps = (major / 4 < 400) ? (major / 4) : 400;

    int32_t errX = static_cast<int32_t>(major / 2);
    int32_t errY = static_cast<int32_t>(major / 2);

    for (uint32_t i = 0; i < major; ++i) {
        bool stepX = false;
        bool stepY = false;
        errX -= static_cast<int32_t>(ax);
        if (errX < 0) {
            errX += static_cast<int32_t>(major);
            stepX = true;
        }
        errY -= static_cast<int32_t>(ay);
        if (errY < 0) {
            errY += static_cast<int32_t>(major);
            stepY = true;
        }

        if (stepX) digitalWrite(Pins::X_STEP, HIGH);
        if (stepY) digitalWrite(Pins::Y_STEP, HIGH);
        delayMicroseconds(3);
        if (stepX) digitalWrite(Pins::X_STEP, LOW);
        if (stepY) digitalWrite(Pins::Y_STEP, LOW);

        uint32_t delayUs = minUs;
        if (rampSteps > 0) {
            if (i < rampSteps) {
                delayUs = startUs - ((startUs - minUs) * i) / rampSteps;
            } else if (i > major - rampSteps) {
                uint32_t rem = major - i;
                delayUs = startUs - ((startUs - minUs) * rem) / rampSteps;
            }
        }
        delayMicroseconds(delayUs);
        if ((i & 0x7F) == 0) yield();
    }

    posX_ = static_cast<float>(tgtXSteps) / Config::XY_STEPS_PER_MM;
    posY_ = static_cast<float>(tgtYSteps) / Config::XY_STEPS_PER_MM;
    return true;
}

bool MotionXY::moveToBin(uint8_t bin) {
    SorterMath::BinCoord c = SorterMath::computeBinCoord(bin, homeOffsetX_, homeOffsetY_);
    if (!c.valid) return false;
    return moveToMM(c.x_mm, c.y_mm);
}

void MotionXY::unjamWheelPulse() {
    // 15 deg reverse pulse to release wedged bead, then gentle forward return
    stepAxisRaw(Pins::FEED_STEP, Pins::FEED_DIR, false, Config::WHEEL_UNJAM_STEPS, Config::WHEEL_STEP_US * 2);
    delay(40);
    stepAxisRaw(Pins::FEED_STEP, Pins::FEED_DIR, true, Config::WHEEL_UNJAM_STEPS, Config::WHEEL_STEP_US * 2);
    delay(20);
}

WheelStepResult MotionXY::stepWheelOnePocket() {
    const uint32_t targetSteps = wheelAcc_.nextPocketSteps();
    uint32_t completedSteps = 0;
    uint8_t retries = 0;

    while (completedSteps < targetSteps) {
        digitalWrite(Pins::FEED_DIR, HIGH);
        delayMicroseconds(5);
        bool stalled = false;

        while (completedSteps < targetSteps) {
            digitalWrite(Pins::FEED_STEP, HIGH);
            delayMicroseconds(3);
            digitalWrite(Pins::FEED_STEP, LOW);
            delayMicroseconds(Config::WHEEL_STEP_US);
            ++completedSteps;

            // Poll TMC2209 StallGuard4 over UART every 48 steps (skip initial 48 accel steps)
            if (completedSteps >= 48 && (completedSteps % 48) == 0) {
                uint16_t sg = tmcFeed_.SG_RESULT();
                if (sg > 0 && sg < Config::TMC_FEED_SG_MIN) {
                    stalled = true;
                    break;
                }
                yield();
            }
        }

        if (!stalled) {
            return (retries == 0) ? WheelStepResult::OK : WheelStepResult::UNJAMMED_OK;
        }

        if (++retries > Config::WHEEL_MAX_UNJAM_RETRIES) {
            return WheelStepResult::JAMMED;
        }

        ++jamRecoveries_;
        // Reverse 15 deg to clear the jammed bead and subtract the backed-off steps
        uint32_t backSteps = (completedSteps < Config::WHEEL_UNJAM_STEPS)
                                 ? completedSteps
                                 : Config::WHEEL_UNJAM_STEPS;
        stepAxisRaw(Pins::FEED_STEP, Pins::FEED_DIR, false, backSteps, Config::WHEEL_STEP_US * 2);
        completedSteps -= backSteps;
        delay(50);
    }

    return WheelStepResult::OK;
}

void MotionXY::printTmcDiagnostics() {
    struct Entry { const char* name; uint8_t addr; TMC2209Stepper* drv; };
    Entry list[3] = {
        {"X",    Pins::TMC_ADDR_X,    &tmcX_},
        {"Y",    Pins::TMC_ADDR_Y,    &tmcY_},
        {"FEED", Pins::TMC_ADDR_FEED, &tmcFeed_},
    };
    for (auto& e : list) {
        uint8_t conn = e.drv->test_connection();
        uint8_t ver  = e.drv->version();
        uint8_t ifc  = e.drv->IFCNT();
        uint16_t sg  = e.drv->SG_RESULT();
        Serial.printf("  TMC2209 %-4s (addr %u): %s | ver=0x%02X | IFCNT=%u | SG_RESULT=%u\n",
                      e.name, e.addr, (conn == 0 ? "OK" : "ERR"), ver, ifc, sg);
    }
}
