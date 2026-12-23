#include <Arduino.h>
#include "pins.h"
#include "bowl_spwm.h"
#include "motion_xy.h"
#include "color_sensor.h"
#include "feed_sensor.h"
#include "sorter_fsm.h"
#include "cli.h"
#include "web_portal.h"

static BowlSpwm    g_bowl;
static MotionXY    g_motion;
static ColorSensor g_sensor;
static FeedSensor  g_feed;
static SorterFsm   g_fsm(g_bowl, g_motion, g_sensor, g_feed);
static Cli         g_cli(g_bowl, g_motion, g_sensor, g_feed, g_fsm);
static WebPortal   g_web(g_bowl, g_motion, g_sensor, g_feed, g_fsm, g_cli);

static uint32_t g_lastBlinkMs = 0;
static bool     g_ledState = false;

void setup() {
    pinMode(Pins::STATUS_LED, OUTPUT);
    digitalWrite(Pins::STATUS_LED, HIGH);

    Serial.begin(115200);
    // Brief non-blocking wait for USB-C CDC enumeration
    uint32_t t0 = millis();
    while (!Serial && (millis() - t0 < 1500)) {
        delay(10);
    }

    g_bowl.begin();
    g_motion.begin();
    g_sensor.begin();
    g_feed.begin();
    g_cli.setWebPortal(&g_web);
    g_web.begin();
    g_cli.begin();
}

void loop() {
    g_cli.poll();
    g_web.poll();
    g_fsm.tick();

    // Status LED heartbeat: slow blink IDLE, fast blink SORTING, rapid on JAM/ERROR
    uint32_t interval = 1000;
    SorterState st = g_fsm.getState();
    if (st == SorterState::PAUSED_JAM || st == SorterState::ERROR ||
        st == SorterState::FEED_STARVED || st == SorterState::FEED_BLOCKED) {
        interval = 120;
    } else if (st != SorterState::IDLE) {
        interval = 350;
    }
    uint32_t now = millis();
    if (now - g_lastBlinkMs >= interval) {
        g_lastBlinkMs = now;
        g_ledState = !g_ledState;
        digitalWrite(Pins::STATUS_LED, g_ledState ? HIGH : LOW);
    }
}
