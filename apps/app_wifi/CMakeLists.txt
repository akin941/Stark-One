# Wi-Fi/BLE analysis (STARK-1007, ADR-0027…0030): a receive-only survey of the
# onboard radios — AP/frame and BLE-device counts, started lazily on entry.
idf_component_register(SRCS "app_wifi.c"
    REQUIRES stark_app stark_ui stark_event stark_wifi stark_ble stark_log stark_diag
    LDFRAGMENTS "linker.lf"
    WHOLE_ARCHIVE)
