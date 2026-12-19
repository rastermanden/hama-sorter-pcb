#include "cli.h"
#include <Arduino.h>
#include <string.h>
#include <stdlib.h>
#include "config.h"

Cli::Cli(BowlSpwm& bowl, MotionXY& motion, ColorSensor& sensor, SorterFsm& fsm)
    : bowl_(bowl), motion_(motion), sensor_(sensor), fsm_(fsm) {}

void Cli::begin() {
    Serial.println();
    Serial.printf("Hama Midi Bead Color Sorter v%s (ESP32-S3-WROOM-1-N16R8)\n", Config::FW_VERSION);
    Serial.println("Type 'help' for commands.");
    Serial.print("> ");
}

void Cli::poll() {
    while (Serial.available() > 0) {
        char c = static_cast<char>(Serial.read());
        if (c == '\r') continue;
        if (c == '\n') {
            buf_[len_] = '\0';
            if (len_ > 0) {
                handleLine(buf_);
            }
            len_ = 0;
            Serial.print("> ");
        } else if (len_ + 1 < sizeof(buf_)) {
            buf_[len_++] = c;
        }
    }
}

void Cli::printHelp() {
    Serial.println("Commands:");
    Serial.println("  help                     Show this help");
    Serial.println("  status                   Show state, XY pos, SPWM, bin counters");
    Serial.println("  home                     Home X, Y and bead wheel");
    Serial.println("  bin <0..35>              Move XY directly to bin center");
    Serial.println("  offset <x_mm> <y_mm>     Set & save home offset to NVS");
    Serial.println("  bowl <freq_hz> <amp_pct> Start/tune bipolar SPWM (60-120 Hz, 0-90%)");
    Serial.println("  bowl off                 Stop bowl feeder (coast)");
    Serial.println("  wheel step               Advance bead wheel 1 pocket (30 deg)");
    Serial.println("  wheel unjam              Run 15 deg reverse auto-unjam pulse");
    Serial.println("  led <on|off>             Toggle Cree 5000K CRI90 LEDs");
    Serial.println("  read                     Read AS7341 raw + normalized spectrum & ITR8307");
    Serial.println("  cal <0..35> <name>       Measure 5 samples and save color profile to NVS");
    Serial.println("  cal list | cal clear     List or erase saved NVS color profiles");
    Serial.println("  start | stop             Start or pause automatic sorting");
    Serial.println("  diag                     Hardware smoke-test (I2C, AS7341, 3x TMC2209, endstops)");
}

void Cli::runDiag() {
    Serial.println("=== Hardware Diagnostics ===");
    sensor_.diagPrint();
    motion_.printTmcDiagnostics();
    Serial.printf("  Endstops: X_END(IO14)=%s | Y_END(IO21)=%s | WHEEL_HOME(IO47)=%s\n",
                  motion_.isXEndTriggered() ? "TRIGGERED" : "open",
                  motion_.isYEndTriggered() ? "TRIGGERED" : "open",
                  motion_.isWheelHomeTriggered() ? "TRIGGERED" : "open");
}

void Cli::handleLine(char* line) {
    char* cmd = strtok(line, " \t");
    if (!cmd) return;

    if (strcmp(cmd, "help") == 0) {
        printHelp();
    } else if (strcmp(cmd, "status") == 0) {
        fsm_.printStatus();
    } else if (strcmp(cmd, "home") == 0) {
        fsm_.stop();
        bool ok = motion_.homeAll();
        Serial.printf("Homing %s (X=%.2f, Y=%.2f)\n", ok ? "OK" : "FAILED", motion_.getPosX(), motion_.getPosY());
    } else if (strcmp(cmd, "bin") == 0) {
        char* arg = strtok(nullptr, " \t");
        if (!arg) { Serial.println("Usage: bin <0..35>"); return; }
        int b = atoi(arg);
        if (b < 0 || b >= Config::BIN_COUNT) { Serial.println("Bin must be 0..35"); return; }
        SorterMath::BinCoord c = SorterMath::computeBinCoord(static_cast<uint8_t>(b), motion_.getHomeOffsetX(), motion_.getHomeOffsetY());
        bool ok = motion_.moveToBin(static_cast<uint8_t>(b));
        Serial.printf("Move bin %d (col=%u, row=%u -> X=%.1f, Y=%.1f): %s\n",
                      b, c.col, c.row, c.x_mm, c.y_mm, ok ? "OK" : "OUT_OF_RANGE");
    } else if (strcmp(cmd, "offset") == 0) {
        char* ax = strtok(nullptr, " \t");
        char* ay = strtok(nullptr, " \t");
        if (!ax || !ay) { Serial.println("Usage: offset <x_mm> <y_mm>"); return; }
        motion_.setHomeOffset(static_cast<float>(atof(ax)), static_cast<float>(atof(ay)));
        Serial.printf("Saved home offset: X=%.2f mm, Y=%.2f mm\n", motion_.getHomeOffsetX(), motion_.getHomeOffsetY());
    } else if (strcmp(cmd, "bowl") == 0) {
        char* a1 = strtok(nullptr, " \t");
        if (!a1) { Serial.println("Usage: bowl <freq_hz> <amp_pct> | bowl off"); return; }
        if (strcmp(a1, "off") == 0) {
            bowl_.stop();
            Serial.println("Bowl SPWM OFF (coast)");
        } else {
            char* a2 = strtok(nullptr, " \t");
            float freq = static_cast<float>(atof(a1));
            float amp  = a2 ? static_cast<float>(atof(a2)) : bowl_.getTargetAmpPct();
            bowl_.setParams(freq, amp);
            bowl_.start();
            Serial.printf("Bowl SPWM ON: %.1f Hz @ %.0f%%\n", bowl_.getFreqHz(), bowl_.getTargetAmpPct());
        }
    } else if (strcmp(cmd, "wheel") == 0) {
        char* sub = strtok(nullptr, " \t");
        if (!sub) { Serial.println("Usage: wheel step | wheel unjam"); return; }
        if (strcmp(sub, "step") == 0) {
            WheelStepResult r = motion_.stepWheelOnePocket();
            Serial.printf("Wheel step: %s\n",
                          r == WheelStepResult::OK ? "OK" : (r == WheelStepResult::UNJAMMED_OK ? "UNJAMMED_OK" : "JAMMED"));
        } else if (strcmp(sub, "unjam") == 0) {
            motion_.unjamWheelPulse();
            Serial.println("Wheel unjam pulse done.");
        } else {
            Serial.println("Usage: wheel step | wheel unjam");
        }
    } else if (strcmp(cmd, "led") == 0) {
        char* sub = strtok(nullptr, " \t");
        if (!sub) { Serial.println("Usage: led <on|off>"); return; }
        bool on = (strcmp(sub, "on") == 0);
        sensor_.setLed(on);
        Serial.printf("Cree 5000K LEDs: %s\n", on ? "ON" : "OFF");
    } else if (strcmp(cmd, "read") == 0) {
        SorterMath::SpectralRaw raw{};
        float norm[8] = {0};
        bool ok = sensor_.readSpectrum(raw, norm);
        Serial.printf("ITR8307 BEAD_GATE: %s\n", sensor_.isBeadAtGateRaw() ? "BEAD_PRESENT" : "EMPTY");
        if (!ok) {
            Serial.println("AS7341 read failed!");
            return;
        }
        Serial.printf("Raw F1..F8: %u %u %u %u %u %u %u %u | CLR=%u NIR=%u\n",
                      raw.ch[0], raw.ch[1], raw.ch[2], raw.ch[3],
                      raw.ch[4], raw.ch[5], raw.ch[6], raw.ch[7], raw.clear, raw.nir);
        Serial.printf("Norm:       %.3f %.3f %.3f %.3f %.3f %.3f %.3f %.3f\n",
                      norm[0], norm[1], norm[2], norm[3], norm[4], norm[5], norm[6], norm[7]);
        SorterMath::MatchResult m = sensor_.classify(norm);
        Serial.printf("Match:      Bin %u (%s) | dist=%.3f cos=%.3f\n",
                      m.bin, m.matchedName, m.euclideanDist, m.cosineSim);
    } else if (strcmp(cmd, "cal") == 0) {
        char* a1 = strtok(nullptr, " \t");
        if (!a1) { Serial.println("Usage: cal <0..35> <name> | cal list | cal clear"); return; }
        if (strcmp(a1, "list") == 0) {
            sensor_.printProfiles();
        } else if (strcmp(a1, "clear") == 0) {
            sensor_.clearAllProfiles();
            Serial.println("Cleared all NVS color profiles.");
        } else {
            char* name = strtok(nullptr, " \t");
            int b = atoi(a1);
            if (b < 0 || b >= Config::BIN_COUNT || !name) {
                Serial.println("Usage: cal <0..35> <name>");
                return;
            }
            float avg[8] = {0};
            if (sensor_.calibrateBin(static_cast<uint8_t>(b), name, avg)) {
                Serial.printf("Saved Bin %d (%s): [%.3f %.3f %.3f %.3f %.3f %.3f %.3f %.3f]\n",
                              b, name, avg[0], avg[1], avg[2], avg[3], avg[4], avg[5], avg[6], avg[7]);
            } else {
                Serial.println("Calibration failed (check AS7341 with 'diag').");
            }
        }
    } else if (strcmp(cmd, "start") == 0) {
        fsm_.start();
    } else if (strcmp(cmd, "stop") == 0) {
        fsm_.stop();
    } else if (strcmp(cmd, "diag") == 0) {
        runDiag();
    } else {
        Serial.printf("Unknown command: '%s' (type 'help')\n", cmd);
    }
}
