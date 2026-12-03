/*
 * ble_svc.c — the pure BLE analysis step (STARK-1006, ADR-0027/0029). Fold one
 * advertising report into a bounded device list, reading the local name from
 * the AD payload with the STARK-1002 walker. Pure; only public advertised
 * fields are kept (SECURITY_SCOPE §2).
 */
#include "ble_svc.h"

#include <string.h>

#include "ble_adv.h"

void ble_svc_init(ble_svc_t *s)
{
    if (s != NULL) {
        memset(s, 0, sizeof(*s));
    }
}

/* Find the device with this address, or NULL. */
static ble_device_t *find_device(ble_svc_t *s, const uint8_t addr[6])
{
    for (uint16_t i = 0; i < s->count; i++) {
        if (memcmp(s->dev[i].addr, addr, 6) == 0) {
            return &s->dev[i];
        }
    }
    return NULL;
}

/* Copy the local name (complete preferred, else shortened) from the AD payload. */
static void read_name(ble_device_t *d, const uint8_t *ad, size_t ad_len)
{
    const uint8_t *val = NULL;
    uint8_t val_len = 0u;
    if (!ble_adv_find_ad(ad, ad_len, BLE_AD_NAME_COMPLETE, &val, &val_len)) {
        if (!ble_adv_find_ad(ad, ad_len, BLE_AD_NAME_SHORT, &val, &val_len)) {
            return;
        }
    }
    if (val_len > BLE_SVC_NAME_MAX) {
        val_len = BLE_SVC_NAME_MAX;
    }
    memcpy(d->name, val, val_len);
    d->name_len = val_len;
}

stark_err_t ble_svc_on_report(ble_svc_t *s, const uint8_t addr[6], uint8_t addr_type, int8_t rssi,
                              const uint8_t *ad, size_t ad_len)
{
    if (s == NULL || addr == NULL || (ad == NULL && ad_len != 0u)) {
        return STARK_ERR_INVALID_ARG;
    }
    s->reports++;

    ble_device_t *d = find_device(s, addr);
    if (d == NULL) {
        if (s->count >= BLE_SVC_MAX_DEVICES) {
            return STARK_OK; /* table full: counted the report, drop the new address */
        }
        d = &s->dev[s->count];
        memset(d, 0, sizeof(*d));
        memcpy(d->addr, addr, 6);
        d->addr_type = addr_type;
        s->count++;
    }
    d->rssi_last = rssi;
    if (d->name_len == 0u && ad_len > 0u) {
        read_name(d, ad, ad_len);
    }
    return STARK_OK;
}
