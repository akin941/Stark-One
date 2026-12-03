/*
 * ble_svc.h — the pure BLE analysis step (TASKS.md STARK-1006, ADR-0027/0029):
 * fold one received advertising report into a bounded device list. The
 * host-testable heart of the service; stark_ble.c (target) only pumps the
 * NimBLE observer into it. No ESP-IDF, no I/O.
 *
 * A report is the advertiser address + its AD-structure payload (what a NimBLE
 * discovery event carries), not a raw PDU; the name is read with
 * ble_adv_find_ad. Only public advertised fields are kept (SECURITY_SCOPE §2).
 */
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "stark_err.h"

#define BLE_SVC_MAX_DEVICES 32u /* distinct advertisers tracked (bounded) */
#define BLE_SVC_NAME_MAX    29u /* a legacy-adv local name fits in 29 octets */

typedef struct {
    uint8_t addr[6];
    uint8_t addr_type; /* NimBLE own_addr_type-style: 0 public, 1 random, … */
    int8_t rssi_last;
    uint8_t name[BLE_SVC_NAME_MAX];
    uint8_t name_len; /* 0 when no local name has been seen */
} ble_device_t;

typedef struct {
    ble_device_t dev[BLE_SVC_MAX_DEVICES];
    uint16_t count;   /* distinct devices stored (<= max) */
    uint32_t reports; /* total advertising reports folded in */
} ble_svc_t;

/* Zero the device list. */
void ble_svc_init(ble_svc_t *s);

/*
 * Fold one advertising report (advertiser addr[6], addr_type, rssi, and its AD
 * payload ad[0..ad_len)) into the device list: update or add the device by
 * address, refresh its RSSI, and record its local name when present (via
 * ble_adv_find_ad). STARK_OK when counted; STARK_ERR_INVALID_ARG for a NULL
 * argument. The table is bounded — once full, a new address is ignored, not
 * overflowed. s and addr must be non-NULL (ad may be NULL only when ad_len is 0).
 */
stark_err_t ble_svc_on_report(ble_svc_t *s, const uint8_t addr[6], uint8_t addr_type, int8_t rssi,
                              const uint8_t *ad, size_t ad_len);
