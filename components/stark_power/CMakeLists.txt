# Power management, part 1 (STARK-1301…, ADR-0038): the backlight's idle policy (power_idle.c),
# pure and host-tested. All-pure L2 until STARK-1302 adds its service.
idf_component_register(
    SRCS
        "power_idle.c"
    INCLUDE_DIRS
        "include"
)
