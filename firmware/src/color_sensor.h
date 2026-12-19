#pragma once
#include <stdint.h>
#include <Adafruit_AS7341.h>
#include <Preferences.h>
#include "sorter_math.h"

class ColorSensor {
public:
    bool begin();
    bool isInitialized() const { return initialized_; }

    void setLed(bool on);
    bool isLedOn() const { return ledOn_; }

    // Debounced ITR8307 IR bead-presence gate (active LOW when bead reflects IR)
    bool isBeadAtGate();
    bool isBeadAtGateRaw() const;

    // Turns on Cree 5000K LEDs, reads AS7341, turns LEDs off immediately
    bool readSpectrum(SorterMath::SpectralRaw& rawOut, float normOut[8]);

    SorterMath::MatchResult classify(const float norm[8]) const;

    // Calibrate a bin by averaging 5 samples of a bead in the pocket and saving to NVS
    bool calibrateBin(uint8_t bin, const char* name, float avgNormOut[8]);
    void clearAllProfiles();
    void printProfiles() const;
    const SorterMath::ColorProfile& getProfile(uint8_t bin) const {
        return profiles_[bin < Config::BIN_COUNT ? bin : Config::UNKNOWN_BIN];
    }

    void  setMatchThreshold(float thresh);
    float getMatchThreshold() const { return matchThreshold_; }

    bool diagPrint();

private:
    void loadProfilesFromNvs();
    void saveProfileToNvs(uint8_t bin);

    Adafruit_AS7341 as7341_;
    Preferences     prefs_;

    bool initialized_ = false;
    bool ledOn_ = false;

    // Debounce state for ITR8307
    bool     lastGateRaw_ = false;
    bool     gateStable_ = false;
    uint32_t lastGateChangeMs_ = 0;

    float matchThreshold_ = Config::DEFAULT_MATCH_THRESHOLD;
    SorterMath::ColorProfile profiles_[Config::BIN_COUNT]{};
};
