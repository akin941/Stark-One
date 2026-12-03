/*
 * test_ble_svc.c — the pure BLE analysis step (TASKS.md STARK-1006,
 * ADR-0027/0029): advertising reports fold into a bounded device list, names
 * read from the AD payload. Pure; reports are built directly.
 */
#include <string.h>

#include "ble_svc.h"
#include "unity.h"

void setUp(void)
{}
void tearDown(void)
{}

static const uint8_t k_addr_a[6] = {0x00, 0x11, 0x22, 0x33, 0x44, 0x55};
static const uint8_t k_addr_b[6] = {0xAA, 0xBB, 0xCC, 0xDD, 0xEE, 0xFF};
/* AD payload: Flags + Complete Local Name "Stark". */
static const uint8_t k_ad_stark[] = {0x02, 0x01, 0x06, 0x06, 0x09, 'S', 't', 'a', 'r', 'k'};

static void test_counts_a_device(void)
{
    ble_svc_t s;
    ble_svc_init(&s);
    TEST_ASSERT_EQUAL(STARK_OK,
                      ble_svc_on_report(&s, k_addr_a, 1, -55, k_ad_stark, sizeof k_ad_stark));
    TEST_ASSERT_EQUAL_UINT16(1, s.count);
    TEST_ASSERT_EQUAL_UINT32(1, s.reports);
    TEST_ASSERT_EQUAL_MEMORY(k_addr_a, s.dev[0].addr, 6);
    TEST_ASSERT_EQUAL_INT8(-55, s.dev[0].rssi_last);
    TEST_ASSERT_EQUAL_UINT8(5, s.dev[0].name_len);
    TEST_ASSERT_EQUAL_MEMORY("Stark", s.dev[0].name, 5);

    /* Same address again: still one device, two reports, RSSI refreshed. */
    TEST_ASSERT_EQUAL(STARK_OK,
                      ble_svc_on_report(&s, k_addr_a, 1, -60, k_ad_stark, sizeof k_ad_stark));
    TEST_ASSERT_EQUAL_UINT16(1, s.count);
    TEST_ASSERT_EQUAL_UINT32(2, s.reports);
    TEST_ASSERT_EQUAL_INT8(-60, s.dev[0].rssi_last);

    /* A second address: two devices. */
    TEST_ASSERT_EQUAL(STARK_OK, ble_svc_on_report(&s, k_addr_b, 0, -70, NULL, 0));
    TEST_ASSERT_EQUAL_UINT16(2, s.count);
    TEST_ASSERT_EQUAL_UINT8(0, s.dev[1].name_len); /* no AD, no name */
}

static void test_bounded_table(void)
{
    ble_svc_t s;
    ble_svc_init(&s);
    for (unsigned int i = 0; i < BLE_SVC_MAX_DEVICES + 8u; i++) {
        uint8_t addr[6] = {0x10, 0x20, 0x30, 0x40, (uint8_t)(i >> 8), (uint8_t)i};
        TEST_ASSERT_EQUAL(STARK_OK, ble_svc_on_report(&s, addr, 1, -50, NULL, 0));
    }
    TEST_ASSERT_EQUAL_UINT16(BLE_SVC_MAX_DEVICES, s.count);
    TEST_ASSERT_EQUAL_UINT32(BLE_SVC_MAX_DEVICES + 8u, s.reports);
}

static void test_rejects_bad_input(void)
{
    ble_svc_t s;
    ble_svc_init(&s);
    TEST_ASSERT_EQUAL(STARK_ERR_INVALID_ARG, ble_svc_on_report(&s, NULL, 1, -50, NULL, 0));
    TEST_ASSERT_EQUAL(STARK_ERR_INVALID_ARG, ble_svc_on_report(&s, k_addr_a, 1, -50, NULL, 10));
    TEST_ASSERT_EQUAL_UINT16(0, s.count);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_counts_a_device);
    RUN_TEST(test_bounded_table);
    RUN_TEST(test_rejects_bad_input);
    return UNITY_END();
}
