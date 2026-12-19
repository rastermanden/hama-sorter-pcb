#include "color_sensor.h"
#include <Arduino.h>
#include <Wire.h>
#include <string.h>
#include "pins.h"
#include "config.h"

bool ColorSensor::begin() {
    pinMode(Pins::LED_EN, OUTPUT);
    digitalWrite(Pins::LED_EN, LOW);
    ledOn_ = false;

    // ITR8307 collector has 10k pull-up on sensor-board (active LOW)
    pinMode(Pins::BEAD_GATE, INPUT_PULLUP);
    gateStable_ = isBeadAtGateRaw();
    lastGateRaw_ = gateStable_;
    lastGateChangeMs_ = millis();

    Wire.begin(Pins::I2C_SDA, Pins::I2C_SCL, Config::I2C_CLOCK_HZ);
    initialized_ = as7341_.begin(Config::AS7341_I2C_ADDR, &Wire);
    if (initialized_) {
        // ~50 ms integration time, 64x gain for crisp SNR inside mat-black dark chamber
        as7341_.setATIME(29);
        as7341_.setASTEP(599);
        as7341_.setGain(AS7341_GAIN_64X);
    }

    loadProfilesFromNvs();
    return initialized_;
}

void ColorSensor::setLed(bool on) {
    ledOn_ = on;
    digitalWrite(Pins::LED_EN, on ? HIGH : LOW);
}

bool ColorSensor::isBeadAtGateRaw() const {
    return digitalRead(Pins::BEAD_GATE) == LOW;
}

bool ColorSensor::isBeadAtGate() {
    bool raw = isBeadAtGateRaw();
    uint32_t now = millis();
    if (raw != lastGateRaw_) {
        lastGateRaw_ = raw;
        lastGateChangeMs_ = now;
    } else if ((now - lastGateChangeMs_) >= Config::BEAD_GATE_DEBOUNCE_MS) {
        gateStable_ = raw;
    }
    return gateStable_;
}

bool ColorSensor::readSpectrum(SorterMath::SpectralRaw& rawOut, float normOut[8]) {
    if (!initialized_) return false;

    bool prevLed = ledOn_;
    if (!prevLed) {
        setLed(true);
        delay(Config::LED_SETTLE_MS);
    }

    bool ok = as7341_.readAllChannels();

    if (!prevLed) {
        setLed(false);
    }

    if (!ok) return false;

    rawOut.ch[0] = as7341_.getChannel(AS7341_CHANNEL_415nm_F1);
    rawOut.ch[1] = as7341_.getChannel(AS7341_CHANNEL_445nm_F2);
    rawOut.ch[2] = as7341_.getChannel(AS7341_CHANNEL_480nm_F3);
    rawOut.ch[3] = as7341_.getChannel(AS7341_CHANNEL_515nm_F4);
    rawOut.ch[4] = as7341_.getChannel(AS7341_CHANNEL_555nm_F5);
    rawOut.ch[5] = as7341_.getChannel(AS7341_CHANNEL_590nm_F6);
    rawOut.ch[6] = as7341_.getChannel(AS7341_CHANNEL_630nm_F7);
    rawOut.ch[7] = as7341_.getChannel(AS7341_CHANNEL_680nm_F8);
    rawOut.clear = as7341_.getChannel(AS7341_CHANNEL_CLEAR);
    rawOut.nir   = as7341_.getChannel(AS7341_CHANNEL_NIR);

    return SorterMath::normalizeSpectrum(rawOut, normOut);
}

SorterMath::MatchResult ColorSensor::classify(const float norm[8]) const {
    return SorterMath::classifySpectrum(norm, profiles_, Config::BIN_COUNT, matchThreshold_, Config::UNKNOWN_BIN);
}

bool ColorSensor::calibrateBin(uint8_t bin, const char* name, float avgNormOut[8]) {
    if (bin >= Config::BIN_COUNT || !initialized_) return false;

    float accum[8] = {0};
    constexpr int SAMPLES = 5;
    for (int s = 0; s < SAMPLES; ++s) {
        SorterMath::SpectralRaw raw{};
        float norm[8] = {0};
        if (!readSpectrum(raw, norm)) return false;
        for (int i = 0; i < 8; ++i) accum[i] += norm[i];
        delay(20);
    }

    float sumSq = 0.0f;
    for (int i = 0; i < 8; ++i) {
        accum[i] /= static_cast<float>(SAMPLES);
        sumSq += accum[i] * accum[i];
    }
    float invL2 = (sumSq > 1e-12f) ? (1.0f / sqrtf(sumSq)) : 1.0f;

    profiles_[bin].bin = bin;
    profiles_[bin].valid = true;
    strncpy(profiles_[bin].name, (name && name[0]) ? name : "COLOR", sizeof(profiles_[bin].name) - 1);
    profiles_[bin].name[sizeof(profiles_[bin].name) - 1] = '\0';
    for (int i = 0; i < 8; ++i) {
        profiles_[bin].norm[i] = accum[i] * invL2;
        if (avgNormOut) avgNormOut[i] = profiles_[bin].norm[i];
    }

    saveProfileToNvs(bin);
    return true;
}

void ColorSensor::loadProfilesFromNvs() {
    for (uint8_t b = 0; b < Config::BIN_COUNT; ++b) {
        profiles_[b].bin = b;
        profiles_[b].valid = false;
        profiles_[b].name[0] = '\0';
    }

    prefs_.begin("hama_cal", true);
    matchThreshold_ = prefs_.getFloat("thresh", Config::DEFAULT_MATCH_THRESHOLD);
    for (uint8_t b = 0; b < Config::BIN_COUNT; ++b) {
        char key[8];
        snprintf(key, sizeof(key), "p%02u", b);
        if (prefs_.getBytesLength(key) == sizeof(SorterMath::ColorProfile)) {
            prefs_.getBytes(key, &profiles_[b], sizeof(SorterMath::ColorProfile));
        }
    }
    prefs_.end();
}

void ColorSensor::saveProfileToNvs(uint8_t bin) {
    char key[8];
    snprintf(key, sizeof(key), "p%02u", bin);
    prefs_.begin("hama_cal", false);
    prefs_.putBytes(key, &profiles_[bin], sizeof(SorterMath::ColorProfile));
    prefs_.end();
}

void ColorSensor::setMatchThreshold(float thresh) {
    matchThreshold_ = thresh;
    prefs_.begin("hama_cal", false);
    prefs_.putFloat("thresh", matchThreshold_);
    prefs_.end();
}

void ColorSensor::clearAllProfiles() {
    prefs_.begin("hama_cal", false);
    prefs_.clear();
    prefs_.end();
    loadProfilesFromNvs();
}

void ColorSensor::printProfiles() const {
    uint8_t count = 0;
    for (uint8_t b = 0; b < Config::BIN_COUNT; ++b) {
        if (!profiles_[b].valid) continue;
        ++count;
        Serial.printf("  Bin %2u (%-12s): [%.3f %.3f %.3f %.3f %.3f %.3f %.3f %.3f]\n",
                      b, profiles_[b].name,
                      profiles_[b].norm[0], profiles_[b].norm[1], profiles_[b].norm[2], profiles_[b].norm[3],
                      profiles_[b].norm[4], profiles_[b].norm[5], profiles_[b].norm[6], profiles_[b].norm[7]);
    }
    Serial.printf("Total calibrated color profiles: %u / %u (threshold=%.3f)\n",
                  count, Config::BIN_COUNT, matchThreshold_);
}

bool ColorSensor::diagPrint() {
    Serial.println("  I2C scan (SDA=IO9, SCL=IO10):");
    uint8_t found = 0;
    for (uint8_t addr = 1; addr < 127; ++addr) {
        Wire.beginTransmission(addr);
        if (Wire.endTransmission() == 0) {
            Serial.printf("    Found I2C device at 0x%02X%s\n",
                          addr, (addr == Config::AS7341_I2C_ADDR ? " (AS7341)" : ""));
            ++found;
        }
    }
    if (found == 0) Serial.println("    (no I2C devices found)");

    // Read AS7341 WHO_AM_I / ID register (0x92, upper 6 bits = 0x09)
    Wire.beginTransmission(Config::AS7341_I2C_ADDR);
    Wire.write(0x92);
    uint8_t id = 0;
    if (Wire.endTransmission(false) == 0 && Wire.requestFrom(Config::AS7341_I2C_ADDR, (uint8_t)1) == 1) {
        id = Wire.read();
    }
    Serial.printf("  AS7341 init=%s | ID reg 0x92 = 0x%02X (part=0x%02X, expected 0x09)\n",
                  initialized_ ? "OK" : "FAIL", id, (id >> 2) & 0x3F);
    Serial.printf("  ITR8307 BEAD_GATE (IO12): %s\n", isBeadAtGateRaw() ? "BEAD_PRESENT (LOW)" : "EMPTY (HIGH)");
    return initialized_;
}
