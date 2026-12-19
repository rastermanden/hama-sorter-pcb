#pragma once
#include "bowl_spwm.h"
#include "motion_xy.h"
#include "color_sensor.h"
#include "sorter_fsm.h"

class Cli {
public:
    Cli(BowlSpwm& bowl, MotionXY& motion, ColorSensor& sensor, SorterFsm& fsm);
    void begin();
    void poll();

private:
    void handleLine(char* line);
    void printHelp();
    void runDiag();

    BowlSpwm&    bowl_;
    MotionXY&    motion_;
    ColorSensor& sensor_;
    SorterFsm&   fsm_;

    char   buf_[128]{};
    size_t len_ = 0;
};
