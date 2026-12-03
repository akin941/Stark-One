/*
 * ble_transport.c — the production BLE transport (STARK-1006, ADR-0027/0029):
 * the only NimBLE caller. A passive observer scan into a bounded queue; the
 * service drains it. Receive-only — no advertise/connect/transmit path exists
 * (ADR-0027 §3). Opened lazily by the service, never at boot (ADR-0028), so the
 * unmodelled BT path is not exercised in the emulator; the test image swaps this
 * file for a fake. Target-only.
 */
#include "stark_ble_transport.h"

#include <string.h>

#include "esp_err.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"

/* NOTE: NimBLE's os_mbuf.h has an inline int->uint16_t narrowing that trips our
 * -Wconversion (an error under ESP-IDF's -Werror). It is vendor code we must
 * include; suppress the warning only across these headers, exactly as
 * cmake/stark_flags.cmake drops -Wundef for ESP-IDF's public headers. Our own
 * code below keeps -Wconversion. */
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wconversion"
#include "host/ble_gap.h"
#include "host/ble_hs.h"
#include "nimble/nimble_port.h"
#include "nimble/nimble_port_freertos.h"
#pragma GCC diagnostic pop

/* One advertising report handed from the NimBLE host task to the service. */
typedef struct {
    uint8_t addr[6];
    uint8_t addr_type;
    int8_t rssi;
    uint8_t ad_len;
    uint8_t ad[STARK_BLE_AD_MAX];
} ble_rx_rec_t;

#define BLE_RX_QUEUE_LEN 16u

static QueueHandle_t s_queue;
static bool s_open;
static bool s_scanning;

/* NimBLE GAP callback (host-task context). Drops reports when the queue is full
 * — a survey tolerates loss and never blocks the stack. */
static int gap_event(struct ble_gap_event *event, void *arg)
{
    (void)arg;
    if (event->type != BLE_GAP_EVENT_DISC || s_queue == NULL) {
        return 0;
    }
    const struct ble_gap_disc_desc *d = &event->disc;
    ble_rx_rec_t rec;
    memset(&rec, 0, sizeof rec);
    memcpy(rec.addr, d->addr.val, 6);
    rec.addr_type = d->addr.type;
    rec.rssi = (int8_t)d->rssi;
    uint8_t n = d->length_data;
    if (n > STARK_BLE_AD_MAX) {
        n = STARK_BLE_AD_MAX;
    }
    rec.ad_len = n;
    if (n > 0u && d->data != NULL) {
        memcpy(rec.ad, d->data, n);
    }
    (void)xQueueSend(s_queue, &rec, 0);
    return 0;
}

static void start_scan(void)
{
    struct ble_gap_disc_params params;
    memset(&params, 0, sizeof params);
    params.passive = 1;           /* listen only — never send a scan request */
    params.filter_duplicates = 0; /* a survey wants repeats */
    (void)ble_gap_disc(BLE_OWN_ADDR_PUBLIC, BLE_HS_FOREVER, &params, gap_event, NULL);
    s_scanning = true;
}

/* NimBLE calls this once the controller/host are in sync. */
static void on_sync(void)
{
    start_scan();
}

static void host_task(void *param)
{
    (void)param;
    nimble_port_run(); /* returns when nimble_port_stop() is called */
    nimble_port_freertos_deinit();
}

stark_err_t stark_ble_transport_open(void)
{
    if (s_open) {
        return STARK_OK;
    }
    if (s_queue == NULL) {
        s_queue = xQueueCreate(BLE_RX_QUEUE_LEN, sizeof(ble_rx_rec_t));
        if (s_queue == NULL) {
            return STARK_ERR_NO_MEM;
        }
    }
    if (nimble_port_init() != ESP_OK) {
        return STARK_ERR_IO;
    }
    ble_hs_cfg.sync_cb = on_sync;
    nimble_port_freertos_init(host_task);
    s_open = true;
    return STARK_OK;
}

void stark_ble_transport_close(void)
{
    if (!s_open) {
        return;
    }
    if (s_scanning) {
        (void)ble_gap_disc_cancel();
        s_scanning = false;
    }
    if (nimble_port_stop() == 0) {
        nimble_port_deinit();
    }
    s_open = false;
    if (s_queue != NULL) {
        xQueueReset(s_queue);
    }
}

bool stark_ble_transport_rx(uint8_t *ad_buf, size_t cap, size_t *ad_len, uint8_t addr_out[6],
                            uint8_t *addr_type, int8_t *rssi, uint32_t timeout_ms)
{
    if (!s_open || s_queue == NULL || cap == 0u || ad_buf == NULL || ad_len == NULL ||
        addr_out == NULL || addr_type == NULL || rssi == NULL) {
        return false;
    }
    ble_rx_rec_t rec;
    if (xQueueReceive(s_queue, &rec, pdMS_TO_TICKS(timeout_ms)) != pdTRUE) {
        return false;
    }
    size_t n = rec.ad_len;
    if (n > cap) {
        n = cap;
    }
    memcpy(ad_buf, rec.ad, n);
    memcpy(addr_out, rec.addr, 6);
    *ad_len = n;
    *addr_type = rec.addr_type;
    *rssi = rec.rssi;
    return true;
}
