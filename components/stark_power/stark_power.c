/*
 * stark_power.c — the power service, part 1 (TASKS.md STARK-1302, ADR-0038). See stark_power.h.
 */
#include "stark_power.h"

#include "stark_display.h"
#include "stark_hal.h"
#include "stark_input.h"
#include "stark_log.h"
#include "stark_settings.h"

#define NO_KEY 0xFFu

static const uint8_t k_minutes[] = {0u, 1u, 2u, 5u, 10u}; /* STARK_SET_SCREEN_OFF's values */

static power_idle_t s_idle;
static bool s_ready;
static power_state_t s_shown;
static uint8_t s_swallow = NO_KEY; /* the key whose events are being consumed until release */

static uint32_t now_ms(void)
{
    return (uint32_t)(stark_hal_now_us() / 1000u);
}

static uint32_t timeout_min(void)
{
    uint8_t v = stark_settings_get(STARK_SET_SCREEN_OFF);
    return v < sizeof k_minutes ? k_minutes[v] : 0u;
}

static void show(void)
{
    s_shown = s_idle.state;
    (void)stark_display_set_backlight(
        power_idle_level(&s_idle, stark_settings_get(STARK_SET_BRIGHTNESS)));
}

static void log_timeout(void)
{
    uint32_t m = timeout_min();
    if (m == 0u) {
        STARK_LOGI("power", "screen off after never");
    } else {
        STARK_LOGI("power", "screen off after %lu min", (unsigned long)m);
    }
}

stark_err_t stark_power_init(void)
{
    if (s_ready) {
        return STARK_ERR_STATE;
    }
    power_idle_init(&s_idle, timeout_min(), now_ms());
    s_ready = true;
    show();
    log_timeout();
    return STARK_OK;
}

bool stark_power_key_filter(const stark_event_t *e)
{
    if (!s_ready || e->type != STARK_EVT_KEY) {
        return false;
    }
    if (s_swallow != NO_KEY && e->key.key == s_swallow) {
        if (e->key.action == STARK_KEY_RELEASE) {
            s_swallow = NO_KEY;
        }
        return true;
    }
    power_state_t before = s_idle.state;
    bool consume = power_idle_key(&s_idle, now_ms());
    if (before != POWER_ACTIVE) {
        STARK_LOGI("power", "%s", consume ? "wake (key consumed)" : "wake");
        show();
    }
    if (consume) {
        /* The whole press is the waking gesture: its later events are eaten too. */
        s_swallow = (e->key.action == STARK_KEY_RELEASE) ? NO_KEY : e->key.key;
    }
    return consume;
}

void stark_power_frame(void)
{
    if (!s_ready) {
        return;
    }
    power_state_t st = power_idle_tick(&s_idle, now_ms());
    if (st != s_shown) {
        if (st != POWER_ACTIVE) {
            STARK_LOGI("power", "%s", power_state_str(st));
        }
        show();
    }
}

void stark_power_settings_changed(void)
{
    if (!s_ready) {
        return;
    }
    uint32_t before = s_idle.timeout_ms;
    power_idle_set_timeout(&s_idle, timeout_min(), now_ms());
    if (s_idle.timeout_ms != before) {
        log_timeout();
    }
    show();
}

void stark_power_hold(void)
{
    if (!s_ready) {
        return;
    }
    power_idle_hold(&s_idle, now_ms());
    STARK_LOGI("power", "hold n=%lu", (unsigned long)s_idle.holds);
    if (s_shown != POWER_ACTIVE) {
        show();
    }
}

void stark_power_release(void)
{
    if (!s_ready) {
        return;
    }
    power_idle_release(&s_idle, now_ms());
    STARK_LOGI("power", "release n=%lu", (unsigned long)s_idle.holds);
}

power_state_t stark_power_state(void)
{
    return s_idle.state;
}
