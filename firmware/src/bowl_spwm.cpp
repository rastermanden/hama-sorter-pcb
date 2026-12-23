#include "bowl_spwm.h"
#include <Arduino.h>
#include "pins.h"
#include "config.h"

void BowlSpwm::begin() {
    pinMode(Pins::COIL_IN1, OUTPUT);
    pinMode(Pins::COIL_IN2, OUTPUT);
    digitalWrite(Pins::COIL_IN1, LOW);
    digitalWrite(Pins::COIL_IN2, LOW);

    ledcSetup(LEDC_CH_IN1, Config::SPWM_CARRIER_HZ, Config::SPWM_PWM_BITS);
    ledcSetup(LEDC_CH_IN2, Config::SPWM_CARRIER_HZ, Config::SPWM_PWM_BITS);
    ledcAttachPin(Pins::COIL_IN1, LEDC_CH_IN1);
    ledcAttachPin(Pins::COIL_IN2, LEDC_CH_IN2);
    ledcWrite(LEDC_CH_IN1, 0);
    ledcWrite(LEDC_CH_IN2, 0);

    setParams(Config::SPWM_DEFAULT_FREQ_HZ, Config::SPWM_DEFAULT_AMP_PCT);

    esp_timer_create_args_t args{};
    args.callback = &BowlSpwm::timerCallback;
    args.arg = this;
    args.dispatch_method = ESP_TIMER_TASK;
    args.name = "bowl_spwm";
    esp_timer_create(&args, &timer_);
}

void BowlSpwm::setParams(float freqHz, float ampPct) {
    if (freqHz < Config::SPWM_MIN_FREQ_HZ) freqHz = Config::SPWM_MIN_FREQ_HZ;
    if (freqHz > Config::SPWM_MAX_FREQ_HZ) freqHz = Config::SPWM_MAX_FREQ_HZ;
    // Quantize frequency to 0.5 Hz steps
    freqHz = roundf(freqHz * 2.0f) * 0.5f;

    if (ampPct < 0.0f) ampPct = 0.0f;
    if (ampPct > Config::SPWM_MAX_AMP_PCT) ampPct = Config::SPWM_MAX_AMP_PCT;

    freqHz_ = freqHz;
    targetAmpPct_ = ampPct;
    // 32-bit DDS phase increment: freqHz * 2^32 / TICK_HZ
    double inc = (static_cast<double>(freqHz) * 4294967296.0) / static_cast<double>(TICK_HZ);
    phaseInc_ = static_cast<uint32_t>(inc);
}

void BowlSpwm::setFreq(float freqHz) {
    // Live DDS update only — timer stays running, phase is continuous.
    setParams(freqHz, shaking_ ? savedShakeAmpPct_ : targetAmpPct_);
    if (shaking_) {
        savedShakeFreqHz_ = freqHz_;
    }
}

void BowlSpwm::shakeBurst(uint32_t ms) {
    if (ms == 0) ms = Config::FEED_SHAKE_MS;
    if (!shaking_) {
        savedShakeFreqHz_ = freqHz_;
        savedShakeAmpPct_ = targetAmpPct_;
    }
    shaking_ = true;
    shakeUntilMs_ = millis() + ms;
    if (!running_) start();
}

void BowlSpwm::start() {
    if (running_) return;
    phase_ = 0;
    currentAmpFrac_ = 0.0f;
    running_ = true;
    if (timer_) {
        esp_timer_start_periodic(timer_, 1000000ULL / TICK_HZ); // 200 us
    }
}

void BowlSpwm::stop() {
    running_ = false;
    shaking_ = false;
    if (timer_) {
        esp_timer_stop(timer_);
    }
    currentAmpFrac_ = 0.0f;
    // DRV8870 coast / low-power sleep: both IN1=0 and IN2=0
    ledcWrite(LEDC_CH_IN1, 0);
    ledcWrite(LEDC_CH_IN2, 0);
}

void BowlSpwm::setQueueThrottled(bool throttled) {
    throttled_ = throttled;
}

void BowlSpwm::timerCallback(void* arg) {
    static_cast<BowlSpwm*>(arg)->onTick();
}

void BowlSpwm::onTick() {
    if (!running_) {
        ledcWrite(LEDC_CH_IN1, 0);
        ledcWrite(LEDC_CH_IN2, 0);
        return;
    }

    if (shaking_ && static_cast<int32_t>(millis() - shakeUntilMs_) >= 0) {
        shaking_ = false;
        freqHz_ = savedShakeFreqHz_;
        targetAmpPct_ = savedShakeAmpPct_;
        double inc = (static_cast<double>(freqHz_) * 4294967296.0) / static_cast<double>(TICK_HZ);
        phaseInc_ = static_cast<uint32_t>(inc);
    }

    float ampPct = shaking_ ? Config::SPWM_SHAKE_AMP_PCT : targetAmpPct_;
    float goalFrac = (ampPct / 100.0f) * ((throttled_ && !shaking_) ? Config::SPWM_THROTTLE_RATIO : 1.0f);
    // Soft-start & smooth throttle ramp (~400 ms full scale)
    constexpr float RAMP_STEP = 1.0f / (static_cast<float>(TICK_HZ) * (Config::SPWM_SOFTSTART_MS / 1000.0f));
    float cur = currentAmpFrac_;
    if (cur < goalFrac) {
        cur += RAMP_STEP;
        if (cur > goalFrac) cur = goalFrac;
    } else if (cur > goalFrac) {
        cur -= RAMP_STEP * 2.0f;
        if (cur < goalFrac) cur = goalFrac;
    }
    currentAmpFrac_ = cur;

    uint32_t ph = phase_ + phaseInc_;
    phase_ = ph;
    uint8_t idx = static_cast<uint8_t>(ph >> 24);
    int16_t sample = lut_.table[idx];

    SorterMath::HBridgeDuty d = SorterMath::mapBipolarDuty(sample, cur, MAX_DUTY);
    ledcWrite(LEDC_CH_IN1, d.in1);
    ledcWrite(LEDC_CH_IN2, d.in2);
}
