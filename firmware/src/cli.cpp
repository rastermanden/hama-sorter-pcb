#include "cli.h"
#include <Arduino.h>
#include <string.h>
#include <stdlib.h>
#include "config.h"
#include "web_portal.h"

namespace {
class StringPrint : public Print {
public:
    explicit StringPrint(String& target) : target_(target) {}
    size_t write(uint8_t c) override {
        target_ += static_cast<char>(c);
        return 1;
    }
    size_t write(const uint8_t* buffer, size_t size) override {
        for (size_t i = 0; i < size; ++i) target_ += static_cast<char>(buffer[i]);
        return size;
    }
private:
    String& target_;
};
} // namespace

Cli::Cli(BowlSpwm& bowl, MotionXY& motion, ColorSensor& sensor, FeedSensor& feed, SorterFsm& fsm)
    : bowl_(bowl), motion_(motion), sensor_(sensor), feed_(feed), fsm_(fsm) {}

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
                handleLine(buf_, Serial);
            }
            len_ = 0;
            Serial.print("> ");
        } else if (len_ + 1 < sizeof(buf_)) {
            buf_[len_++] = c;
        }
    }
}

void Cli::executeCommand(const char* line, String& outStr) {
    char tmp[128];
    strncpy(tmp, line, sizeof(tmp) - 1);
    tmp[sizeof(tmp) - 1] = '\0';
    StringPrint sp(outStr);
    handleLine(tmp, sp);
}

void Cli::printHelp(Print& out) {
    out.println("Commands:");
    out.println("  help                     Show this help");
    out.println("  status                   Show state, XY pos, SPWM, bin counters");
    out.println("  home                     Home X, Y and bead wheel");
    out.println("  bin <0..35>              Move XY directly to bin center");
    out.println("  offset <x_mm> <y_mm>     Set & save home offset to NVS");
    out.println("  bowl <freq_hz> <amp_pct> Start/tune bipolar SPWM (60-120 Hz, 0-90%)");
    out.println("  bowl off                 Stop bowl feeder (coast)");
    out.println("  wheel step               Advance bead wheel 1 pocket (30 deg)");
    out.println("  wheel unjam              Run 15 deg reverse auto-unjam pulse");
    out.println("  led <on|off>             Toggle Cree 5000K CRI90 LEDs");
    out.println("  read                     Read AS7341 raw + normalized spectrum & ITR8307");
    out.println("  cal <0..35> <name>       Measure 5 samples and save color profile to NVS");
    out.println("  cal list | cal clear     List or erase saved NVS color profiles");
    out.println("  feed sensor              Show M1 exit IR barrier raw/baseline/rate");
    out.println("  feed shake               300 ms full-amplitude bowl shake burst");
    out.println("  feed sweep               Sweep 60-120 Hz and keep best bead-rate freq");
    out.println("  start | stop             Start or pause automatic sorting");
    out.println("  diag                     Hardware smoke-test (I2C, AS7341, 3x TMC2209, endstops)");
    out.println("  wifi status              Show active Wi-Fi mode, SSID, IP & mDNS");
    out.println("  wifi <ssid> [pass]       Save Wi-Fi STA credentials to NVS & connect");
    out.println("  wifi clear               Clear saved Wi-Fi & revert to AP 'HamaSorter'");
}

void Cli::runDiag(Print& out) {
    out.println("=== Hardware Diagnostics ===");
    if (&out == &Serial) {
        sensor_.diagPrint();
        motion_.printTmcDiagnostics();
    } else {
        out.printf("  AS7341 init=%s | ITR8307 BEAD_GATE=%s\n",
                   sensor_.isInitialized() ? "OK" : "FAIL",
                   sensor_.isBeadAtGateRaw() ? "BEAD_PRESENT" : "EMPTY");
        out.printf("  XY homed=%s (X=%.1f, Y=%.1f) | jam_recoveries=%lu\n",
                   motion_.isHomed() ? "YES" : "NO",
                   motion_.getPosX(), motion_.getPosY(),
                   static_cast<unsigned long>(motion_.getJamRecoveries()));
    }
    out.printf("  Endstops: X_END(IO14)=%s | Y_END(IO21)=%s | WHEEL_HOME(IO47)=%s\n",
               motion_.isXEndTriggered() ? "TRIGGERED" : "open",
               motion_.isYEndTriggered() ? "TRIGGERED" : "open",
               motion_.isWheelHomeTriggered() ? "TRIGGERED" : "open");
    feed_.poll();
    out.printf("  Feed IR: raw=%ld baseline=%ld rate=%.1f/s idle=%lu ms blocked=%s\n",
               static_cast<long>(feed_.raw()), static_cast<long>(feed_.baseline()),
               feed_.beadRateHz(), static_cast<unsigned long>(feed_.idleMs()),
               feed_.isBlocked() ? "YES" : "no");
    if (web_) web_->printWifiStatus(out);
}

void Cli::handleLine(char* line, Print& out) {
    char* cmd = strtok(line, " \t");
    if (!cmd) return;

    if (strcmp(cmd, "help") == 0) {
        printHelp(out);
    } else if (strcmp(cmd, "status") == 0) {
        if (&out == &Serial) {
            fsm_.printStatus();
        } else {
            out.printf("State=%s | Total=%lu | Unknown=%lu | Bowl=%s %.1fHz %.0f%%\n",
                       fsm_.getStateName(),
                       static_cast<unsigned long>(fsm_.getTotalSorted()),
                       static_cast<unsigned long>(fsm_.getUnknownCount()),
                       bowl_.isRunning() ? "ON" : "OFF",
                       bowl_.getFreqHz(), bowl_.getTargetAmpPct());
        }
    } else if (strcmp(cmd, "home") == 0) {
        fsm_.stop();
        bool ok = motion_.homeAll();
        out.printf("Homing %s (X=%.2f, Y=%.2f)\n", ok ? "OK" : "FAILED", motion_.getPosX(), motion_.getPosY());
    } else if (strcmp(cmd, "bin") == 0) {
        char* arg = strtok(nullptr, " \t");
        if (!arg) { out.println("Usage: bin <0..35>"); return; }
        int b = atoi(arg);
        if (b < 0 || b >= Config::BIN_COUNT) { out.println("Bin must be 0..35"); return; }
        SorterMath::BinCoord c = SorterMath::computeBinCoord(static_cast<uint8_t>(b), motion_.getHomeOffsetX(), motion_.getHomeOffsetY());
        bool ok = motion_.moveToBin(static_cast<uint8_t>(b));
        out.printf("Move bin %d (col=%u, row=%u -> X=%.1f, Y=%.1f): %s\n",
                   b, c.col, c.row, c.x_mm, c.y_mm, ok ? "OK" : "OUT_OF_RANGE");
    } else if (strcmp(cmd, "offset") == 0) {
        char* ax = strtok(nullptr, " \t");
        char* ay = strtok(nullptr, " \t");
        if (!ax || !ay) { out.println("Usage: offset <x_mm> <y_mm>"); return; }
        motion_.setHomeOffset(static_cast<float>(atof(ax)), static_cast<float>(atof(ay)));
        out.printf("Saved home offset: X=%.2f mm, Y=%.2f mm\n", motion_.getHomeOffsetX(), motion_.getHomeOffsetY());
    } else if (strcmp(cmd, "bowl") == 0) {
        char* a1 = strtok(nullptr, " \t");
        if (!a1) { out.println("Usage: bowl <freq_hz> <amp_pct> | bowl off"); return; }
        if (strcmp(a1, "off") == 0) {
            bowl_.stop();
            out.println("Bowl SPWM OFF (coast)");
        } else {
            char* a2 = strtok(nullptr, " \t");
            float freq = static_cast<float>(atof(a1));
            float amp  = a2 ? static_cast<float>(atof(a2)) : bowl_.getTargetAmpPct();
            bowl_.setParams(freq, amp);
            bowl_.start();
            out.printf("Bowl SPWM ON: %.1f Hz @ %.0f%%\n", bowl_.getFreqHz(), bowl_.getTargetAmpPct());
        }
    } else if (strcmp(cmd, "wheel") == 0) {
        char* sub = strtok(nullptr, " \t");
        if (!sub) { out.println("Usage: wheel step | wheel unjam"); return; }
        if (strcmp(sub, "step") == 0) {
            WheelStepResult r = motion_.stepWheelOnePocket();
            out.printf("Wheel step: %s\n",
                       r == WheelStepResult::OK ? "OK" : (r == WheelStepResult::UNJAMMED_OK ? "UNJAMMED_OK" : "JAMMED"));
        } else if (strcmp(sub, "unjam") == 0) {
            motion_.unjamWheelPulse();
            out.println("Wheel unjam pulse done.");
        } else {
            out.println("Usage: wheel step | wheel unjam");
        }
    } else if (strcmp(cmd, "led") == 0) {
        char* sub = strtok(nullptr, " \t");
        if (!sub) { out.println("Usage: led <on|off>"); return; }
        bool on = (strcmp(sub, "on") == 0);
        sensor_.setLed(on);
        out.printf("Cree 5000K LEDs: %s\n", on ? "ON" : "OFF");
    } else if (strcmp(cmd, "read") == 0) {
        SorterMath::SpectralRaw raw{};
        float norm[8] = {0};
        bool ok = sensor_.readSpectrum(raw, norm);
        out.printf("ITR8307 BEAD_GATE: %s\n", sensor_.isBeadAtGateRaw() ? "BEAD_PRESENT" : "EMPTY");
        if (!ok) {
            out.println("AS7341 read failed!");
            return;
        }
        out.printf("Raw F1..F8: %u %u %u %u %u %u %u %u | CLR=%u NIR=%u\n",
                   raw.ch[0], raw.ch[1], raw.ch[2], raw.ch[3],
                   raw.ch[4], raw.ch[5], raw.ch[6], raw.ch[7], raw.clear, raw.nir);
        out.printf("Norm:       %.3f %.3f %.3f %.3f %.3f %.3f %.3f %.3f\n",
                   norm[0], norm[1], norm[2], norm[3], norm[4], norm[5], norm[6], norm[7]);
        SorterMath::MatchResult m = sensor_.classify(norm);
        fsm_.recordMeasurement(norm, raw.clear, m);
        out.printf("Match:      Bin %u (%s) | dist=%.3f cos=%.3f\n",
                   m.bin, m.matchedName, m.euclideanDist, m.cosineSim);
    } else if (strcmp(cmd, "cal") == 0) {
        char* a1 = strtok(nullptr, " \t");
        if (!a1) { out.println("Usage: cal <0..35> <name> | cal list | cal clear"); return; }
        if (strcmp(a1, "list") == 0) {
            if (&out == &Serial) {
                sensor_.printProfiles();
            } else {
                uint8_t n = 0;
                for (uint8_t b = 0; b < Config::BIN_COUNT; ++b) {
                    const SorterMath::ColorProfile& p = sensor_.getProfile(b);
                    if (p.valid) {
                        out.printf("Bin %2u (%s)\n", b, p.name);
                        ++n;
                    }
                }
                out.printf("Total calibrated: %u / %u\n", n, Config::BIN_COUNT);
            }
        } else if (strcmp(a1, "clear") == 0) {
            sensor_.clearAllProfiles();
            out.println("Cleared all NVS color profiles.");
        } else {
            char* name = strtok(nullptr, " \t");
            int b = atoi(a1);
            if (b < 0 || b >= Config::BIN_COUNT || !name) {
                out.println("Usage: cal <0..35> <name>");
                return;
            }
            float avg[8] = {0};
            if (sensor_.calibrateBin(static_cast<uint8_t>(b), name, avg)) {
                out.printf("Saved Bin %d (%s): [%.3f %.3f %.3f %.3f %.3f %.3f %.3f %.3f]\n",
                           b, name, avg[0], avg[1], avg[2], avg[3], avg[4], avg[5], avg[6], avg[7]);
            } else {
                out.println("Calibration failed (check AS7341 with 'diag').");
            }
        }
    } else if (strcmp(cmd, "feed") == 0) {
        char* sub = strtok(nullptr, " \t");
        if (!sub) { out.println("Usage: feed sensor | feed shake | feed sweep"); return; }
        if (strcmp(sub, "sensor") == 0) {
            feed_.poll();
            out.printf("Feed sensor: raw=%ld baseline=%ld rate=%.2f/s idle=%lu ms beads=%lu blocked=%s esc=%u state=%s\n",
                       static_cast<long>(feed_.raw()),
                       static_cast<long>(feed_.baseline()),
                       feed_.beadRateHz(),
                       static_cast<unsigned long>(feed_.idleMs()),
                       static_cast<unsigned long>(feed_.beadCount()),
                       feed_.isBlocked() ? "YES" : "no",
                       fsm_.getFeedEscLevel(),
                       fsm_.getStateName());
        } else if (strcmp(sub, "shake") == 0) {
            bowl_.shakeBurst(Config::FEED_SHAKE_MS);
            out.println("Feed shake burst 300 ms @ 100% (gemte Hz/amp gendannes bagefter)");
        } else if (strcmp(sub, "sweep") == 0) {
            float bestHz = bowl_.getFreqHz();
            float bestRate = -1.0f;
            bool wasRunning = bowl_.isRunning();
            if (!wasRunning) bowl_.start();
            for (float hz = Config::FEED_SWEEP_MIN_HZ; hz <= Config::FEED_SWEEP_MAX_HZ + 0.01f; hz += Config::FEED_SWEEP_STEP_HZ) {
                bowl_.setFreq(hz);
                uint32_t t0 = millis();
                uint32_t beads0 = feed_.beadCount();
                while (millis() - t0 < Config::FEED_SWEEP_DWELL_MS) {
                    feed_.poll();
                    delay(1);
                }
                float rate = static_cast<float>(feed_.beadCount() - beads0) * 1000.0f /
                             static_cast<float>(Config::FEED_SWEEP_DWELL_MS);
                out.printf("  sweep %.0f Hz -> %.2f beads/s\n", hz, rate);
                if (rate > bestRate) {
                    bestRate = rate;
                    bestHz = hz;
                }
            }
            bowl_.setFreq(bestHz);
            if (!wasRunning) bowl_.stop();
            out.printf("Best feed frequency: %.1f Hz (%.2f beads/s)\n", bestHz, bestRate < 0 ? 0.0f : bestRate);
        } else {
            out.println("Usage: feed sensor | feed shake | feed sweep");
        }
    } else if (strcmp(cmd, "start") == 0) {
        fsm_.start();
        out.printf("[FSM] State -> %s\n", fsm_.getStateName());
    } else if (strcmp(cmd, "stop") == 0) {
        fsm_.stop();
        out.println("[FSM] Stopped -> IDLE");
    } else if (strcmp(cmd, "diag") == 0) {
        runDiag(out);
    } else if (strcmp(cmd, "wifi") == 0) {
        if (!web_) { out.println("Wi-Fi portal not initialized."); return; }
        char* a1 = strtok(nullptr, " \t");
        if (!a1 || strcmp(a1, "status") == 0) {
            web_->printWifiStatus(out);
        } else if (strcmp(a1, "clear") == 0) {
            web_->clearWifiCredentials();
            out.println("Cleared Wi-Fi credentials. Starting AP 'HamaSorter' (192.168.4.1)...");
        } else {
            char* a2 = strtok(nullptr, "");
            String pass = a2 ? String(a2) : String("");
            pass.trim();
            web_->setWifiCredentials(String(a1), pass);
            out.printf("Saved Wi-Fi SSID='%s'. Reconnecting...\n", a1);
        }
    } else {
        out.printf("Unknown command: '%s' (type 'help')\n", cmd);
    }
}
