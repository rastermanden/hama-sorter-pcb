#include "web_portal.h"
#include <WiFi.h>
#include <ESPmDNS.h>
#include <math.h>
#include "config.h"
#include "cli.h"
#include "web_dashboard_html.h"

WebPortal::WebPortal(BowlSpwm& bowl, MotionXY& motion, ColorSensor& sensor, FeedSensor& feed, SorterFsm& fsm, Cli& cli)
    : bowl_(bowl), motion_(motion), sensor_(sensor), feed_(feed), fsm_(fsm), cli_(cli) {}

void WebPortal::begin() {
    prefs_.begin("hama_wifi", false);
    connectOrStartAp();

    server_.on("/", HTTP_GET, [this]() { handleRoot(); });
    server_.on("/api/status", HTTP_GET, [this]() { handleStatus(); });
    server_.on("/api/cmd", HTTP_POST, [this]() { handleCmd(); });
    server_.on("/api/cmd", HTTP_GET, [this]() { handleCmd(); });
    server_.on("/api/wifi", HTTP_POST, [this]() { handleWifiPost(); });
    server_.onNotFound([this]() {
        server_.sendHeader("Location", "/", true);
        server_.send(302, "text/plain", "");
    });
    server_.begin();
    Serial.println("[WIFI] HTTP webserver started on port 80");
}

void WebPortal::poll() {
    server_.handleClient();
    if (pendingReconnect_ && static_cast<int32_t>(millis() - reconnectAtMs_) >= 0) {
        pendingReconnect_ = false;
        connectOrStartAp();
    }
}

void WebPortal::startApMode() {
    if (mdnsStarted_) {
        MDNS.end();
        mdnsStarted_ = false;
    }
    WiFi.disconnect(true, false);
    WiFi.mode(WIFI_AP);
    WiFi.softAP(Config::WIFI_AP_SSID, Config::WIFI_AP_PASS);
    staMode_ = false;
    activeSsid_ = Config::WIFI_AP_SSID;
    Serial.printf("[WIFI] AP mode active: SSID='%s' PASS='%s' -> http://%s\n",
                  Config::WIFI_AP_SSID, Config::WIFI_AP_PASS, WiFi.softAPIP().toString().c_str());
}

void WebPortal::connectOrStartAp() {
    String ssid = prefs_.getString("ssid", "");
    String pass = prefs_.getString("pass", "");

    if (ssid.length() == 0) {
        startApMode();
        return;
    }

    Serial.printf("[WIFI] Connecting to STA '%s'...", ssid.c_str());
    WiFi.disconnect(true, false);
    WiFi.mode(WIFI_STA);
    WiFi.setHostname(Config::WIFI_MDNS_HOST);
    WiFi.begin(ssid.c_str(), pass.c_str());

    uint32_t t0 = millis();
    while (WiFi.status() != WL_CONNECTED && (millis() - t0 < Config::WIFI_STA_TIMEOUT_MS)) {
        delay(200);
        Serial.print(".");
    }
    Serial.println();

    if (WiFi.status() == WL_CONNECTED) {
        staMode_ = true;
        activeSsid_ = ssid;
        if (MDNS.begin(Config::WIFI_MDNS_HOST)) {
            MDNS.addService("http", "tcp", 80);
            mdnsStarted_ = true;
        }
        Serial.printf("[WIFI] Connected! IP=http://%s | mDNS=http://%s.local\n",
                      WiFi.localIP().toString().c_str(), Config::WIFI_MDNS_HOST);
    } else {
        Serial.println("[WIFI] STA timeout — falling back to AP mode.");
        startApMode();
    }
}

void WebPortal::setWifiCredentials(const String& ssid, const String& pass) {
    prefs_.putString("ssid", ssid);
    prefs_.putString("pass", pass);
    pendingReconnect_ = true;
    reconnectAtMs_ = millis() + 300;
}

void WebPortal::clearWifiCredentials() {
    prefs_.remove("ssid");
    prefs_.remove("pass");
    pendingReconnect_ = true;
    reconnectAtMs_ = millis() + 300;
}

String WebPortal::getIpString() const {
    return staMode_ ? WiFi.localIP().toString() : WiFi.softAPIP().toString();
}

void WebPortal::printWifiStatus(Print& out) const {
    if (staMode_) {
        out.printf("Wi-Fi STA: SSID='%s' | IP=http://%s | mDNS=http://%s.local | RSSI=%d dBm\n",
                   activeSsid_.c_str(), WiFi.localIP().toString().c_str(),
                   Config::WIFI_MDNS_HOST, WiFi.RSSI());
    } else {
        out.printf("Wi-Fi AP:  SSID='%s' | PASS='%s' | IP=http://%s | Clients=%u\n",
                   Config::WIFI_AP_SSID, Config::WIFI_AP_PASS,
                   WiFi.softAPIP().toString().c_str(),
                   static_cast<unsigned>(WiFi.softAPgetStationNum()));
    }
}

String WebPortal::jsonEscape(const char* s) {
    String out;
    if (!s) return out;
    while (*s) {
        char c = *s++;
        if (c == '"' || c == '\\') { out += '\\'; out += c; }
        else if (c == '\n') out += "\\n";
        else if (c == '\r') { /* skip */ }
        else if (c == '\t') out += "\\t";
        else if (static_cast<uint8_t>(c) >= 0x20) out += c;
    }
    return out;
}

String WebPortal::normToHexColor(const float n[8]) {
    float r = fminf(1.0f, n[5] * 0.35f + n[6] * 0.85f + n[7] * 0.95f);
    float g = fminf(1.0f, n[2] * 0.25f + n[3] * 0.80f + n[4] * 0.95f + n[5] * 0.45f);
    float b = fminf(1.0f, n[0] * 0.80f + n[1] * 0.95f + n[2] * 0.55f);
    float mx = fmaxf(fmaxf(r, g), fmaxf(b, 0.001f));
    uint8_t R = static_cast<uint8_t>(lroundf(powf(r / mx, 0.85f) * 235.0f));
    uint8_t G = static_cast<uint8_t>(lroundf(powf(g / mx, 0.85f) * 235.0f));
    uint8_t B = static_cast<uint8_t>(lroundf(powf(b / mx, 0.85f) * 235.0f));
    char buf[8];
    snprintf(buf, sizeof(buf), "#%02x%02x%02x", R, G, B);
    return String(buf);
}

void WebPortal::handleRoot() {
    server_.sendHeader("Cache-Control", "no-cache");
    server_.send_P(200, "text/html; charset=utf-8", WEB_DASHBOARD_HTML);
}

void WebPortal::handleStatus() {
    String j;
    j.reserve(2400);
    j += "{";
    j += "\"ver\":\""; j += Config::FW_VERSION; j += "\",";
    j += "\"state\":\""; j += fsm_.getStateName(); j += "\",";
    j += "\"total\":"; j += String(fsm_.getTotalSorted()); j += ",";
    j += "\"bpm\":"; j += String(fsm_.getBeadsPerMin(), 1); j += ",";
    j += "\"unknown\":"; j += String(fsm_.getUnknownCount()); j += ",";
    j += "\"in_flight\":"; j += String(fsm_.getInFlightCount()); j += ",";
    j += "\"jam_recoveries\":"; j += String(motion_.getJamRecoveries()); j += ",";
    j += "\"x\":"; j += String(motion_.getPosX(), 1); j += ",";
    j += "\"y\":"; j += String(motion_.getPosY(), 1); j += ",";
    j += "\"homed\":"; j += motion_.isHomed() ? "true" : "false"; j += ",";
    j += "\"bowl_on\":"; j += bowl_.isRunning() ? "true" : "false"; j += ",";
    j += "\"bowl_hz\":"; j += String(bowl_.getFreqHz(), 1); j += ",";
    j += "\"bowl_amp\":"; j += String(bowl_.getTargetAmpPct(), 0); j += ",";
    j += "\"bowl_eff\":"; j += String(bowl_.getEffectiveAmpPct(), 0); j += ",";
    j += "\"bowl_throttled\":"; j += bowl_.isThrottled() ? "true" : "false"; j += ",";
    j += "\"led_on\":"; j += sensor_.isLedOn() ? "true" : "false"; j += ",";
    j += "\"bead_gate\":"; j += sensor_.isBeadAtGateRaw() ? "true" : "false"; j += ",";
    j += "\"feed_rate\":"; j += String(fsm_.getFeedRateHz(), 2); j += ",";
    j += "\"feed_idle_ms\":"; j += String(fsm_.getFeedIdleMs()); j += ",";
    j += "\"feed_esc_level\":"; j += String(fsm_.getFeedEscLevel()); j += ",";
    j += "\"feed_raw\":"; j += String(fsm_.getFeedRaw()); j += ",";
    j += "\"feed_baseline\":"; j += String(fsm_.getFeedBaseline()); j += ",";
    j += "\"feed_starved\":"; j += fsm_.isFeedStarved() ? "true" : "false"; j += ",";
    j += "\"feed_blocked\":"; j += fsm_.isFeedBlocked() ? "true" : "false"; j += ",";
    j += "\"wifi_mode\":\""; j += staMode_ ? "STA" : "AP"; j += "\",";
    j += "\"wifi_ssid\":\""; j += jsonEscape(activeSsid_.c_str()); j += "\",";
    j += "\"ip\":\""; j += getIpString(); j += "\",";
    j += "\"mdns\":\""; j += mdnsStarted_ ? (String(Config::WIFI_MDNS_HOST) + ".local") : ""; j += "\",";
    j += "\"drop_seq\":"; j += String(fsm_.getDropSeq()); j += ",";
    j += "\"last_drop_bin\":"; j += String(fsm_.getLastDropBin()); j += ",";

    // Last AS7341 measurement
    j += "\"meas\":{";
    if (fsm_.hasLastMeasurement()) {
        const SorterMath::MatchResult& m = fsm_.getLastMatch();
        const float* n = fsm_.getLastNorm();
        j += "\"has\":true,\"bin\":"; j += String(m.bin);
        j += ",\"name\":\""; j += jsonEscape(m.matchedName); j += "\"";
        j += ",\"dist\":"; j += String(m.euclideanDist, 3);
        j += ",\"cos\":"; j += String(m.cosineSim, 3);
        j += ",\"clr\":"; j += String(fsm_.getLastClear());
        j += ",\"norm\":[";
        for (int i = 0; i < 8; ++i) {
            if (i > 0) j += ",";
            j += String(n[i], 3);
        }
        j += "]";
    } else {
        j += "\"has\":false";
    }
    j += "},";

    // 36 bins array
    j += "\"bins\":[";
    for (uint8_t b = 0; b < Config::BIN_COUNT; ++b) {
        if (b > 0) j += ",";
        const SorterMath::ColorProfile& p = sensor_.getProfile(b);
        j += "{\"c\":"; j += String(fsm_.getBinCount(b));
        j += ",\"v\":"; j += p.valid ? "1" : "0";
        if (p.valid) {
            j += ",\"n\":\""; j += jsonEscape(p.name); j += "\"";
            j += ",\"rgb\":\""; j += normToHexColor(p.norm); j += "\"";
        }
        j += "}";
    }
    j += "]}";

    server_.sendHeader("Cache-Control", "no-store");
    server_.send(200, "application/json", j);
}

void WebPortal::handleCmd() {
    String cmd = server_.arg("c");
    cmd.trim();
    if (cmd.length() == 0) {
        server_.send(400, "application/json", "{\"ok\":false,\"output\":\"Missing command\"}");
        return;
    }
    String output;
    cli_.executeCommand(cmd.c_str(), output);
    String resp = "{\"ok\":true,\"cmd\":\"";
    resp += jsonEscape(cmd.c_str());
    resp += "\",\"output\":\"";
    resp += jsonEscape(output.c_str());
    resp += "\"}";
    server_.send(200, "application/json", resp);
}

void WebPortal::handleWifiPost() {
    if (server_.arg("clear") == "1") {
        clearWifiCredentials();
        server_.send(200, "application/json",
                     "{\"ok\":true,\"msg\":\"Wi-Fi ryddet. Starter AP 'HamaSorter' (192.168.4.1)...\"}");
        return;
    }
    String ssid = server_.arg("ssid");
    String pass = server_.arg("pass");
    ssid.trim();
    if (ssid.length() == 0) {
        server_.send(400, "application/json", "{\"ok\":false,\"msg\":\"SSID mangler\"}");
        return;
    }
    setWifiCredentials(ssid, pass);
    String msg = "Gemte Wi-Fi '" + ssid + "'. Forbinder nu (http://hamasorter.local)...";
    String resp = "{\"ok\":true,\"msg\":\"" + jsonEscape(msg.c_str()) + "\"}";
    server_.send(200, "application/json", resp);
}
