/*
 * app_wifi.c — the Wi-Fi/BLE analysis app (TASKS.md STARK-1007, ADR-0027…0030).
 * Receive-only survey of the onboard radios: start the Wi-Fi promiscuous scan
 * and the BLE observer on entry (lazy bring-up, ADR-0028), show the live AP /
 * frame and BLE-device counts, stop both on exit. No transmit control exists
 * (ADR-0027 §3). Always available on the ESP32-S3, not capability-gated
 * (ADR-0030). One screen, a value menu refreshed once a second.
 */
#include <stdio.h>
#include <string.h>

#include "stark_app.h"
#include "stark_ble.h"
#include "stark_diag.h"
#include "stark_event.h"
#include "stark_log.h"
#include "stark_ui.h"
#include "stark_wifi.h"
#include "ui_menu.h"

enum { ROW_WIFI = 0, ROW_APS, ROW_FRAMES, ROW_BLE, ROW_DEVICES, ROW_COUNT };

static const ui_menu_item_t k_items[ROW_COUNT] = {
    {.label = "Wi-Fi"}, {.label = "APs"},     {.label = "Frames"},
    {.label = "BLE"},   {.label = "Devices"},
};

static ui_menu_t s_menu;
static bool (*s_menu_event)(stark_screen_t *self, const stark_event_t *e);
static char s_val[ROW_COUNT][12];
static char s_last_log[64];

/* Snapshot of the survey, taken on refresh so value() never locks. */
static wifi_survey_t s_survey;
static ble_svc_t s_ble;
static bool s_wifi_up;
static bool s_ble_up;

static uint32_t wifi_frames_total(void)
{
    uint32_t total = 0;
    for (size_t i = 0; i < WIFI_SURVEY_CHANNELS; i++) {
        total += s_survey.chan[i].frames;
    }
    return total;
}

static const char *value_of(size_t index, void *ctx)
{
    (void)ctx;
    switch (index) {
        case ROW_WIFI:
            return s_wifi_up ? "scan" : "off";
        case ROW_APS:
            (void)snprintf(s_val[ROW_APS], sizeof s_val[ROW_APS], "%u", s_survey.bssid_count);
            return s_val[ROW_APS];
        case ROW_FRAMES:
            (void)snprintf(s_val[ROW_FRAMES], sizeof s_val[ROW_FRAMES], "%lu",
                           (unsigned long)wifi_frames_total());
            return s_val[ROW_FRAMES];
        case ROW_BLE:
            return s_ble_up ? "scan" : "off";
        case ROW_DEVICES:
            (void)snprintf(s_val[ROW_DEVICES], sizeof s_val[ROW_DEVICES], "%u", s_ble.count);
            return s_val[ROW_DEVICES];
        default:
            return "";
    }
}

/* Re-read the services and repaint; log a one-line summary when the radio states
 * or the AP/device counts change, so the survey is observable (to the user's card
 * and the integration tests) without a line per frame. The summary is aggregate
 * counts only — never a captured frame (SECURITY_SCOPE §2). */
static void refresh(void)
{
    stark_wifi_survey_copy(&s_survey);
    stark_ble_devices_copy(&s_ble);
    s_wifi_up = stark_wifi_ready();
    s_ble_up = stark_ble_ready();
    stark_ui_invalidate(&s_menu.screen, stark_ui_content_rect());

    char key[64];
    (void)snprintf(key, sizeof key, "wifi=%s aps=%u ble=%s devices=%u", s_wifi_up ? "scan" : "off",
                   s_survey.bssid_count, s_ble_up ? "scan" : "off", s_ble.count);
    if (strcmp(key, s_last_log) != 0) {
        (void)snprintf(s_last_log, sizeof s_last_log, "%s", key);
        STARK_LOGI("wifi", "survey %s frames=%lu", key, (unsigned long)wifi_frames_total());
    }
}

static bool wifi_event(stark_screen_t *self, const stark_event_t *e)
{
    /* Refresh once a second on the diagnostics sample (as the Diagnostics app does)
     * and at once when a radio comes up or goes down. */
    if (e->type == STARK_EVT_SYSTEM &&
        (e->system.id == STARK_SYS_DIAG_SAMPLE || e->system.id == STARK_SYS_WIFI ||
         e->system.id == STARK_SYS_BLE)) {
        refresh();
    }
    return s_menu_event(self, e);
}

static stark_err_t wifi_on_start(void **state)
{
    (void)state;
    s_last_log[0] = '\0';
    memset(&s_survey, 0, sizeof s_survey);
    memset(&s_ble, 0, sizeof s_ble);
    stark_diag_log_memory("wifi-open");
    /* A radio that does not come up is shown "off" (the service logs why and
     * publishes the module event); the other one still runs. */
    (void)stark_wifi_start();
    (void)stark_ble_start();
    stark_diag_log_memory("wifi-start");

    ui_menu_init(&s_menu, "WiFi/BLE", k_items, ROW_COUNT, NULL, NULL);
    s_menu.value = value_of;
    s_menu_event = s_menu.screen.on_event;
    s_menu.screen.on_event = wifi_event;
    refresh();
    return STARK_OK;
}

static void wifi_on_stop(void *state)
{
    (void)state;
    stark_diag_log_memory("wifi-scan"); /* the radios are still scanning */
    stark_wifi_stop();
    stark_ble_stop();
    stark_diag_log_memory("wifi-stop");
    STARK_LOGI("wifi", "scan stopped");
}

static stark_screen_t *wifi_screen(void *state)
{
    (void)state;
    return &s_menu.screen;
}

const stark_app_t app_wifi = {
    .id = "wifi",
    .title = "WiFi/BLE",
    .category = "Lab",
    .on_start = wifi_on_start,
    .on_stop = wifi_on_stop,
    .screen = wifi_screen,
    .caps_required = 0, /* always available on the ESP32-S3 (ADR-0030) */
};
