# USB firmware update (STARK-1502…1505, ADR-0040). STARK-1502: the pure core — the staged image's
# verifier (fw_image.c, with its own SHA-256, fw_sha256.c) and the update state machine
# (fw_update.c). No ESP-IDF header; host-tested in test/host. The OTA adapter joins in STARK-1503.
idf_component_register(
    SRCS
        "fw_image.c"
        "fw_sha256.c"
        "fw_update.c"
    INCLUDE_DIRS
        "include"
    REQUIRES
        stark_err
)
