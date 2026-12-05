# The USB-HID core (STARK-1201, ADR-0036): the US key map and boot-keyboard reports. All-pure
# L2 until STARK-1205 adds its service.
idf_component_register(
    SRCS
        "hid_keymap.c"
        "hid_report.c"
    INCLUDE_DIRS
        "include"
)
