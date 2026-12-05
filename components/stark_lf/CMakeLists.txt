# The LF lab module (STARK-1101…, ADR-0034/0035). Pure, host-tested cores: Manchester
# demodulation of the envelope's edge durations (lf_demod.c), EM4100 framing (em4100.c),
# HID Prox FSK2a with the H10301 format (hid_prox.c, STARK-1102) and the module-owner decision
# (lf_mod.c, STARK-1104). stark_lf.c binds the owner decision to stark_module and the
# transport (target and emulator). L3: the pure cores stay host-testable.
idf_component_register(
    SRCS
        "lf_demod.c"
        "em4100.c"
        "hid_prox.c"
        "lf_mod.c"
        "stark_lf.c"
    INCLUDE_DIRS
        "include"
    REQUIRES
        stark_err
        stark_module
    PRIV_REQUIRES
        stark_lf_transport
        stark_log
)
