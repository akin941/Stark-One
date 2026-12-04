# The emulator radio test image (ADR-0032, TASKS.md STARK-1007).
#
# esp-emu models no BLE controller and no 802.11 RF (ADR-0031 §6), so the radio
# scenarios (test/emu/radio/*.toml) run this image instead of the production one.
# It builds the repository's own main, every app and every component — with
# exactly two substitutions from ./components: stark_wifi_transport and
# stark_ble_transport (test-only fakes that inject spec-derived frames and
# adverts). It is a separate image from the storage test image on purpose: the
# storage image's five-substitution contract (ADR-0023) is unchanged, and each
# image is checked against its own allowlist by scripts/check_emu_image.py.
# Same sdkconfig defaults as production; ./partitions.csv must equal the
# production table row for row (check_emu_image.py enforces it).
cmake_minimum_required(VERSION 3.22.1)

get_filename_component(STARK_ROOT "${CMAKE_CURRENT_LIST_DIR}/../../.." ABSOLUTE)

file(GLOB stark_components LIST_DIRECTORIES true "${STARK_ROOT}/components/*")
file(GLOB stark_apps LIST_DIRECTORIES true "${STARK_ROOT}/apps/app_*")
list(FILTER stark_components EXCLUDE REGEX "/stark_wifi_transport$") # substitution 1 (ADR-0032)
list(FILTER stark_components EXCLUDE REGEX "/stark_ble_transport$")  # substitution 2 (ADR-0032)
set(EXTRA_COMPONENT_DIRS
    ${stark_components}
    ${stark_apps}
    "${STARK_ROOT}/main"
    "${CMAKE_CURRENT_LIST_DIR}/components/stark_wifi_transport"
    "${CMAKE_CURRENT_LIST_DIR}/components/stark_ble_transport"
)
set(SDKCONFIG_DEFAULTS "${STARK_ROOT}/sdkconfig.defaults")

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(stark-one-emu-radio)

set(STARK_EXTRA_STRICT_DIRS "${CMAKE_CURRENT_LIST_DIR}/components/stark_wifi_transport"
    "${CMAKE_CURRENT_LIST_DIR}/components/stark_ble_transport")
include(${STARK_ROOT}/cmake/stark_flags.cmake)
