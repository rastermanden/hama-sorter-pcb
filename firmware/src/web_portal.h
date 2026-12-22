#pragma once
#include <Arduino.h>
#include <WebServer.h>
#include <Preferences.h>
#include "bowl_spwm.h"
#include "motion_xy.h"
#include "color_sensor.h"
#include "feed_sensor.h"
#include "sorter_fsm.h"

class Cli;

class WebPortal {
public:
    WebPortal(BowlSpwm& bowl, MotionXY& motion, ColorSensor& sensor, FeedSensor& feed, SorterFsm& fsm, Cli& cli);

    void begin();
    void poll();

    void setWifiCredentials(const String& ssid, const String& pass);
    void clearWifiCredentials();
    void printWifiStatus(Print& out) const;

    bool   isStaMode() const { return staMode_; }
    String getActiveSsid() const { return activeSsid_; }
    String getIpString() const;

private:
    void connectOrStartAp();
    void startApMode();
    void handleRoot();
    void handleStatus();
    void handleCmd();
    void handleWifiPost();

    static String jsonEscape(const char* s);
    static String normToHexColor(const float norm[8]);

    BowlSpwm&    bowl_;
    MotionXY&    motion_;
    ColorSensor& sensor_;
    FeedSensor&  feed_;
    SorterFsm&   fsm_;
    Cli&         cli_;

    WebServer   server_{80};
    Preferences prefs_;

    bool     staMode_ = false;
    bool     mdnsStarted_ = false;
    String   activeSsid_;
    bool     pendingReconnect_ = false;
    uint32_t reconnectAtMs_ = 0;
};
