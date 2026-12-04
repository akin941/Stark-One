# 125 kHz tag decoding (STARK-1101…, ADR-0034). Pure, host-tested cores: Manchester
# demodulation of the envelope's edge durations (lf_demod.c) and EM4100 framing (em4100.c).
# All-pure L2 until STARK-1105 adds the read service.
idf_component_register(
    SRCS
        "lf_demod.c"
        "em4100.c"
    INCLUDE_DIRS
        "include"
    REQUIRES
        stark_err
)
