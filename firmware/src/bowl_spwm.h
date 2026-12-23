#pragma once
#include <stdint.h>
#include <esp_timer.h>
#include "sorter_math.h"

class BowlSpwm {
public:
    void begin();
    void setParams(float freqHz, float ampPct);
    void setFreq(float freqHz);          // Live frequency change; does not restart SPWM
    void shakeBurst(uint32_t ms);        // Full amplitude, then restore saved freq/amp
    void start();
    void stop();

    // Queue-full throttling: smoothly reduces amplitude when BEAD_GATE sees a bead waiting.
    void setQueueThrottled(bool throttled);

    bool  isRunning() const { return running_; }
    bool  isThrottled() const { return throttled_; }
    bool  isShaking() const { return shaking_; }
    float getFreqHz() const { return freqHz_; }
    float getTargetAmpPct() const { return targetAmpPct_; }
    float getEffectiveAmpPct() const { return currentAmpFrac_ * 100.0f; }

private:
    static void timerCallback(void* arg);
    void onTick();

    SorterMath::SpwmLut lut_;
    esp_timer_handle_t  timer_ = nullptr;

    volatile bool     running_ = false;
    volatile bool     throttled_ = false;
    volatile bool     shaking_ = false;
    volatile float    freqHz_ = 80.0f;
    volatile float    targetAmpPct_ = 45.0f;
    volatile float    currentAmpFrac_ = 0.0f;
    volatile uint32_t phase_ = 0;
    volatile uint32_t phaseInc_ = 0;

    float    savedShakeFreqHz_ = 80.0f;
    float    savedShakeAmpPct_ = 45.0f;
    uint32_t shakeUntilMs_ = 0;

    static constexpr uint8_t  LEDC_CH_IN1 = 0;
    static constexpr uint8_t  LEDC_CH_IN2 = 1;
    static constexpr uint32_t TICK_HZ     = 5000; // 200 us update period (~41-83 pts/cycle)
    static constexpr uint16_t MAX_DUTY    = (1U << 10) - 1; // 1023
};
