# The USB-HID core (STARK-1201, ADR-0036): the US key map, boot-keyboard reports,
# the stark-hid v1 parser, the output policy (STARK-1202) and the runner (STARK-1203). All-pure
# L2 until STARK-1205 adds its service.
idf_component_register(
    SRCS
        "hid_keymap.c"
        "hid_policy.c"
        "hid_report.c"
        "hid_run.c"
        "hid_script.c"
    INCLUDE_DIRS
        "include"
)
