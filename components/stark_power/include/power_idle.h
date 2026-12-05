/*
 * power_idle.h — the backlight's idle policy (TASKS.md STARK-1301, ADR-0038 §1-4). Pure: the clock
 * is passed in, so the same machine runs on the target and in host tests.
 *
 *   ACTIVE --idle half the timeout--> DIM --idle the whole timeout--> OFF
 *   any key: back to ACTIVE (consumed only from OFF: a dark screen never acts on a key)
 *   a hold: back to ACTIVE and nothing dims until the last release, which restarts the idle time
 *
 * A timeout of 0 is "Off": the screen never dims.
 */
#pragma once

#include <stdbool.h>
#include <stdint.h>

#define POWER_DIM_PCT 20u /* the dimmed backlight, or the brightness if lower */

typedef enum {
    POWER_ACTIVE = 0,
    POWER_DIM,
    POWER_OFF,
} power_state_t;

typedef struct {
    power_state_t state;
    uint32_t last_ms;    /* the last key, hold release or setting change */
    uint32_t timeout_ms; /* 0: never */
    uint32_t holds;
} power_idle_t;

void power_idle_init(power_idle_t *p, uint32_t timeout_min, uint32_t now_ms);

/* A key event at now_ms. Returns true when the key must be consumed (the screen was OFF). */
bool power_idle_key(power_idle_t *p, uint32_t now_ms);

/* Advances the state by the time. Returns the state after it. */
power_state_t power_idle_tick(power_idle_t *p, uint32_t now_ms);

void power_idle_hold(power_idle_t *p, uint32_t now_ms);
void power_idle_release(power_idle_t *p, uint32_t now_ms);

/* A new "Screen off" value in minutes (0: never); the idle time restarts and the screen wakes. */
void power_idle_set_timeout(power_idle_t *p, uint32_t timeout_min, uint32_t now_ms);

/* The backlight percentage for the current state, given the brightness setting. */
uint8_t power_idle_level(const power_idle_t *p, uint8_t brightness);

const char *power_state_str(power_state_t st);
