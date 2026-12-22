#pragma once
#include <Arduino.h>
#include "bowl_spwm.h"
#include "motion_xy.h"
#include "color_sensor.h"
#include "feed_sensor.h"
#include "sorter_fsm.h"

class WebPortal;

class Cli {
public:
    Cli(BowlSpwm& bowl, MotionXY& motion, ColorSensor& sensor, FeedSensor& feed, SorterFsm& fsm);
    void setWebPortal(WebPortal* web) { web_ = web; }
    void begin();
    void poll();

    // Execute a single CLI command line (used by both Serial CLI and HTTP /api/cmd)
    void executeCommand(const char* line, String& outStr);

private:
    void handleLine(char* line, Print& out);
    void printHelp(Print& out);
    void runDiag(Print& out);

    BowlSpwm&    bowl_;
    MotionXY&    motion_;
    ColorSensor& sensor_;
    FeedSensor&  feed_;
    SorterFsm&   fsm_;
    WebPortal*   web_ = nullptr;

    char   buf_[128]{};
    size_t len_ = 0;
};
