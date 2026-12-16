# TASKS — STARK ONE implementation backlog

**How to use this file.** Work top to bottom. Take exactly one task, satisfy every
acceptance criterion, stop, and let it be reviewed. Do **not** batch tasks. Do **not**
implement anything a later task owns — an unused abstraction created early is a defect.

Every task is written to be completable in one focused session. If a task turns out to
be bigger than that, stop and split it rather than growing it.

**Legend:** `Deps` = task IDs that must be complete first. `AC` = acceptance criteria,
all of which must hold. Definition of done also requires [PROJECT.md §9](PROJECT.md).

---

# V0 — Wokwi core prototype

## STARK-0001 — Repository & toolchain bootstrap

**Goal.** A reproducible, empty-but-correct ESP-IDF project skeleton with pinned
toolchain and working scripts. No firmware logic.

**Files.** `CMakeLists.txt`, `sdkconfig.defaults`, `sdkconfig.defaults.esp32s3`,
`partitions.csv`, `.idf-version`, `.gitignore` (exists — extend if needed),
`scripts/{setup.sh,build.sh,fmt.sh,check.sh}`, `docs/DEVELOPMENT.md`.

**Deps.** none.

**Notes.**
* Verify the exact current ESP-IDF v6.1 patch tag at `https://github.com/espressif/esp-idf/releases` before pinning; record what you pinned and the date in `docs/DEVELOPMENT.md`. If v6.1 has a patch release (v6.1.x), pin that. Do not silently pin something else — if v6.1 is unavailable for any reason, use v6.0.3 and note the deviation (ADR-0003 designates it the fallback).
* `sdkconfig.defaults` must set at minimum: `CONFIG_IDF_TARGET="esp32s3"`, `CONFIG_ESPTOOLPY_FLASHSIZE_16MB=y`, `CONFIG_ESP_CONSOLE_UART_DEFAULT=y` (ADR-0015), `CONFIG_FREERTOS_HZ=1000`, `CONFIG_LOG_DEFAULT_LEVEL_INFO=y`, `CONFIG_PARTITION_TABLE_CUSTOM=y`, and PSRAM left disabled (ADR-0014).
* `partitions.csv` for V0: `nvs 24K`, `phy_init 4K`, `factory 4M`. Leave space for a later storage/OTA layout; do not add partitions V0 does not use.
* Project name `stark-one` so the ELF is `build/stark-one.elf` (WOKWI.md §3 depends on it).
* `scripts/setup.sh` asserts the IDF version and exits non-zero on mismatch.
* `scripts/build.sh` supports `--docker` to run the pinned image, so a machine without a local IDF can still build.

**Host tests.** none.

**Wokwi/manual.** `scripts/build.sh` succeeds locally and via `--docker`.

**AC.**
1. `idf.py build` succeeds from a clean tree with zero warnings.
2. `docker run --rm -v $PWD:/p -w /p espressif/idf:<pinned> idf.py build` succeeds and produces an identical `build/stark-one.elf` size (±0 bytes is not required; the build must simply succeed).
3. `.idf-version` contains the pinned tag and `scripts/setup.sh` fails loudly on a mismatched environment.
4. `git status` is clean after a build (no generated files tracked).
5. `docs/DEVELOPMENT.md` documents: install, build, flash, monitor, Docker path, and the pinned versions with the date they were verified.

---

## STARK-0002 — Minimal boot & `stark_log`

**Goal.** The device boots, prints identifiable banner lines, and has a logging facade
the rest of the firmware uses instead of `esp_log` directly.

**Files.** `main/{CMakeLists.txt,stark_main.c}`, `components/stark_err/**`,
`components/stark_log/**`.

**Deps.** STARK-0001.

**Notes.**
* `stark_err.h` per ARCHITECTURE §5 — header-only, no dependencies, plus `stark_err_str()` in a `.c`.
* `stark_log` wraps `esp_log` with `STARK_LOGI/W/E/D(tag, fmt, ...)`. It exists so a file sink can be added at V0.2 without touching call sites — do not add the sink now.
* `app_main` logs a banner: firmware name, version (from git describe via CMake, falling back to `dev`), build timestamp, IDF version, chip revision, free heap.
* Log tags are per-component, uppercase-free snake: `"board"`, `"ui"`, `"input"`.

**Host tests.** `stark_err_str()` returns a non-NULL distinct string for every enum
value (a compile-time-complete switch, no `default:` — so adding an error code breaks
the build until it is named).

**Wokwi/manual.** Not yet (no diagram until STARK-0003); verify with `idf.py monitor`
or defer observation to STARK-0003.

**AC.**
1. Boot prints `boot: stark-one <version> idf=<ver> heap=<n>`.
2. No direct `ESP_LOG*` call exists outside `components/stark_log`.
3. Build clean; `stark_err` has no include dependencies at all.

---

## STARK-0003 — Wokwi baseline: `diagram.json` + `wokwi.toml`

**Goal.** The firmware from STARK-0002 runs in Wokwi and its serial output is visible.

**Files.** `diagram.json`, `wokwi.toml`, `docs/DEVELOPMENT.md` (Wokwi section).

**Deps.** STARK-0002.

**Notes.**
* Start with the **board only** plus the status LED — do not model the panel or buttons yet; each is introduced by the task that brings it up. This keeps the diagram diffable and each failure attributable.
* `wokwi.toml` exactly as in [WOKWI.md §3](WOKWI.md).
* **Board attrs must model the physical SKU** (ESP32-S3-WROOM-1-N16R8):
  `attrs: { "flashSize": "16", "psramSize": "8", "psramType": "octal" }`.
  Firmware keeps `CONFIG_SPIRAM` **off** (ADR-0014) — the point is to prove V0 runs on
  the production SKU without using PSRAM.
* `flashSize` and `psramSize` are documented Wokwi attributes. **`psramType` is not
  confirmed in Wokwi's public docs** — set it, then verify the simulator accepts the
  diagram without warnings and that boot is unaffected. Record the result in WOKWI.md §4:
  if it is ignored or rejected, remove it, keep `psramSize: "8"`, and state plainly that
  the simulator models PSRAM size but not interface mode. Do not leave it unverified.
* Confirm the real Wokwi pin-label strings for `board-esp32-s3-devkitc-1` while authoring, and write them down in WOKWI.md §4 if they differ from what is documented there.

**Host tests.** none.

**Wokwi/manual.** VS Code extension: simulator starts, serial shows the STARK-0002
banner within 2 s.

**AC.**
1. Simulator boots the built firmware with no manual file selection.
2. The banner line appears in the Wokwi serial monitor.
3. `diagram.json` is 2-space formatted, contains only the board (+ LED once STARK-0008 lands), and is committed alongside `wokwi.toml`.
4. Board attrs declare 16 MB flash and 8 MB PSRAM; the `psramType` question is resolved one way or the other and the answer is written into WOKWI.md §4.
5. Boot succeeds with `CONFIG_SPIRAM` disabled on the PSRAM-equipped simulated SKU, and the banner's reported flash size is 16 MB.

---

## STARK-0004 — CI pipeline (build + format + secrets)

**Goal.** Every push is built and linted identically to a developer's machine.

**Files.** `.github/workflows/ci.yml`, `.clang-format` (exists — verify),
`scripts/{fmt.sh,check.sh}`.

**Deps.** STARK-0002.

**Notes.**
* Two jobs for now: `lint` (clang-format check + gitleaks) and `firmware` (build in `espressif/idf:<pinned>` + `idf.py size` artifact). Host tests and Wokwi jobs are added by STARK-0005 and STARK-0021 respectively — do not stub them.
* `fmt.sh` formats `main/`, `components/`, `apps/`, `test/`; `--check` mode returns non-zero on any diff.
* Fail the build if `dependencies.lock` changes during CI.

**Host tests.** none.

**Wokwi/manual.** Push a branch; both jobs must pass.

**AC.**
1. CI green on a clean tree.
2. Deliberately misformatting a file fails `lint` (verify once, then revert).
3. A deliberately added dummy secret string fails `gitleaks` (verify once, then revert).
4. Build job uses the pinned image tag, not `latest`.

---

## STARK-0005 — Host test harness

**Goal.** A fast, sanitised host unit-test project with one real test, wired into CI.

**Files.** `test/host/**`, `scripts/test_host.sh`, `.github/workflows/ci.yml` (add the
`host` job).

**Deps.** STARK-0002.

**Notes.**
* Standalone CMake project per [TESTING.md §2](TESTING.md); Unity pinned by exact tag.
* `-Wall -Wextra -Werror -fsanitize=address,undefined`, C11.
* `test/host/support/stark_hal_host.c` provides the fake clock and fake GPIO array now — it is used from STARK-0011 onwards, but the harness needs a shape to build against. Keep it to the four functions ARCHITECTURE §6.2 lists; nothing speculative.
* The one real test: `stark_err_str()` completeness from STARK-0002.
* Add `gcovr` coverage reporting as an artifact (not a gate yet).

**Host tests.** The harness itself.

**Wokwi/manual.** `scripts/test_host.sh` runs green on macOS and in CI on Linux.

**AC.**
1. `scripts/test_host.sh` builds and runs in < 10 s from cold, < 2 s incremental.
2. The host project compiles with **no ESP-IDF include paths** — verify by grepping the generated compile commands for `esp-idf`.
3. CI `host` job passes on both `ubuntu-latest` and `macos-latest`.
4. A deliberately failing assert fails the job (verify once, then revert).

---

## STARK-0006 — `stark_board`: pin map & board init

**Goal.** One authoritative place for wiring; nothing else in the firmware names a GPIO.

**Files.** `components/stark_board/**` (`include/stark_board.h`, `stark_board.c`,
`board_devkitc1.c`, `Kconfig`), `scripts/check_pins.py`.

**Deps.** STARK-0002.

**Notes.**
* Structures exactly as ARCHITECTURE §6.1; pin values exactly as [HARDWARE.md §2](HARDWARE.md).
* `stark_board_init()` in this task does: configure the status LED as output, configure the six key GPIOs as inputs with pull-ups, and initialise the SPI2 bus (`spi_bus_initialize`, max transfer = `320 * BAND_H * 2`). It does **not** touch the panel.
* Kconfig: `STARK_BOARD_DEVKITC1` (default). Add the `PCB_R1` symbol **only** when that board exists — no empty variants.
* `scripts/check_pins.py` parses `board_devkitc1.c` and `diagram.json` and asserts they agree; it must tolerate signals not yet present in the diagram (report, do not fail) but must fail on a *mismatch*.
* Assert at init that no two assigned pins collide, and that no assigned pin falls in 26–37, 19–20, 43–46 (log and `stark_panic()` — a wiring mistake must not be subtle).

**Host tests.** Pin-collision and reserved-range validation logic extracted to a pure
function `stark_board_validate(const stark_board_pins_t*)` and tested with a good map,
a colliding map, and a reserved-pin map.

**Wokwi/manual.** Boot logs `board: devkitc1 pins ok spi2 ready`.

**AC.**
1. No GPIO number appears anywhere outside `components/stark_board` (grep-verifiable).
2. `check_pins.py` passes and is wired into the `lint` CI job.
3. `stark_board_validate()` rejects the two bad maps in host tests.
4. Boot log line present.

---

## STARK-0007 — `stark_hal`: time, GPIO, PWM port

**Goal.** The thin port layer that lets cores be host-testable.

**Files.** `components/stark_hal/**` (`include/stark_hal.h`, `stark_hal_esp.c`),
`test/host/support/stark_hal_host.c` (implement against the same header).

**Deps.** STARK-0006, STARK-0005.

**Notes.**
* Exactly the API in ARCHITECTURE §6.2 — time, GPIO, PWM. **No SPI wrapper.** Resist the urge to abstract more; anything not consumed by a V0 task must not exist.
* `stark_hal_now_us()` uses `esp_timer_get_time()` on target and a settable counter on host.
* PWM uses LEDC; channel allocation is caller-specified (buzzer = channel 0, backlight = channel 1) and documented in the header.
* `stark_err_from_esp()` lives here.

**Host tests.** Fake clock advances only when told; fake GPIO read returns the last
written value; PWM calls record their arguments for inspection.

**Wokwi/manual.** Covered by STARK-0008.

**AC.**
1. Both implementations compile against the identical header, with no `#ifdef` in the header.
2. Host implementation is used by at least one passing test.
3. Header documents the LEDC channel allocation.

---

## STARK-0008 — Status LED heartbeat

**Goal.** First visible sign of life; validates board init + HAL + timers end to end.

**Files.** `components/stark_board/stark_board.c` (or a tiny `stark_led.c` inside it),
`main/stark_main.c`, `diagram.json` (add LED + 330 Ω resistor on GPIO 18).

**Deps.** STARK-0007, STARK-0003.

**Notes.**
* `esp_timer` periodic callback, 1 Hz, 10 % duty (short blink) — a distinctive pattern so a stuck LED is obvious.
* Keep it in `stark_board`; it is board plumbing, not a service worth its own component yet.

**Host tests.** none (pure plumbing).

**Wokwi/manual.** LED blinks in the simulator at 1 Hz.

**AC.**
1. LED visibly blinks in Wokwi.
2. `expect-pin` on GPIO 18 can observe both states (verified manually now; scripted in STARK-0021).
3. `diagram.json` updated and `check_pins.py` still passes.

---

## STARK-0009 — `stark_event` core (pure)

**Goal.** The event bus data structure, fully host-tested, with no FreeRTOS in sight.

**Files.** `components/stark_event/{include/stark_event.h,stark_event_core.c,
include/stark_event_core.h}`, `test/host/test_event.c`.

**Deps.** STARK-0005.

**Notes.**
* Types and API exactly as ARCHITECTURE §6.3. Fixed capacity, caller-provided storage, injected lock (a no-op lock on host).
* Overflow drops the **oldest** and increments `dropped`.
* Subscriber table: max 8, each with a type mask; `dispatch()` returns how many events it delivered and never recurses.
* Publishing from within a handler must be safe (it lands in the ring and is delivered on the next dispatch, not this one) — test it.

**Host tests.** Everything in [TESTING.md §2](TESTING.md) under *Event bus*, plus
publish-from-handler.

**Wokwi/manual.** none.

**AC.**
1. All listed host cases pass under ASan/UBSan.
2. `stark_event_core.c` includes nothing but `<stdint.h>`, `<stdbool.h>`, `<string.h>` and its own headers.
3. Coverage over the core ≥ 90 %.

---

## STARK-0010 — `stark_event` port (FreeRTOS binding)

**Goal.** One global bus usable from tasks, with a blocking wait for the UI loop.

**Files.** `components/stark_event/stark_event.c`, `Kconfig`.

**Deps.** STARK-0009, STARK-0007.

**Notes.**
* Global bus with static storage sized by `STARK_EVENT_QUEUE_LEN` (default 32).
* Mutex as the injected lock; a binary/counting semaphore signalled on publish so
  `stark_event_wait(timeout_ms)` can block the UI task.
* `stark_event_publish()` stamps `ts_us` from `stark_hal_now_us()` if the caller left it zero.
* **Do not** add an ISR-safe publish path in V0 — no producer needs it (input uses an `esp_timer` callback, which is a task context).

**Host tests.** none (the port is thin by construction).

**Wokwi/manual.** A temporary throwaway check is acceptable during development but must
not be committed; real coverage arrives with STARK-0012.

**AC.**
1. `stark_event_wait()` returns promptly on publish and honours its timeout.
2. No allocation after `stark_event_init()`.
3. `stark_event_stats()` exposes `published`/`dropped`/`max_depth`.

---

## STARK-0011 — `stark_input` core: debounce & repeat FSM (pure)

**Goal.** Deterministic key semantics, proven on the host before any GPIO is involved.

**Files.** `components/stark_input/{include/stark_input.h,input_core.c,
include/input_core.h}`, `test/host/test_input_core.c`.

**Deps.** STARK-0009.

**Notes.**
* Signature: `size_t input_core_update(input_core_t *c, uint8_t raw_bitmap, uint32_t now_ms, input_action_t *out, size_t max_out)`.
* Timings per ARCHITECTURE §6.6: 20 ms debounce, 500 ms long-press, 400 ms repeat delay, 120 ms repeat interval. Put them in named constants, not literals.
* `REPEAT` only for UP/DOWN/LEFT/RIGHT. `LONG` is emitted once while held; `SHORT` on release only if `LONG` was not emitted.
* Keys are independent; no chord handling in V0 (leave no hook for it either).

**Host tests.** The full *Input FSM* list in [TESTING.md §2](TESTING.md), driven by an
explicit `now_ms` timeline — no sleeping.

**Wokwi/manual.** none.

**AC.**
1. All FSM cases pass; coverage ≥ 90 %.
2. Timings are named constants and are exercised by boundary tests (19 ms vs 21 ms; 499 ms vs 501 ms).
3. The core has no ESP-IDF or FreeRTOS includes.

---

## STARK-0012 — `stark_input` service: sampling & events

**Goal.** Real buttons produce real events on the bus.

**Files.** `components/stark_input/input_service.c`, `diagram.json` (add six buttons),
`main/stark_main.c`.

**Deps.** STARK-0011, STARK-0010, STARK-0008.

**Notes.**
* 5 ms periodic `esp_timer` reads the six pins via `stark_hal_gpio_read()` (active-low → invert into the bitmap), runs the core, publishes `STARK_EVT_KEY`.
* The callback must be short and must never block; if the bus is full, the drop counter is the signal — do not retry in the callback.
* Log `key: <NAME> <action>` at DEBUG for scenario use; keep the wording stable (TESTING.md §4).
* Diagram: six `wokwi-pushbutton` parts arranged as a D-pad diamond + OK centre + BACK right, `bounce: 1`.

**Host tests.** none beyond STARK-0011.

**Wokwi/manual.** Press each button in the simulator; the matching `key:` line appears
exactly once per press, once per release.

**AC.**
1. All six keys are distinguishable and correctly named in the log.
2. Holding a direction key produces repeats at the configured cadence; OK/BACK do not repeat.
3. `diagram.json` matches the pin map (`check_pins.py` green).
4. No dropped events over a 30 s button-mashing session (`stark_event_stats()` reports 0).

---

## STARK-0013 — `stark_gfx` core: surfaces & primitives (pure)

**Goal.** Drawing that is correct by test, with no hardware anywhere near it.

**Files.** `components/stark_gfx/{include/stark_gfx.h,gfx_surface.c,gfx_draw.c}`,
`test/host/{test_gfx.c,support/ppm_dump.c}`.

**Deps.** STARK-0005.

**Notes.**
* Types and API per ARCHITECTURE §6.4. RGB565, native endianness; the panel-side byte order is STARK-0015's problem.
* `origin_x/origin_y` translation is mandatory from the first commit — retrofitting it later would touch every call site.
* Clipping is checked in one shared helper; every primitive goes through it.
* No allocation: surfaces wrap caller-provided memory.

**Host tests.** The *gfx* list in [TESTING.md §2](TESTING.md); on failure, dump the
surface to `.ppm` as a test artifact.

**AC.**
1. Clipping is correct at all four edges and for fully-outside rectangles (no writes at all — verify with guard bytes around the buffer).
2. `origin` translation verified: the same logical draw lands in the correct rows for band 0 and band 3.
3. Coverage ≥ 85 %; zero ASan findings.

---

## STARK-0014 — `stark_gfx` text: 1bpp fonts

**Goal.** Readable text with measurable width.

**Files.** `components/stark_gfx/{gfx_font.c,include/gfx_font.h,fonts/font_mono16.c}`,
`tools/fontconv.py`, `test/host/test_text.c`.

**Deps.** STARK-0013.

**Notes.**
* One font in this task: 8×16 monospace, ASCII 0x20–0x7E, generated by `tools/fontconv.py` from a public-domain source font. **Record the source font and its licence** in `components/stark_gfx/fonts/README.md`; do not embed a font of unknown provenance.
* `gfx_text()` decodes UTF-8 and renders a fallback glyph for unmapped code points. Turkish/Latin-1 glyph coverage is V0.1 — the decoder ships now so the API never changes.
* `gfx_text_width()` must exactly match what `gfx_text()` draws (test it by rendering and measuring the painted extent).

**Host tests.** The *text* list in [TESTING.md §2](TESTING.md).

**Wokwi/manual.** none yet.

**AC.**
1. Width function and rendered extent agree for 20 varied strings including multi-byte UTF-8.
2. Rendering is clipped correctly mid-glyph at a surface edge.
3. Font provenance and licence documented.
4. `tools/fontconv.py` is reproducible: re-running it regenerates a byte-identical `.c`.

---

## STARK-0015 — ILI9341 bring-up

**Goal.** Pixels on the simulated panel.

**Files.** `components/stark_display/{include/stark_display.h,display_panel.c,Kconfig}`,
`diagram.json` (add `wokwi-ili9341`), `idf_component.yml` (add `espressif/esp_lcd_ili9341`).

**Deps.** STARK-0006, STARK-0013.

**Notes.**
* **Pin the component exactly:** `espressif/esp_lcd_ili9341: "==2.1.0"` in `idf_component.yml` — an exact version, not `^2.0.0`. Commit the resulting `dependencies.lock`. If 2.1.0 fails to build against ESP-IDF v6.1 or misbehaves during bring-up, fall back to **`"==2.0.2"`** (the documented fallback, ADR-0004), record the reason in `docs/DEVELOPMENT.md`, and re-commit the lock.
* `esp_lcd_panel_io_spi` on SPI2 + `esp_lcd_new_panel_ili9341`; rotation 1 (landscape 320×240) by default; expose `swap_xy`/`mirror_x`/`mirror_y`/`bgr`/`invert` via Kconfig with defaults that match Wokwi.
* Drive RST (GPIO 14) and backlight (GPIO 21, LEDC channel 1) even though Wokwi models neither (ADR-0010) — do not connect them in the diagram.
* This task's deliverable is a test pattern only: `stark_display_test_pattern()` filling colour bars + a 1 px border, called from `app_main` temporarily. The band pipeline is STARK-0016.
* Commit `dependencies.lock` with the resolved component version.

**Host tests.** none (pure port).

**Wokwi/manual.** Colour bars appear within 1 s of boot, correct orientation, correct
colours (red bar is red — if not, the BGR default is wrong; fix the default, do not
swap colours in `stark_gfx`).

**AC.**
1. 320×240 landscape test pattern renders correctly in Wokwi.
2. Panel init errors return `stark_err_t` and cause a logged `stark_panic()`, not a silent black screen.
3. `idf_component.yml` pins an **exact** version (`==2.1.0`, or `==2.0.2` with the reason recorded); `dependencies.lock` is committed and CI verifies the build does not modify it.
4. SPI clock is Kconfig-driven with a 40 MHz default and a documented 20 MHz breadboard recommendation.

---

## STARK-0016 — Band rendering pipeline

**Goal.** `stark_display_render(area, fn, ctx)` — the API the whole UI is built on.

**Files.** `components/stark_display/display_render.c`, `stark_display.h`.

**Deps.** STARK-0015, STARK-0014.

**Notes.**
* Two DMA-capable band buffers of `320 × STARK_DISPLAY_BAND_H × 2` bytes from `heap_caps_malloc(MALLOC_CAP_DMA | MALLOC_CAP_INTERNAL)` at init; ping-pong so the CPU renders band N+1 while band N transfers.
* Walk only the bands intersecting `area`; set `surface.origin_*` per band; call `fn` once per band.
* Replace the temporary test-pattern call with a render callback that draws the same pattern through the new API, then delete the old path.
* Log `display: init 320x240 band=40 bufs=2x25600` once at init.

**Host tests.** The band-walking arithmetic (which bands intersect which area, and the
origin computed for each) extracted as a pure function and tested: single-band areas,
areas spanning exactly a boundary, full-screen, empty, out-of-bounds.

**Wokwi/manual.** The test pattern is pixel-identical to STARK-0015's, and a partial
render of a 50×30 region updates only that region.

**AC.**
1. Full-screen render produces no visible seams at band boundaries.
2. A partial render touches only the requested region (verified visually by rendering a coloured rect over an existing pattern).
3. Full-screen refresh duration is **logged** (`display: full refresh <N> ms`) and recorded in `docs/measurements.md` as informational. It is **not** a gate here — the ≤ 60 ms target is verified on hardware at V1 prototype (ADR-0011).
4. Band-walk host tests pass.
5. Rendering the same content via one full-screen call and via several partial calls produces an identical final image.

---

## STARK-0017 — `stark_ui`: screen stack & status bar

**Goal.** A navigable UI shell with damage tracking.

**Files.** `components/stark_ui/{include/stark_ui.h,ui_stack.c,ui_statusbar.c,
ui_theme.h}`.

**Deps.** STARK-0016, STARK-0010.

**Notes.**
* `stark_screen_t` and the stack API exactly as ARCHITECTURE §6.7. Stack depth 8, static.
* `stark_ui_tick()`: drain events → offer to the top screen → if damage is non-empty, call `stark_display_render()` with the union of damage and clear it.
* Status bar: 16 px tall, title from the top screen's `name`, right side reserved (battery/SD/clock arrive later — draw nothing there now, do not draw placeholders that will be mistaken for features).
* Colours centralised in `ui_theme.h` as named constants from the first commit.
* Frame cap: `STARK_UI_TARGET_FPS` (30) — sleep on `stark_event_wait()` with the remaining frame budget.

**Host tests.** none directly (the stack is thin; the model tests come with the menu).

**Wokwi/manual.** A trivial screen that fills its area and shows its title renders; a
second pushed screen replaces it; `stark_ui_pop()` restores the first with a correct
full redraw.

**AC.**
1. Push/pop works to depth 3 with correct redraws.
2. An unhandled BACK at the root is a no-op (no crash, no pop past zero).
3. No allocation in `stark_ui_tick()`.
4. Idle CPU: with no events, the UI task blocks and does not busy-render (verifiable by the absence of repeated render logs at DEBUG).

---

## STARK-0018 — List menu widget + menu model

**Goal.** The primary navigation surface.

**Files.** `components/stark_ui/{ui_menu.c,include/ui_menu.h,ui_menu_model.c,
include/ui_menu_model.h}`, `test/host/test_menu_model.c`.

**Deps.** STARK-0017, STARK-0011.

**Notes.**
* Split strictly: `ui_menu_model.c` is pure arithmetic (selection, scroll window, paging, wrap) and is host-tested; `ui_menu.c` renders it and handles keys.
* Rendering: item height 24 px, ~9 visible rows below the status bar, selection highlighted by inverted colours, a scroll indicator at the right when the list overflows.
* Damage: moving the selection invalidates **only** the two affected rows, not the screen. This is the task where that discipline is established.
* Log `menu: sel=<n> "<title>"` at INFO on every selection change (CI asserts on it).
* LEFT/RIGHT page by one screen; UP/DOWN wrap.

**Host tests.** The *menu model* list in [TESTING.md §2](TESTING.md).

**Wokwi/manual.** Navigate a 12-item list: wrap works, scrolling works, only the
affected rows repaint (visually verifiable by a deliberate slow render during
development).

**AC.**
1. Model host tests pass, coverage ≥ 90 %.
2. Selection move repaints exactly two rows.
3. `menu:` log line is emitted with the exact documented format.
4. A 1-item and a 0-item list render sensibly.

---

## STARK-0019 — `stark_app`: explicit static registry, lifecycle, launcher

**Goal.** Apps exist as independent modules and can be launched from the menu.

**Files.** `components/stark_app/{include/stark_app.h,include/app_list.h,
app_registry.c,app_manager.c}`.

**Deps.** STARK-0018.

**Notes.**
* **Explicit static registration (ADR-0009).** `app_list.h` declares `extern const stark_app_t app_<name>;` for each app; `app_registry.c` holds one array:
  ```c
  static const stark_app_t *const stark_apps[] = { &app_about, &app_inputtest, … };
  ```
  **No linker sections, no linker fragment, no `__start_/__stop_` symbol walking.** That approach was considered and rejected for V0 — it is harder to debug and can silently drop apps under section garbage collection. It stays a documented future option; do not implement it now.
* `stark_app_t` has **no `caps_required` field** in V0. Capability bits, module discovery and disabled menu entries are introduced as one coherent unit at V0.5 (STARK-0502/0505). Do not add the field, an enum, or a placeholder.
* `stark_app_launch(id)`: `on_start` → `stark_ui_push(screen)`; BACK from the app screen → `stark_ui_pop()` → `on_stop`. An `on_start` failure logs and returns to the menu — it must never panic.
* Log `app: start <id>` / `app: stop <id>` at INFO; log the whole registry at boot (`app: registry n=4 about,inputtest,…`).
* Root menu is built from the registry, sorted by category then title.

**Host tests.** Registry sorting/grouping as a pure function (stable order for equal
categories; empty registry; single entry), and `stark_app_find()` lookup including the
not-found case.

**Wokwi/manual.** Covered by STARK-0020.

**AC.**
1. Adding an app requires exactly one new directory plus one `extern` declaration and one array line — and nothing else.
2. Boot logs the full registry contents.
3. A deliberately failing `on_start` returns to the menu with a logged error and no crash (verify with a temporary fault-injection app, then remove it).
4. `grep -r "caps_required\|STARK_CAP_\|ld.fragment" components/ apps/` returns nothing.

---

## STARK-0020 — V0 applications: About, Input Test, Display Test, Buzzer Test

**Goal.** Four small apps that exercise the platform and prove the extension recipe.

**Files.** `apps/app_about/**`, `apps/app_inputtest/**`, `apps/app_displaytest/**`,
`apps/app_buzzertest/**`, `components/stark_buzzer/**`.

**Deps.** STARK-0019, STARK-0007.

**Notes.**
* `stark_buzzer` first: LEDC channel 0, `stark_buzzer_tone(hz, ms)` and a small
  non-blocking sequence player driven by `esp_timer`. UI feedback hooks: a 20 ms click
  on selection change, a 60 ms low buzz on a rejected BACK/disabled item.
* **About:** firmware version, IDF version, chip model/revision, flash size, free heap,
  uptime, board name. Refreshes once per second; the perfect place to prove partial
  redraws.
* **Input Test:** a live view of the six keys showing state and the last action, plus
  press counters. This is the app that makes input regressions obvious.
* **Display Test:** colour bars, a gradient, a 1 px grid, a text sample, and a
  full-screen refresh timer showing measured FPS (displayed and logged as
  informational — the FPS *gate* is a hardware criterion, ADR-0011).
* **Buzzer Test:** a few fixed tones and a short melody; OK plays, BACK exits.
* Each app ≤ ~150 lines. If one grows past that, the widget it wants belongs in
  `stark_ui` — raise it as a separate task rather than inflating the app.

**Host tests.** none (presentation only). Any formatting helper (e.g. uptime → string)
that appears goes in `stark_ui` with a host test.

**Wokwi/manual.** Launch each app from the menu, interact, return with BACK.

**AC.**
1. All four apps launch, render, respond to keys, and exit cleanly.
2. Heap after launching and exiting each app 10 times is within 1 kB of the baseline (no leaks) — checked via the About screen's free-heap reading.
3. Buzzer is audible in Wokwi and UI click feedback works.
4. Display Test renders correctly and reports a plausible, non-zero FPS figure; the measured value is recorded in `docs/measurements.md` as informational and is not a pass/fail threshold in simulation.
5. About reports the correct board name, 16 MB flash and the expected internal heap for a PSRAM-disabled build on the simulated N16R8 SKU.

---

## STARK-0021 — V0 integration, CI scenarios, and milestone close-out

**Goal.** V0 is verified end to end, automatically, and documented.

**Files.** `test/scenarios/{v0-boot.yaml,v0-boot-and-menu.yaml,v0-input-matrix.yaml}`,
`scripts/test_wokwi.sh`, `.github/workflows/ci.yml` (add the Wokwi job),
`docs/measurements.md`, `README.md` (status update).

**Deps.** STARK-0020.

**Notes.**
* Scenarios per [WOKWI.md §6](WOKWI.md) and [TESTING.md §4](TESTING.md). Keep each ≤ 20 s.
* `boot: ui_ready in <N> ms` is added to `stark_main` here if not already present. Scenarios assert on the **presence and ordering** of the line; they must not assert on `<N>` (ADR-0011, [TESTING.md §1.1](TESTING.md)).
* Add a boot-time `diag: heap=<n>` line for the heap assertion (this is the minimal diagnostics needed now; the full `stark_diag` component is V0.1 — do not build it here). Heap **is** a legitimate simulation gate.
* CI: full scenario set on pull requests, `v0-boot.yaml` only on push, to respect the simulation-minute quota.
* `docs/measurements.md` gets two clearly separated sections: **Simulated (informational)** — boot-to-menu, refresh time, FPS, binary size, heap; and **Hardware (gated, V1 prototype)** — left empty with the target values listed, to be filled in at that milestone.

**Host tests.** Whole suite must be green.

**Wokwi/manual.** All three scenarios pass headlessly via `scripts/test_wokwi.sh`.

**AC.**
1. Every V0 exit criterion in [ROADMAP.md](ROADMAP.md) is demonstrably met, with the evidence recorded in `docs/measurements.md`.
2. All three scenarios pass in CI, and none of them asserts on a wall-clock value.
3. `grep -ri wokwi components/ apps/ main/` returns nothing (no simulator conditionals).
4. Coverage report shows ≥ 80 % over the four pure cores.
5. `docs/measurements.md` separates simulated-informational from hardware-gated figures, with the V1 targets listed but unfilled.
6. README status updated from "planning" to "V0 complete".

---

# V0.1 — architecture hardening

**Scope source:** [ROADMAP.md](ROADMAP.md) "V0.1". Nothing outside that scope is planned
here; nothing from V0.2+ is pulled forward (no storage, no settings persistence, no
capability bits, no radios).

**Numbering.** V0.1 keeps the milestone-prefixed convention (`STARK-01NN`). The
provisional split listed here while V0 was open has been re-cut in execution order:
text work moves ahead of the dialog (the dialog wraps its message), theme and the
registry move ahead of the first new V0.1 app, and one infrastructure task
(`STARK-0100`) settles V0 debt first. Old → new: 0101 → 0101, 0105 → 0102, 0102 →
0105, 0103 → 0106, 0104 → 0107, 0106 → 0108, 0107 → 0109, 0108 → 0110; 0103 (theme)
and 0104 (registry + hello app) are new splits of ROADMAP scope items.

**Validation (ADR-0017).** Wokwi is optional and never required. Throughout V0.1 a
"Wokwi scenario" means an emulator scenario `test/emu/<same name>.toml` asserting the
same log lines (the soak is `test/emu/soak/v01-soak.toml`); a "screenshot" means a
host render check at the display boundary — the screen rendered into a memory surface
by the production drawing code on a host display test port and compared pixel by
pixel (docs/VALIDATION.md §3.3, §3.4); a "throwaway build" runs in the emulator. Evidence
that needs a real panel, switch, piezo or LED is labelled *physical, deferred to HIL*.
Per-task wording is updated as each task is taken up.

**Hardware.** None. V0.1 runs on the unchanged V0 circuit (`diagram.json`, HARDWARE.md
§2). No task needs a physical device; every behavioural criterion is verified in Wokwi,
every pure function on the host. Performance figures stay informational (ADR-0011).

**Exit-criteria map** (ROADMAP V0.1):

| Exit criterion | Proven by |
| --- | --- |
| 1. A new "hello" app in one new component directory, < 120 lines, no edits to `components/` | STARK-0104 (ADR-0016), re-checked in STARK-0110 |
| 2. Modal confirm dialog works and is covered by a Wokwi scenario | STARK-0105 (`v01-dialog.yaml`) |
| 3. Event-drop counters zero over a 60 s scenario; overruns reported, not gated | STARK-0109 (counters, `drops=` gate), STARK-0110 (`v01-soak.yaml`) |
| 4. Diagnostics app displays live heap and FPS | STARK-0109 |

**Planning debt audit** (recorded at V0 close; disposition decided here):

| Item | Disposition |
| --- | --- |
| `scripts/check_layers.py` referenced (ROADMAP V0 scope, ARCHITECTURE §10, TESTING §3, AGENTS.md) but never created | **V0.1 infrastructure**, STARK-0100 — V0.1 adds components and must not do so unguarded |
| Five `menu "STARK"` blocks produce five STARK menus instead of ARCHITECTURE §9's single one | **V0.1 infrastructure**, STARK-0100 |
| `-Wshadow -Wconversion -Wundef -Wdouble-promotion` promised for `stark_*` firmware components (TESTING §3) but only the host build uses any of them | **V0.1 infrastructure**, STARK-0100 (found during this audit) |
| `clang-tidy` gate and the ±10 % binary-size flag (TESTING §3/§7) never implemented | **Infrastructure debt register** below — not a V0.1 exit criterion; TESTING.md marks them *not yet active* |
| Physical performance measurements | **Deferred** to V1 prototype, unchanged (ADR-0011) |
| Push CI runs only `v0-boot` | **By design** (TESTING §4, quota) — not debt. V0.1 scenarios join the pull-request set; the 60 s soak runs on dispatch (STARK-0110) |
| No physical hardware validated | **Deferred** to V1 prototype; V0.1 needs none |

---

## STARK-0100 — V0 infrastructure debt: layer checker, one STARK menu, strict warnings

**Goal.** The three V0 guarantees that exist only on paper become mechanical before V0.1
adds components.

**Layer.** Tooling / build. No firmware behaviour changes.

**Files.** `scripts/check_layers.py` (new), `scripts/check.sh`, `.github/workflows/ci.yml`
(lint step), `CMakeLists.txt` (root: warning flags), `main/Kconfig.projbuild` (new),
`components/*/Kconfig` → `components/*/Kconfig.stark` (rename, content unchanged),
any `stark_*`/`app_*`/`main` source the new warnings flag, ARCHITECTURE.md §9/§10,
TESTING.md §3/§7, docs/DEVELOPMENT.md §7.

**Deps.** STARK-0021.

**Notes.**
* **Layer table** (component granularity, the one `check_layers.py` encodes and
  ARCHITECTURE §10 documents): `stark_err` universal; L0 `stark_board`; L1 `stark_hal`,
  `stark_log`; L2 `stark_gfx` (the only all-pure component); L3 `stark_event`,
  `stark_input` (each an L2 core plus an L3 port), `stark_display`, `stark_buzzer`;
  L4 `stark_ui`, `stark_app`; L5 every `apps/app_*`; `main` is the composition root and
  may require anything.
* **Rules:** a `REQUIRES`/`PRIV_REQUIRES` entry must name a strictly lower layer,
  `stark_err`, a platform (non-`stark_`, non-`app_`) component, or an edge on the
  explicit sideways allowlist — today exactly `stark_input → stark_event` and
  `stark_app → stark_ui`. `stark_gfx` and `stark_err` may require no platform
  component. No component other than `main` may require an `app_*`; apps may not
  require each other. A `stark_*` component missing from the table fails the check
  ("unclassified"), so every new component forces an explicit layer decision recorded
  in ARCHITECTURE §10 in the same change.
* Parse `idf_component_register(...)` argument lists from every
  `components/*/CMakeLists.txt`, `apps/*/CMakeLists.txt` and `main/CMakeLists.txt`
  (keywords `REQUIRES`, `PRIV_REQUIRES`; tokens end at the next upper-case keyword).
  Standard library only; output names the offending file and edge.
* **One STARK menu.** ESP-IDF renders each component `Kconfig` as its own menu, so five
  `menu "STARK"` blocks give five menus. Rename each component's file to
  `Kconfig.stark` (ESP-IDF no longer auto-includes it) and add one
  `main/Kconfig.projbuild` holding `menu "STARK"` with one explicit `rsource` line per
  component file — explicit like the app registry, no globbing. Symbol names,
  defaults, ranges and help text do not change.
* **Warnings.** Enable `-Wshadow -Wconversion -Wundef -Wdouble-promotion` on every
  `stark_*` component, every `app_*` and `main`, from one place: after `project()` in
  the root `CMakeLists.txt`, walk `BUILD_COMPONENTS` and add the flags `PRIVATE` to
  each matching non-interface `COMPONENT_LIB`. Fix what they find in our code. A flag
  whose only diagnostics originate *inside vendor headers* and cannot be fixed in our
  code is left disabled, with the evidence (flag, header, sample diagnostic) written
  into TESTING.md §3 — no `-Wno-*`, no pragma, no owner decision needed.

**Host tests.** Whole suite green (unchanged).

**Emulator/runtime.** The three emulator scenarios (`test/emu/v0-*.toml`) pass unchanged
(behaviour must not move). Evidence also accepted: the runtime artifact rebuilt
byte-identical to the pre-task `main` under the same pinned toolchain and inputs, which
carries the earlier runtime evidence over (ADR-0017).

**AC.**
1. `python3 scripts/check_layers.py` passes on the tree and runs in `scripts/check.sh`
   and the CI `lint` job.
2. On throwaway copies, each of these fails naming the edge: `stark_ui` added to
   `stark_display`'s `REQUIRES`; `app_about` added to `stark_app`'s; `app_about` added to
   `app_inputtest`'s; a new `components/stark_x/` not in the table; `esp_timer` added to
   `stark_gfx`.
3. After `rm -rf build sdkconfig`, `grep -c '^# STARK$' sdkconfig` is `1`, and the
   `CONFIG_STARK_*` lines of `build/config/sdkconfig.h` are identical to STARK-0021's.
4. The flags enabled under the Notes rule reach every `stark_*`, `app_*` and `main` compile
   command in `build/compile_commands.json` and no vendor component's; the build has 0
   warnings. (Outcome: `-Wshadow -Wconversion -Wdouble-promotion` enabled; `-Wundef` left
   off with its vendor-header evidence in TESTING §3.)
5. `grep -rn "Wno-\|diagnostic ignored" components/ apps/ main/` returns nothing new.
6. ARCHITECTURE §9/§10, TESTING §3/§7 and docs/DEVELOPMENT.md describe the checker, the
   sideways allowlist and the flags as they now are.

**Out of scope.** clang-tidy, size-regression reporting (debt register), any runtime
change, new Kconfig symbols.

**Integration.** Every later V0.1 task that adds a component or a sideways edge updates
the table and ARCHITECTURE §10 in the same commit (STARK-0109 adds `stark_diag`).

**CI.** `lint` gains `check_layers.py`; firmware compile flags change (a failing warning
now fails `firmware`).

**Hardware.** None. **Security.** None.

---

## STARK-0101 — Multi-rect damage coalescing + UI frame statistics

**Goal.** Distant invalidations stop repainting everything between them, and every
frame is counted so overruns and render failures are observable.

**Layer.** L4 (`stark_ui`) with a pure, host-tested damage set (like `ui_menu_model`).

**Files.** `components/stark_ui/{ui_damage.c,include/ui_damage.h,ui_stack.c,include/stark_ui.h,CMakeLists.txt}`,
`test/host/{test_ui_damage.c,CMakeLists.txt}`, ARCHITECTURE.md §6.7.

**Deps.** STARK-0100.

**Notes.**
* `ui_damage_t` holds up to `UI_DAMAGE_MAX` (4) non-overlapping rectangles.
  `ui_damage_add()` ignores empty rects; merges the new rect with every stored rect it
  overlaps or shares an edge with (cascading until no stored pair overlaps or touches);
  appends otherwise; and, when that would exceed 4, merges the pair (over the stored
  rects plus the new one) whose union grows total area least — ties to the lowest index
  pair. `ui_damage_clear()`, `ui_damage_empty()`, iteration by index. Pure, no
  ESP-IDF, 32-bit arithmetic like `gfx_clip()`.
* `stark_screen_t.damage` becomes a `ui_damage_t`; screens keep using
  `stark_ui_invalidate()` (zero-initialised = empty, so existing designated
  initialisers stay valid). Each tick builds the frame set (top screen's damage plus
  status-bar damage), clears the sources, and calls `stark_display_render()` once per
  rect, clipped to the display. Rects never overlap, so no pixel is drawn twice.
* **Frame statistics:** `stark_ui_stats_t { uint32_t frames, renders, overruns,
  render_errors, last_frame_us, max_frame_us; }` and `stark_err_t
  stark_ui_stats(stark_ui_stats_t *out)`. A frame is a tick that rendered; `renders`
  counts display calls; an overrun is a rendering tick whose dispatch-plus-render time
  exceeds `1 000 000 / CONFIG_STARK_UI_TARGET_FPS` µs; a failed
  `stark_display_render()` increments `render_errors` (and keeps the existing
  `ui: render failed:` log). The UI task is the counters' only writer; each is a C11
  atomic, so any task may snapshot them (STARK-0109 reads them from the `esp_timer`
  task) — an individual counter is always consistent, a snapshot may straddle one
  frame. (Atomics rather than a `portMUX` keep `stark_ui` buildable on the host UI test
  port.) Each overrun logs `ui: overrun <us> us` at DEBUG.
* Replace the single `ui: render x,y wxh` DEBUG line with one per rect.

**Host tests.** `test_ui_damage.c`: disjoint rects stay separate; overlap and shared
edge merge; cascade (a rect bridging two stored rects leaves one); fifth rect triggers
the least-growth merge (and its tie rule); empty/negative rects ignored; a seeded
property test (≥ 1 000 random sequences on a 64×48 canvas) checks after every add that
stored rects never overlap and cover every added pixel. 100 % lines of `ui_damage.c`.

**Host UI test port / emulator** (ADR-0017; docs/VALIDATION.md §3.3).
* `test_ui_launcher.c`: in the launcher (four apps, list fits), UP from the first item
  wraps to the last and renders exactly two 24 px row rects, not one spanning rect; the
  launcher golden is unchanged.
* Frame statistics on the port's fake clock: an app screen whose render advances the
  clock past the 33 333 µs budget counts one overrun (and `max_frame_us` records it); a
  frame inside the budget counts none; an idle tick counts no frame; a render forced to
  fail increments `render_errors` by one; `frames`/`renders` match the render calls
  seen. Deterministic, host-only — overrun *values* stay informational (ADR-0011).
* The three emulator scenarios pass unchanged.

**AC.**
1. Host tests pass; `ui_damage.c` at 100 % line coverage.
2. The wrap move repaints two rows (two rects), shown by the host UI port's render log.
3. `overruns` and `render_errors` count as specified (host UI port assertions).
4. `stark_ui_stats()` is callable from any task (atomic counters; documented in the
   header); STARK_ERR_INVALID_ARG for NULL.
5. No allocation in the render path; V0 scenarios green; ARCHITECTURE §6.7 updated.

**Out of scope.** Displaying the stats (STARK-0109), a widget tree, damage inside
`stark_display`, changing band height or FPS.

**Integration.** STARK-0105 (overlay dialog) and STARK-0109 (diag) consume this.

**CI.** Adds a host test file. **Hardware.** None; overrun *gating* is V1. **Security.** None.

---

## STARK-0102 — Text: Latin-1 + Turkish glyphs, a 6×10 font, wrapping

**Goal.** Every Latin-1 and Turkish letter renders, a smaller font exists for dense
screens, and text can wrap into a box.

**Layer.** L2 (`stark_gfx`, pure) + host tooling.

**Files.** `components/stark_gfx/fonts/{misc-fixed-8x13-latin.bdf,font_mono16.c,misc-fixed-6x10-latin.bdf,font_mono10.c,README.md}`
(the `-ascii` subset is replaced), `components/stark_gfx/{gfx_font.c,include/gfx_font.h,CMakeLists.txt}`,
`tools/fontconv.py`, `scripts/check.sh` (font-reproducible for both fonts),
`test/host/{test_text.c,test_wrap.c,CMakeLists.txt}`, `apps/app_displaytest/app_displaytest.c`
(text samples), ARCHITECTURE.md §6.4.

**Deps.** STARK-0100.

**Notes.**
* **Coverage:** both fonts span U+0020..U+017F (Basic Latin, Latin-1 Supplement, Latin
  Extended-A) — includes Ç ç Ğ ğ İ ı Ö ö Ş ş Ü ü. `gfx_font_t` stays a contiguous
  range: `fontconv.py generate --fill-missing` writes the fallback glyph's bitmap for
  every code point in range the source lacks (U+007F..U+009F), so "unmapped → fallback"
  still holds and the struct and `gfx_text()` do not change.
* **Sources:** X.Org misc-fixed `8x13` (as STARK-0014) and `6x10`, both from Ubuntu
  24.04 `xfonts-base`, converted with `pcf2bdf`, subset to the range above. Verify the
  6x10 BDF's `COPYRIGHT` property says public domain before using it; if it does not,
  stop and write an ADR (public domain is the V0 font rule). README records package,
  version and sha256 of each source, like STARK-0014.
* **Second font:** `gfx_font_mono10` — 6×10 cells, baseline from the BDF's
  `FONT_ASCENT`, fallback `?`. Flash cost ≈ 352 × 10 B; mono16 grows to ≈ 352 × 16 B.
* **Wrapping** (pure, in `gfx_font.c`):
  `size_t gfx_text_line(const gfx_font_t *f, const char *utf8, int16_t max_w, const char **next)`
  returns the byte length of the first line that fits `max_w`, breaking after the last
  U+0020 that fits, at `\n` (consumed, never drawn), or mid-word when one word is wider
  than `max_w`; a line always holds at least one code point (no infinite loop at tiny
  widths); spaces at a break are skipped into `*next`; multi-byte sequences are never
  split and each malformed byte counts as one cell (as `gfx_text()` draws it).
  `int16_t gfx_text_lines(f, utf8, max_w)` counts lines;
  `int16_t gfx_text_box(s, f, gfx_rect_t box, int16_t line_gap, utf8, fg, bg, transparent)`
  draws top-aligned lines inside `box` (line pitch `f->h + line_gap`), stops before a
  line that would cross the box bottom, and returns the lines drawn.
* Display Test adds two sample lines: `ÇĞİÖŞÜ çğıöşü äéñß` in mono16 and the same in
  mono10.

**Host tests.** Every Turkish letter and a Latin-1 sample render their own glyph (bitmap
≠ fallback); U+0080 renders the fallback; mono10 widths are 6 px per code point;
wrap: exact fit, one-cell overflow, long word hard-broken, runs of spaces,
leading/trailing spaces, `\n`, multi-byte character at the break, `max_w` below one
cell, empty string, NULL font/string/next; `gfx_text_box` clips at the box bottom and its
return equals `gfx_text_lines` when everything fits. `gfx_font.c` ≥ 95 % lines.

**Host UI test port / emulator** (ADR-0017). `test_ui_displaytest.c` runs the real
Display Test screen on the host UI port: both sample rows (mono16 at y 180, mono10 at
y 200) are pixel-identical to a direct `gfx_text()` render of the same string, and the
rendered frame is inspected once. `test/emu/v01-displaytest.toml` launches Display
Test on the production image (new font tables on the target, continuous refresh, no
fault) and leaves it. Panel glass: physical, deferred to HIL.

**AC.**
1. Host tests pass at the coverage above.
2. `scripts/check.sh` regenerates both subsets and both C tables byte-identically.
3. On the host UI port, Display Test's two sample rows match the direct render.
4. Font provenance and licence for both fonts are documented; both are public domain.
5. Flash growth recorded in the PR (informational); heap unchanged (fonts are `const`).

**Out of scope.** Proportional or anti-aliased fonts, bold, glyphs above U+017F,
combining characters, RTL, hyphenation, text input.

**Integration.** STARK-0105 (dialog message) and STARK-0109 (Diagnostics, mono10) use it.

**CI.** Adds host tests; `lint`'s `check.sh` covers the second font. **Hardware.** None.
**Security.** None; licensing: public-domain sources only.

---

## STARK-0103 — Theme centralisation

**Goal.** Apps draw with the platform's palette and layout, never with literal colours,
the literal 320/240 or the status-bar height.

**Layer.** L4 (`stark_ui`) public header; L5 apps migrated.

**Files.** `components/stark_ui/include/stark_theme.h` (new, public; replaces the
private `ui_theme.h`), `components/stark_ui/{ui_stack.c,ui_menu.c,ui_statusbar.c}`,
`components/stark_ui/include/stark_ui.h` (content-area helper),
`apps/app_{about,inputtest,displaytest,buzzertest}/*.c`, ARCHITECTURE.md §6.7.

**Deps.** STARK-0101.

**Notes.**
* `stark_theme.h` holds every UI colour and layout constant: `STARK_THEME_BG`, `_FG`,
  `_ACCENT`, `_WARN`, `_DISABLED`, `_SEL_BG/_SEL_FG`, status-bar colours, scroll colours,
  `STARK_THEME_STATUSBAR_H`, row height, text insets. Existing values keep their current
  colours (no visual change). `ui_theme.h` is removed and its users include the public
  header.
* `gfx_rect_t stark_ui_content_rect(void)` — the area below the status bar, from
  `stark_display_width/height()`.
* Apps replace literal colours with theme names and literal geometry (`320`, `16`,
  `224`) with `stark_ui_content_rect()`. Display Test keeps its literal test-pattern
  colours (colour bars and gradient are the *subject* of that app) — they stay, named
  locally.

**Host tests.** None (constants); the suite stays green.

**Host UI test port** (ADR-0017). Frame goldens recorded **before** the change —
launcher, Input Test (idle and with a key held), Buzzer Test, Display Test — are
unchanged after it (`test_ui_launcher.c`, `test_ui_apps.c`). About needs ESP-IDF
chip/flash/heap APIs and cannot run on the host: `_Static_assert`s pin the theme values
it now uses to its former literals, and the emulator scenarios still launch it.

**AC.**
1. No app contains a literal colour, display dimension or status-bar height other than
   Display Test's named pattern colours (review grep for `GFX_RGB565`, `320`, `240`,
   `16 +` in `apps/` attached to the PR).
2. No UI colour or layout literal remains in `components/stark_ui/*.c`.
3. The before/after frames are identical for the launcher and the four apps (host
   goldens + About's pinned values).
4. V0 scenarios green; ARCHITECTURE §6.7 names `stark_theme.h` as the palette contract.

**Out of scope.** Runtime theme switching, dark/light themes, new colours beyond what
STARK-0105/0107 need (they add theirs to this header when they arrive — so `_ACCENT`
and `_WARN` from the notes land with their first user, not here).

**Integration.** Every later V0.1 widget and app uses `stark_theme.h`.

**CI.** None new. **Hardware.** Colours are verified physically at V1 (BGR flag).
**Security.** None.

---

## STARK-0104 — App registry at the composition root + hello app (ADR-0016)

**Goal.** Adding an app touches no file under `components/` (ROADMAP V0.1 exit 1), and a
minimal hello app proves it.

**Layer.** L4 (`stark_app` API), composition root (`main`), L5 (`apps/app_hello`).

**Files.** `components/stark_app/{app_registry.c (removed),include/app_list.h (removed),app_manager.c,app_internal.h,include/stark_app.h}`,
`main/{app_registry.c,app_registry.h,CMakeLists.txt,stark_main.c}` (new registry),
`apps/app_hello/**` (new), `apps/README.md`, `test/scenarios/*.yaml` (launcher order),
ARCHITECTURE.md §6.8/§11, DECISIONS.md (ADR-0016 status → implemented).

**Deps.** STARK-0103.

**Notes.**
* ADR-0016: the explicit static array and its `extern` declarations move from
  `components/stark_app/` to `main/app_registry.{c,h}`; `stark_app_init(const
  stark_app_t *const *apps, size_t count)` receives it (dependency injection from the
  composition root). Everything ADR-0009 decided stays: explicit, static, one line per
  app, no linker sections, registry logged at boot.
* `app_hello`: id `hello`, title `Hello`, category `Examples`; one screen that draws
  "Hello, STARK ONE" and the uptime with theme colours, refreshing once a second through
  the About pattern; < 120 lines including its `CMakeLists.txt`. It is the reference
  for the extension recipe and stays in the firmware.
* Launcher order changes (category "Examples" sorts first until STARK-0107); update the
  V0 scenarios' `menu: sel=` expectations in this commit (log contract, TESTING §4).

**Host tests.** `test_app_catalog.c` unchanged and green.

**Emulator / host** (ADR-0017). `test/emu/v01-hello.toml`: `app: registry n=5 …,hello`
at boot, OK launches Hello (the first launcher row), `hello: uptime=` logs its
once-a-second refresh, BACK → `app: stop hello`. The host UI port's tests inject their
registries through `stark_app_init()` like `main` does (NULL array/entry rejected).

**AC.**
1. `git diff --stat` of the commit that adds `apps/app_hello/` plus its registry line
   touches only `apps/app_hello/**` and `main/app_registry.{c,h}` — shown by making it a
   separate commit in the PR (every commit carries the `STARK-0104:` subject; a third
   commit carries the scenario-expectation and doc updates the new launcher order
   implies); `wc -l apps/app_hello/*` < 120.
2. `grep -rn "app_about\|app_hello" components/` returns nothing.
3. Hello launches, renders, exits; V0 scenarios updated and green.
4. `check_layers.py` still passes (main may reference apps; nothing else does).
5. ARCHITECTURE §6.8/§11 and `apps/README.md` describe the new two-step recipe;
   ADR-0016 records the change and ADR-0009 points to it.

**Out of scope.** Link-time registration (ADR-0009 revisit, STARK-0506), capability
fields (V0.5), more than one screen per app.

**Integration.** Every later app (App Test, Diagnostics) follows the new recipe.

**CI.** Scenario expectations change. **Hardware.** None. **Security.** None.

---

## STARK-0105 — Modal dialog: confirm and alert

**Goal.** A modal confirm/alert helper any screen can open, built to be the future
transmit-confirmation primitive (docs/SECURITY_SCOPE.md §4.2).

**Layer.** L4 (`stark_ui`); L5 test app.

**Files.** `components/stark_ui/{ui_dialog.c,ui_dialog_layout.c,include/ui_dialog.h,ui_stack.c,include/stark_ui.h,include/stark_theme.h,CMakeLists.txt}`,
`apps/app_apptest/**` (new), `main/app_registry.{c,h}`,
`test/host/{test_dialog_layout.c,CMakeLists.txt}`, `test/scenarios/v01-dialog.yaml`,
ARCHITECTURE.md §6.7, TESTING.md §4 (prefix).

**Deps.** STARK-0102, STARK-0104.

**Notes.**
* API (`ui_dialog.h`):
  `typedef enum { STARK_DIALOG_CANCEL, STARK_DIALOG_OK } stark_dialog_result_t;`
  `typedef void (*stark_dialog_done_fn)(stark_dialog_result_t r, void *ctx);`
  `stark_err_t stark_ui_dialog_confirm(const char *title, const char *message, stark_dialog_done_fn done, void *ctx);`
  `stark_err_t stark_ui_dialog_alert(const char *title, const char *message, stark_dialog_done_fn done, void *ctx);`
  One static dialog: STARK_ERR_BUSY while one is open, STARK_ERR_STATE before
  `stark_ui_init()`, STARK_ERR_INVALID_ARG for NULL title. Title (≤ 31 bytes) and
  message (≤ 159 bytes) are **copied**, truncated on a UTF-8 boundary.
* **Keys.** Confirm: OK short → OK; BACK short → CANCEL; every other key is consumed
  and ignored. Alert: OK or BACK short → OK. An OK/BACK short counts only if its PRESS
  arrived while the dialog was open, so a queued or in-flight key can never confirm.
  No timeout, no default-OK, no auto-confirm — confirmation is always a deliberate new
  OK press. `done` (optional) runs after the dialog is popped, so it may push a screen
  or open another dialog.
* **Overlay rendering.** `stark_screen_t` gains `bool overlay`. While an overlay is on
  top, each band renders the screen beneath (clipped to the content area) and then the
  overlay; events go only to the overlay; its push redraws the full content once, later
  frames repaint only the overlay's damage. An overlay above an overlay is rejected
  (STARK_ERR_BUSY).
* **Layout** (pure `ui_dialog_layout()`, host-tested): 280 px wide box centred in the
  content area; title row (mono16), message wrapped with `gfx_text_lines()` to at most
  4 lines (the rest clipped), a hint row `OK: confirm  BACK: cancel` (alert: `OK`) in
  mono10; 2 px accent border. Colours join `stark_theme.h`.
* Logs (INFO, reserved prefix `dialog:`): `dialog: open "<title>"`, `dialog: ok`,
  `dialog: cancel`.
* **App Test** (`apps/app_apptest`, id `apptest`, title `App Test`, category `Tests`): a
  `ui_menu` with `Confirm dialog` (OK: logs `apptest: confirmed` and, from `done`, opens
  an alert titled `Done`; cancel: logs `apptest: cancelled`) and `Alert dialog` (logs
  `apptest: alert closed`). ≤ 150 lines. STARK-0108 extends it.

**Host tests.** `test_dialog_layout.c`: box centred and inside the content area; 1-, 4-
and 6-line messages (6 clips to 4); empty message; title longer than the box truncates
at a code-point boundary. 100 % lines of `ui_dialog_layout.c`.

**Emulator / host UI port** (ADR-0017). `test/emu/v01-dialog.toml` on the production
image: App Test → `Confirm dialog` → `dialog: open "Confirm"` → BACK → `dialog: cancel`,
`apptest: cancelled`, no `app: stop` → OK again → OK → `dialog: ok`, `apptest: confirmed`,
`dialog: open "Done"` → OK → `dialog: ok` → `Alert dialog` → OK → `apptest: alert closed`
→ BACK → `app: stop apptest`. `test_ui_dialog.c` on the host UI port: border pixels at
the computed box, App Test's menu visible outside it, status bar unchanged, the copied
message rendered exactly, BUSY cases, and the held-key rule (a press delivered before
the dialog opens, its SHORT after — which only a test port can schedule exactly).

**AC.**
1. `v01-dialog.toml` passes in CI; on the host UI port the dialog's pixels match the
   layout.
2. Holding OK while opening the dialog (press before open, release after) does **not**
   confirm — on the host UI port, `done` is not called and no `dialog: ok` is logged
   until a fresh OK press.
3. Dialog strings are copied (the App Test caller passes a stack buffer; documented).
4. `done` may open a dialog: the `Done` alert opens from the confirm's `done` in the
   scenario (no BUSY).
5. Host tests pass at the coverage above; ARCHITECTURE §6.7 documents overlays;
   TESTING §4 lists `dialog:`.

**Out of scope.** Buttons with focus, text input, lists inside dialogs, dialog stacking,
toasts/timeouts, transmit logic itself (V0.3/V0.6 use this dialog).

**Integration.** STARK-0106 cancels dialogs on long-BACK; STARK-0108 shows the fault
alert; radio milestones build their TX confirmation on it.

**CI.** New scenario in the pull-request set; new host test. **Hardware.** None.
**Security.** This is the SECURITY_SCOPE §4.2 confirmation primitive: default is
cancel, confirmation needs a fresh deliberate OK, nothing confirms on its own.

---

## STARK-0106 — Navigation: long-BACK home, repeat timing, OK+BACK chord reservation

**Goal.** BACK held returns to the root from anywhere, repeat timing is tunable at
build time without code edits, and OK+BACK is reserved for a future soft reset.

**Layer.** L2 (`input_core`), L3 (`stark_input` service, Kconfig), L4 (`stark_ui`).

**Files.** `components/stark_input/{input_core.c,include/input_core.h,include/stark_input.h,input_service.c,Kconfig.stark}`,
`components/stark_ui/{ui_stack.c,include/stark_ui.h,ui_menu.c}`, `main/Kconfig.projbuild`
(if the menu lists files), `test/host/test_input_core.c`,
`test/emu/v01-navigation.toml`, ARCHITECTURE.md §6.6/§6.7.

**Deps.** STARK-0105.

**Notes.**
* **Timing injection:** `typedef struct { uint16_t debounce_ms, long_ms, repeat_delay_ms,
  repeat_interval_ms; } input_core_timing_t;` and `stark_err_t input_core_init(input_core_t *c,
  const input_core_timing_t *t)` (NULL = the current defaults 20/500/400/120;
  STARK_ERR_INVALID_ARG unless `repeat_interval_ms ≥ 40`, `repeat_delay_ms ≥ debounce_ms`,
  `long_ms > debounce_ms`). The core stays Kconfig-free. The service passes
  `CONFIG_STARK_INPUT_REPEAT_DELAY_MS` (400, range 150–1000) and
  `CONFIG_STARK_INPUT_REPEAT_INTERVAL_MS` (120, range 40–500). Runtime adjustment (a
  settings value) is V0.2's, which owns the settings consumer.
* **Chord:** when OK and BACK are both debounced-pressed (the second press arrives while
  the first is held), the core emits one `STARK_KEY_CHORD` action (new, appended to
  `stark_key_action_t`; `key = STARK_KEY_OK`) and suppresses SHORT and LONG for both keys
  until both are released (PRESS/RELEASE still flow). The input service logs
  `key: OK+BACK chord`. `stark_ui` consumes the chord globally and logs
  `ui: chord reserved` — no other effect in V0.1.
* **Long-BACK home:** `stark_ui` intercepts BACK `LONG` before the top screen sees it
  and calls `stark_err_t stark_ui_pop_to_root(void)` (public — STARK-0108 reuses it): pops
  every screen above the root top-down, each through the normal pop path (so app
  `on_stop` runs and an open dialog's `done` gets CANCEL), then redraws the root.
  Logs `ui: home depth=<n>`; at the root, a reject buzz and `ui: home at root`.
* **Polish:** LEFT/RIGHT paging that cannot move (already at an end) gives the reject
  buzz instead of silence.

**Host tests.** `test_input_core.c`: NULL timing = old behaviour (every existing case
green); custom timing honoured (delay/interval edges); invalid timing rejected; chord in
both orders; chord suppresses SHORT and LONG for both keys; release of one chord key
then re-press of it while the other is still held does not re-emit CHORD until both
were released; OK then BACK after OK's LONG still chords (BACK's LONG suppressed).
`input_core.c` stays at 100 % lines.

**Emulator / host UI port** (ADR-0017). `test/emu/v01-navigation.toml` on the production
image: App Test → `Confirm dialog` → BACK held 700 ms → `key: BACK long`,
`dialog: cancel`, `app: stop apptest`, `ui: home depth=2`; held again at the root →
`ui: home at root`; OK+BACK together → `key: OK+BACK chord`, `ui: chord reserved`, and
no `app: start` or `key: OK short` after it (`forbid_after`). `test_ui_navigation.c` on
the host UI port: the same unwinding and its log order, the reject buzz at the root,
the chord activating nothing, `stark_ui_pop_to_root()` directly, and the paging reject.

**AC.**
1. Host tests pass at 100 % of `input_core.c`.
2. `v01-navigation.toml` passes in CI.
3. Kconfig ranges enforce valid timing; defaults reproduce V0 timings exactly (the V0
   input-matrix scenario passes unchanged).
4. `stark_ui_pop_to_root()` documented (never pops the root; STARK_ERR_STATE before
   init); ARCHITECTURE §6.6/§6.7 updated (chord, long-BACK, timing).

**Out of scope.** The soft reset itself, runtime repeat settings (V0.2), repeat
acceleration, other chords.

**Integration.** STARK-0108 crash containment uses `stark_ui_pop_to_root()`.

**CI.** New scenario. **Hardware.** "Repeat timing feels right" is V1 checklist item 5;
the Kconfig makes that tuning a config change. **Security.** OK+BACK is reserved so no
app can bind it (future soft reset must not be preemptable by an app).

---

## STARK-0107 — Menu: category headers, icons, paging across headers

**Goal.** The launcher groups apps under category headers with icons, in an order the
registry controls.

**Layer.** L4 (`stark_ui` menu, `stark_app` launcher); L5 apps (icons, categories).

**Files.** `components/stark_ui/{ui_menu.c,ui_menu_model.c,include/ui_menu.h,include/ui_menu_model.h,include/stark_theme.h}`,
`components/stark_app/{app_catalog.c,app_internal.h,app_manager.c,include/stark_app.h}`,
`apps/*/app_*.c` (icon + category), `main/app_registry.c` (order),
`test/host/{test_menu_model.c,test_app_catalog.c}`, `test/scenarios/*.yaml`,
ARCHITECTURE.md §6.7/§6.8.

**Deps.** STARK-0106.

**Notes.**
* `ui_menu_item_t` gains `bool header` (a section title: accent colour, never selected
  or activated) and `const uint8_t *icon` (optional 16×16 1bpp, `gfx_blit_1bpp` layout,
  drawn at the row's left; labels shift right when the menu has any icon). `disabled`
  stays a generic rendering state — nothing sets it from hardware before V0.5.
* Model: header rows are non-selectable (reusing the enabled-callback path, so moves
  and paging already skip them). New rule: when the selection lands on the first row
  of the window and the row above it is non-selectable, the window scrolls up one so
  that header stays visible. Paging never lands on a header.
* `stark_app_t` gains `const uint8_t *icon` (optional). Every built-in app gets an icon.
* **Category order = registry order:** categories appear in the order their first app
  appears in the registry; apps within a category sort by title (stable). Pure
  `app_catalog_layout()` produces the header/app sequence (host-tested). Registry order
  becomes about, (diagnostics at STARK-0109), inputtest, displaytest, buzzertest,
  apptest, hello → **System**: About; **Tests**: App Test, Buzzer Test, Display Test,
  Input Test; **Examples**: Hello.
* Test apps move to category `Tests`. `menu: sel=<n>` indexes rows including headers;
  update every scenario's expectations in this commit.

**Host tests.** Model: header reveal on upward move and on wrap to the top; paging over
headers; all-header list has no selection. Catalog: category order by first
appearance; stable title sort within; empty categories impossible; NULL category
groups as "". `ui_menu_model.c` and `app_catalog.c` ≥ 95 % lines.

**Host UI test port / emulator** (ADR-0017). `test_ui_apps.c` pins the launcher with the
"Tests" header and the real apps' icons (frame golden, inspected), checks the header's
accent pixels and one icon bit for bit at its computed position; `test_ui_launcher.c`
pins the headered V0-style launcher. Every emulator scenario follows the new rows
(`v0-boot-and-menu` navigates across the Tests header).

**AC.**
1. Host tests pass at the coverage above.
2. The launcher frame on the host UI port matches its golden, with header and icon
   pixels asserted explicitly.
3. All scenarios updated and green.
4. `stark_app_t.icon` optional (NULL renders no icon, label unshifted only if no item
   has one); ARCHITECTURE §6.7/§6.8 updated.

**Out of scope.** Nested submenus, capability-driven disabling (V0.5), per-user
ordering, icon files on storage.

**Integration.** Diagnostics (STARK-0109) slots into System by registry position.

**CI.** Scenario expectations change. **Hardware.** None. **Security.** None.

---

## STARK-0108 — App lifecycle: worker helper, join contract, crash containment

**Goal.** Apps can run background work safely, stopping an app always joins its worker
before `on_stop`, and a failing app unwinds to the launcher instead of panicking.

**Layer.** L4 (`stark_app`); L5 App Test.

**Files.** `components/stark_app/{app_worker.c,app_fault.c,app_manager.c,app_internal.h,include/stark_app.h,Kconfig.stark,CMakeLists.txt}`,
`main/Kconfig.projbuild`, `apps/app_apptest/**`, `test/host/{test_app_fault.c,CMakeLists.txt}`,
`test/emu/v01-app-lifecycle.toml`, ARCHITECTURE.md §6.8/§8.

**Deps.** STARK-0107.

**Notes.**
* **Worker:** `typedef void (*stark_app_worker_fn)(void *ctx);`
  `stark_err_t stark_app_worker_start(stark_app_worker_fn fn, void *ctx);` (UI task only,
  while an app runs; one worker per app: STARK_ERR_BUSY; no app: STARK_ERR_STATE) and
  `bool stark_app_worker_should_stop(void);` (the worker polls it). One static slot —
  `StaticTask_t` + a `CONFIG_STARK_APP_WORKER_STACK` (4096) byte stack, priority
  `CONFIG_STARK_APP_WORKER_PRIO` (4, below the UI's 5), pinned to core 0 (the UI is on
  core 1). No allocation.
* **Join contract:** stopping an app (BACK, long-BACK, fault) sets the stop flag, waits
  up to `CONFIG_STARK_APP_WORKER_JOIN_MS` (1000) for the worker to return, then calls
  `on_stop` — so `on_stop` may free what the worker used. The wrapper signals completion
  and suspends itself; the joiner deletes the suspended task, so the static buffers are
  never reused while FreeRTOS still owns them. On timeout: `app: worker <id> join timeout`
  (ERROR), the task is deleted anyway, a `join_timeouts` counter increments, and
  `on_stop` still runs. Logs `app: worker <id> joined`.
* **Worker → UI:** the worker publishes `STARK_EVT_APP_REQUEST` with
  `app.id = STARK_APP_REQ_NOTIFY` and an app-defined `arg`; it reaches the app's screen
  through the normal bus (no new event family).
* **Crash containment:** `void stark_app_fail(stark_err_t err);` — callable from the UI
  task or the worker. It records the current launch generation and publishes
  `STARK_EVT_APP_REQUEST` `STARK_APP_REQ_FAIL`. `stark_app` subscribes to APP_REQUEST
  itself (it must act even under a dialog). A FAIL whose generation matches the running
  app: log `app: fault <id>: <err>`, `stark_ui_pop_to_root()` (join, `on_stop`,
  `app: stop <id>`), then `stark_ui_dialog_alert("App stopped", "<title>: <err>")`. A
  stale FAIL (other generation, or no app) is ignored with a DEBUG log. The generation
  filter is a pure function (`app_fault.c`, host-tested). A failing `on_start` keeps its
  V0 behaviour (launcher stays, `app: start <id> failed:`).
* **App Test** gains `Worker demo` (worker publishes NOTIFY every 200 ms; screen shows
  the count; logs `apptest: worker n=<k>`), `Fail` (UI-task `stark_app_fail(STARK_ERR_IO)`),
  `Fail from worker`, and `Worker ignores stop` (exercises the timeout path). Stays
  ≤ 150 lines or moves its menu table to a second file.
* Memory: +4 kB static stack; heap gate unchanged.

**Host tests.** `test_app_fault.c`: current-generation fault accepted; stale generation,
no running app and generation wrap rejected. 100 % lines of `app_fault.c`.

**Emulator / host UI port** (ADR-0017). `test/emu/v01-app-lifecycle.toml` on the
production image (the real FreeRTOS worker): Worker demo → `apptest: worker n=1..3` →
BACK → `app: worker apptest joined` before `app: stop apptest`; relaunch → Fail →
`app: fault apptest: I/O error`, `app: stop apptest`, `dialog: open "App stopped"` → OK;
Fail from worker → `app: fault apptest: Timeout`, the worker joined, the same unwinding;
Worker ignores stop → BACK → `app: worker apptest join timeout` then `app: stop apptest`.
`test_ui_fault.c` on the host UI port (a no-worker stand-in for `app_worker.c`): the
fault unwinding and alert, a stray report with no app, a stale-generation report, and
the worker items degrading to `Not supported`. A throwaway emulator leak run: 20 worker
start/stop cycles, About's free heap before and after identical.

**AC.**
1. `v01-app-lifecycle.toml` passes in CI; the log order proves join-before-`on_stop`.
2. No `panic:` or Guru Meditation across the fault paths (runner check).
3. Leak run shows no heap growth; the worker uses no heap.
4. Host tests pass at 100 % of `app_fault.c`.
5. ARCHITECTURE §6.8 (worker, join, fault) and §8 (task table: the worker task) updated.

**Out of scope.** More than one worker per app, preemptive app scheduling, sandboxing,
restarting a crashed app automatically, catching CPU exceptions (a Guru Meditation is
still a reboot — containment covers reported errors, not memory corruption).

**Integration.** STARK-0109 reports `join_timeouts`; V0.2+ workers (SD writes, receive
loops) use this helper.

**CI.** New scenario, new host test. **Hardware.** None. **Security.** Workers cannot
outlive their app (join or delete), so no background activity survives leaving an app —
the basis for SECURITY_SCOPE §4.4 (no unattended loops) in later radio apps.

---

## STARK-0109 — `stark_diag` v1 + Diagnostics app

**Goal.** Heap, task stack high-water marks, FPS, frame overruns and event drops are
measured in one place, logged, and shown live in an app.

**Layer.** L3 (`stark_diag`: pure core + port); composition root wiring; L5 app.

**Files.** `components/stark_diag/**` (new: `diag_core.{c,h}`, `stark_diag.c`,
`include/stark_diag.h`, `Kconfig.stark`, `CMakeLists.txt`), `main/{stark_main.c,Kconfig.projbuild,app_registry.{c,h}}`,
`apps/app_diagnostics/**` (new), `components/stark_app/app_manager.c` (expose
`join_timeouts` via a getter), `scripts/{check_layers.py,test_wokwi.sh}`,
`sdkconfig.defaults` (`CONFIG_FREERTOS_USE_TRACE_FACILITY=y`),
`test/host/{test_diag_core.c,CMakeLists.txt}`, `test/emu/v01-diag.toml`,
ARCHITECTURE.md §2/§6.9/§7/§10, TESTING.md §4.

**Deps.** STARK-0108.

**Notes.**
* `stark_diag` is L3 and may not include `stark_ui`/`stark_app` (L4). Their counters are
  **injected**: `typedef struct { uint32_t frames, overruns, render_errors,
  join_timeouts; } stark_diag_ui_t;` and `stark_err_t stark_diag_init(void (*ui_source)(stark_diag_ui_t *out));`
  — `main` passes an adapter over `stark_ui_stats()` and the app manager's getter.
  `stark_diag → stark_event` is a new sideways L3 edge: add it to the allowlist and
  ARCHITECTURE §10.
* `stark_err_t stark_diag_snapshot(stark_diag_snapshot_t *out)`: free internal heap,
  minimum-ever free (`heap_caps_get_minimum_free_size`), largest free block, FPS × 10
  over the last sampling window, frames, overruns, render errors, join timeouts, events
  published/dropped/max depth (`stark_event_stats()`), uptime s.
  `size_t stark_diag_tasks(stark_diag_task_t *out, size_t max)`: name + stack high-water
  mark in bytes for every task (`uxTaskGetSystemState` into a static array of
  `STARK_DIAG_MAX_TASKS` 16).
* A 1 s `esp_timer` sampler computes FPS from frame-counter deltas (pure
  `diag_fps_x10()`, wrap-safe) and every `CONFIG_STARK_DIAG_LOG_PERIOD_S` (10; 0 = off)
  logs `diag: heap=<n> min=<n> fps=<n.n> drops=<n> overruns=<n>` (format by pure
  `diag_format()`). `heap=` stays first so `main`'s boot `diag: heap=<n>` contract and the
  runner's parser hold.
* `scripts/test_wokwi.sh` adds: every `diag:` line carrying `drops=` must show
  `drops=0` (ROADMAP V0.1 exit 3 over the whole scenario set).
* **Diagnostics app** (`apps/app_diagnostics`, id `diagnostics`, title `Diagnostics`,
  category `System`, registry position second): refreshes once a second (About pattern),
  mono10 rows: heap free/min/largest, FPS, frames, overruns, render errors, join
  timeouts, events published/dropped/peak, uptime, then the task table (name, HWM).
  Redraws only changed rows. Logs `diagnostics: heap=<n> fps=<n.n>` per refresh (the
  values it drew).
* FPS and overruns are **reported**, never gated in simulation (ADR-0011).

**Host tests.** `test_diag_core.c`: FPS for zero elapsed time, a counter wrap, sub-1 fps;
`diag_format()` exact strings including large values and buffer truncation; min-heap
tracking. `diag_core.c` ≥ 95 % lines.

**Host UI port / emulator** (ADR-0017). `test_ui_diagnostics.c` renders the real
Diagnostics screen on the host UI port with a settable fake `stark_diag`: the heap, FPS,
overrun, join-timeout, event and task rows are pixel-identical to direct renders of the
expected text (frame inspected), and a new sample redraws exactly the two rows that
changed. `test/emu/v01-diag.toml` on the production image: Diagnostics refreshes once a
second (`diagnostics: heap=…` three times) and stark_diag's `diag:` line reports
`drops=0` — which the emulator harness now gates in every scenario.

**AC.**
1. Diagnostics shows live heap and FPS (host UI port: rows match the values; emulator:
   live refresh; ROADMAP V0.1 exit 4).
2. `drops=0` gate active in `scripts/test_emu.py` (and the optional `test_wokwi.sh`);
   all scenarios pass under it.
3. `check_layers.py` classifies `stark_diag` as L3 with the one new sideways edge; no
   include of an L4 header in `components/stark_diag/`.
4. Host tests pass at the coverage above.
5. Heap at the root stays ≥ 200 kB (runner gate); the figure is recorded in the PR.
6. ARCHITECTURE §6.9 moves `stark_diag` v1 from "deferred" to a contract (self-test and
   log export stay V0.7); §7 boot sequence shows `stark_diag_init()`.

**Out of scope.** Self-test routines and log export (V0.7), CPU load per task, logging
to storage (V0.2), resetting counters, any network telemetry.

**Integration.** STARK-0110's soak reads these lines.

**CI.** New component, scenario, host test; `sdkconfig.defaults` change.
**Hardware.** None; task HWMs are re-read on hardware at V1. **Security.** Local only —
no telemetry leaves the device.

---

## STARK-0110 — V0.1 soak scenario, measurements, milestone close-out

**Goal.** V0.1's exit criteria are demonstrated in CI and recorded.

**Layer.** Tests, CI, docs.

**Files.** `test/emu/soak/v01-soak.toml` (new), `scripts/test_emu.py`,
`.github/workflows/ci.yml` (`esp-emulator-soak` job), `docs/measurements.md`, `README.md`,
`WOKWI.md` §6, TESTING.md §4.

**Deps.** STARK-0109.

**Notes.**
* `test/emu/soak/v01-soak.toml` (ADR-0017): 60 s of emulated use on the production image,
  cycling through every app — About, Diagnostics, App Test (a confirm and an alert, a
  worker, a contained fault, a long-BACK home), Buzzer Test, Display Test, Input Test,
  Hello — then idle at the launcher so stark_diag's last line (at ~61 s) is taken at the
  root menu. It lives outside the default set and declares `wall_limit_s`.
* Harness checks: `drops=0` on every `diag:` line (always, since STARK-0109) and
  `heap_delta_max = 1024` — the first and last stark_diag heap readings (the silent init
  sample, taken before the main task freed its stack, is not logged).
* CI: an `esp-emulator-soak` job on pull requests and manual dispatch (free; about eight
  minutes of wall time, in parallel). TESTING §4 records the soak as the one budget
  exception.
* `docs/measurements.md` gains V0.1 rows (heap at boot, soak heap delta, drops,
  overruns *reported*, FPS, binary size, font flash cost, worker slot cost, leak run,
  coverage) and a V0.1 exit-criteria evidence table. Hardware table unchanged.
* README status → "V0.1 complete".

**Host tests.** Whole suite green; coverage report attached (pure cores and V0.1
pure helpers).

**Emulator/runtime.** Full scenario set and the soak green in CI (ADR-0017).

**AC.**
1. Every V0.1 exit criterion (ROADMAP) demonstrably met with evidence in
   `docs/measurements.md`.
2. `soak/v01-soak.toml` passes in CI: `drops=0` throughout, heap delta ≤ 1 kB.
3. The hello app still satisfies exit 1 (`wc -l`, `grep` from STARK-0104).
4. `grep -ri wokwi components/ apps/ main/` returns nothing.
5. No scenario asserts a wall-clock value; overruns appear only as reported figures.

**Out of scope.** V0.2 work, hardware measurements.

**CI.** New dispatch-only job. **Hardware.** None; V0.2 is also simulation-first
(ADR-0018: software-verified, physical microSD at V1) — the first milestone needing
hardware halves is V0.3.
**Security.** None.

---

## Infrastructure debt register

Documented gates that are **not yet active**. Each needs its own task before it becomes
a gate; none blocks V0.1.

| Item | Where promised | Why not in V0.1 |
| --- | --- | --- |
| Binary-size regression flag (±10 %) and size report as a PR comment | TESTING.md §3, §7 | Needs a stored baseline and PR-comment permissions; sizes are recorded manually in `docs/measurements.md` meanwhile |

Resolved (STARK-0808, ADR-0026): `clang-tidy` (bugprone/cert/readability subset) over the pure
cores runs in the lint job via `scripts/tidy.sh` — the host build's own compile database gives it
the right flags for exactly the cores, so no Xtensa database was needed; findings fail CI and a
suppression names its check with a reason.

Resolved while planning V0.1: the `wokwi` job spent simulator minutes on documentation-only
change sets and failed once the monthly quota ran out. It now always runs but invokes
Wokwi only for runtime-relevant changes (`scripts/wokwi_gate.py`, WOKWI.md §6; merged
separately as CI infrastructure, PR #20).

---

# V0.2 — storage & settings

**Scope source:** [ROADMAP.md](ROADMAP.md) "V0.2". Nothing from V0.3+ is pulled
forward (no captures format, no capability bits, no radios, no formatting tool).

**Completion levels (ADR-0018, owner decision 2026-10-23).** *V0.2 complete* means the
storage and settings **software logic is verified** with free, local tiers. It never
means physical microSD behaviour is verified. Every task below lists its **software
evidence (required now)** and its **physical HIL evidence (deferred to V1)**; the
deferred half is collected in ROADMAP V1 exit 8 and TESTING.md §5.

**Validation (ADR-0017/0018).** Tiers used:

* **Host (Tier 1/4A)** — pure cores at 100 % lines where stated; the real POSIX file
  I/O ops running against a host temp directory; `test/host/support/fake_medium.c`
  and a fault-injecting I/O wrapper (fail the Nth call, short writes, `ENOSPC`, `EIO`
  from a byte offset on, failing `fsync`/`rename`/`unlink`/`mkdir`, a "removed" switch);
  a fake NVS store with the same failure switches.
* **Host UI port (Tier 4B)** — the real screens rendered into memory and compared with
  inspected golden frames (docs/VALIDATION.md §3.3).
* **Emulator, production image (Tier 3)** — `test/emu/*.toml` on
  `build/merged-binary.bin`. esp-emu models no SD card, so **every production-image
  boot is a no-card boot**; NVS lives in emulated flash and survives a chip reset over
  the esp-emu control channel.
* **Emulator, storage test image (Tier 4B on the emulator)** — `test/emu/storage/*.toml`
  on `build/emu-storage/merged-binary.bin` (ADR-0018 §3): the production `main`, apps
  and components with `stark_storage_medium` replaced by an internal-flash FAT volume
  whose presence and "formatted" flag the harness flips over GDB. Its log lines are the
  production code's; only the medium differs.

Names: a "scenario" is an emulator scenario; a "golden" is an inspected host render;
"physical, deferred to HIL" marks evidence collected at the V1 prototype.

**Hardware.** None. The pin map is unchanged (`SD_CS` = GPIO 8 is already reserved and
in `stark_board`); no card-detect pin (ADR-0018 §5).

**Exit-criteria map** (ROADMAP V0.2; each row's V1 half is ROADMAP V1 exit 8):

| Exit criterion | V0.2 software evidence | Proven by |
| --- | --- | --- |
| 1. Settings survive reboot | Production image: set in the Settings app → control-channel reset → loaded and applied | STARK-0204 (store, reset harness), STARK-0205 (`v02-settings-persist.toml`) |
| 2. 100 kB write + byte-identical read-back while the UI renders | Storage test image: worker streams 100 kB, CRC-32 and byte compare match, UI renders and moves the selection during the write | STARK-0203 (helpers, write test), STARK-0207 (`storage/v02-write-under-render.toml`) |
| 3. Card removed mid-write degrades gracefully | Storage test image: medium removed mid-write → error surfaced, no panic, remount; host fault injection at every I/O step | STARK-0202 (removal), STARK-0203 (helpers), STARK-0207 (`storage/v02-remove-mid-write.toml`) |
| 4. Mount failure leaves the device usable | Production image (no card): every app reachable, settings work; storage image: unformatted medium; host: mount errors | STARK-0201, STARK-0207 (`v02-no-card.toml`) |

**System event ids** (`STARK_EVT_SYSTEM`, `system.id`; ARCHITECTURE §6.3 keeps the
table): 1 `STARK_SYS_DIAG_SAMPLE` (V0.1), 2 `STARK_SYS_STORAGE` (`arg` = new
`stark_storage_state_t`), 3 `STARK_SYS_SETTING` (`arg` = `stark_setting_t` that changed).

**Launcher.** The two new apps, Storage (STARK-0202) and Settings (STARK-0205), form a
new category **Device**, appended after Examples, so every V0/V0.1 scenario's key
sequence stays valid; only `app: registry n=…` expectations change.

**Planning-debt audit at V0.1 close** (what V0.2 inherits):

| Item | Disposition |
| --- | --- |
| `clang-tidy`, binary-size flag | Stay in the infrastructure debt register; not V0.2 exit criteria |
| `stark_log` promised a file sink "at V0.2 without touching call sites" | STARK-0206 — the facade stays; capture hooks below it |
| Runtime key-repeat adjustment promised for V0.2 (ARCHITECTURE §6.6) | STARK-0204 (`stark_input_set_timing()`), STARK-0205 (setting) |
| Board capability struct promised for V0.2 (ARCHITECTURE §6.1) | Superseded by ADR-0018 §7: `sd_cs != -1` is the capability |
| `sim/diagram.storage.json` (old STARK-0203 title, ROADMAP scope) | Dropped (ADR-0018 §8); the storage test image replaces it |
| Physical SD + shared-bus verification | Deferred to V1 (ADR-0018 §1), listed per task |

---

## STARK-0201 — `stark_storage` v1: medium seam, mount state machine, storage task

**Goal.** A FAT volume on the microSD card is mounted at `/sd` in the background without
delaying boot, its state is tracked by a pure, host-tested state machine and published
as an event, and the same code runs against the emulator's internal-flash medium.

**Layer.** L1 `stark_storage_medium` (hardware port); L3 `stark_storage` (L2 pure core
`storage_core.c` + L3 port `stark_storage.c`); composition root.

**Files.**
* `components/stark_storage_medium/{include/stark_storage_medium.h,medium_sdspi.c,CMakeLists.txt}` (new)
* `components/stark_storage/{include/stark_storage.h,storage_core.{c,h},stark_storage.c,Kconfig.stark,CMakeLists.txt}` (new)
* `main/{stark_main.c,Kconfig.projbuild,CMakeLists.txt}`, `sdkconfig.defaults` (FATFS: long names on heap, `CONFIG_FATFS_MAX_LFN=64`)
* `cmake/stark_flags.cmake` (new: the warning-flag walk moved out of the root `CMakeLists.txt` so both firmware projects share it), `CMakeLists.txt`
* `test/emu/storage_image/{CMakeLists.txt,partitions.csv,dependencies.lock,components/stark_storage_medium/{medium_flashfat.c,CMakeLists.txt}}` (new)
* `scripts/{check_layers.py,check_emu_image.py (new),test_check_emu_image.py (new),test_emu.py,test_emu.sh,build.sh}`, `scripts/test_emu_harness.py`, `components/stark_board/board_devkitc1.c` (SD CS pull-up)
* `.github/workflows/ci.yml` (new `esp-emulator-storage` job)
* `test/host/{test_storage_core.c,CMakeLists.txt}`, `scripts/test_host.sh` (coverage filter)
* `test/emu/v02-storage-boot.toml`, `test/emu/storage/v02-storage-mount.toml`
* ARCHITECTURE.md §2/§6.9/§7/§8/§9/§10, docs/VALIDATION.md §2/§3.5, TESTING.md §4/§7

**Deps.** STARK-0110.

**Notes.**
* **Medium port** (`stark_storage_medium.h`, ADR-0018 §2) — only `stark_storage` calls it,
  always under its mutex:
  ```c
  typedef struct { uint64_t total_bytes, free_bytes; } stark_medium_space_t;
  const char *stark_storage_medium_name(void);                 /* "sdspi" */
  stark_err_t stark_storage_medium_mount(const char *mount_point, size_t max_files);
      /* OK; NOT_FOUND = no card answers; NOT_SUPPORTED = card answers, no FAT volume;
         IO = anything else. Never formats (ADR-0018 §6). */
  void        stark_storage_medium_unmount(void);              /* idempotent */
  stark_err_t stark_storage_medium_probe(void);                /* mounted: CMD13 → OK / NOT_FOUND */
  stark_err_t stark_storage_medium_space(stark_medium_space_t *out);
  /* STARK-0202 adds stark_storage_medium_present() (card init only, for EJECTED). */
  ```
  `medium_sdspi.c` (as built): the card is attached to `SPI2_HOST` once
  (`sdspi_host_init_device`, CS = `stark_board_pins()->sd_cs`) and stays attached, so
  its CS is driven high between uses and retries do not attach/detach the device; each
  mount attempt runs `sdmmc_card_init()` (clock ceiling `CONFIG_STARK_STORAGE_SD_KHZ`,
  20000, range 400–20000) and mounts with `esp_vfs_fat_register()` + `f_mount()` —
  never formatting; `sdmmc_get_status()` for `probe`; `esp_vfs_fat_info()` for space.
  `stark_board_init()` pulls `SD_CS` up before the first attach. The SD/FAT drivers'
  own per-attempt ERROR lines are switched off (one STARK line per state change
  instead). No STARK code other
  than this file and `stark_display` issues SPI2 transactions (ADR-0018 §4).
* **States** (`stark_storage_state_t`): `NOT_FITTED` (board `sd_cs == -1`; nothing runs),
  `ABSENT`, `MOUNTED`, `UNUSABLE` (card answers, no FAT), `REMOVED` (lost while mounted),
  `EJECTED` (STARK-0202). The pure core decides every transition and the next action
  from `(state, input, now_ms)`: inputs `MOUNT_RESULT(err)`, `PROBE_RESULT(err)`,
  `IO_ERROR`, `TICK`, `REQ_MOUNT`, `REQ_EJECT` (the last two used from STARK-0202);
  actions `TRY_MOUNT`, `PROBE`, `PRESENT_CHECK`, `UNMOUNT`, `NONE`, plus a "publish"
  flag on every state change. Retry while `ABSENT`/`REMOVED`/`UNUSABLE` every
  `CONFIG_STARK_STORAGE_RETRY_MS` (3000, range 1000–60000); probe while `MOUNTED` every
  `CONFIG_STARK_STORAGE_PROBE_MS` (1000, range 250–10000); an `IO_ERROR` while mounted
  schedules an immediate probe. No libc, no ESP-IDF in the core.
* **Port** (`stark_storage.c`): `stark_err_t stark_storage_init(void)` — static mutex,
  static task `stark_storage` (prio `CONFIG_STARK_STORAGE_TASK_PRIO` 2, stack
  `CONFIG_STARK_STORAGE_TASK_STACK` 4096, core 0); returns immediately (the first mount
  attempt runs in the task, so `boot: ui_ready` never waits for a card).
  `stark_storage_state_t stark_storage_state(void)` (any task, atomic).
  `stark_err_t stark_storage_space(stark_medium_space_t *out)` (`STARK_ERR_STATE` unless
  mounted). On every state change: publish `STARK_EVT_SYSTEM`/`STARK_SYS_STORAGE` and
  log exactly one line (contract): `storage: not fitted`, `storage: no card`,
  `storage: mounted <medium> total=<kB> free=<kB>`, `storage: unusable card: <err>`,
  `storage: card removed` (WARN). Retries that do not change the state are silent.
* **Boot** (ARCHITECTURE §7): `stark_storage_init()` after `stark_diag_init()` — last, so
  a slow or stuck medium can never hold up the UI.
* **Storage test image** (ADR-0018 §3): `test/emu/storage_image/CMakeLists.txt` lists the
  repository's `main`, every `apps/app_*` and every `components/*` except
  `stark_storage_medium` (explicit filter, so the substitution is visible in one line),
  plus its own `components/stark_storage_medium`; includes `cmake/stark_flags.cmake`;
  `SDKCONFIG_DEFAULTS` = the repository's `sdkconfig.defaults` unchanged; the
  production setting `CONFIG_PARTITION_TABLE_FILENAME="partitions.csv"` resolves to the
  test project's own `partitions.csv` (the production table plus `emufat, data, fat, ,
  1M`), so the resolved sdkconfigs are identical. `medium_flashfat.c` mounts that partition at the mount point with
  `esp_vfs_fat_spiflash_mount_rw_wl()` (formatting it once if it has never been
  formatted — the test medium's own blank flash, not user media) and exposes
  `volatile uint8_t emu_medium_present = 1, emu_medium_formatted = 1;`. While
  `present == 0`: `mount` → `NOT_FOUND`, `probe`/`present` → `NOT_FOUND`, and every
  sector read/write through its wrapped wear-levelling diskio fails as a pulled card's
  would; while `formatted == 0`: `mount` → `NOT_SUPPORTED`. Name: `"emu-flashfat"`.
* `scripts/build.sh --docker --emu-storage` builds it to `build/emu-storage/` (+ merged
  image). `scripts/check_emu_image.py` compares the two builds'
  `project_description.json` component lists (sets, directories, sources, include
  directories, requirements) and `config/sdkconfig.json`: they must differ in exactly
  `stark_storage_medium`'s directory, the sdkconfigs must be identical, and the test
  partition table must start with the production one; anything else fails.
  Unit-tested in `scripts/test_check_emu_image.py`.
* **Harness:** a scenario key `image = "storage"` selects `build/emu-storage/*`; the
  default set (`test/emu/*.toml`) stays production-only and the runner refuses a
  scenario whose `image` does not match the firmware it was given.
* `check_layers.py`: `stark_storage_medium` L1; `stark_storage` L3 with the sideways edge
  `stark_storage → stark_event`; `storage_core.c`'s purity is enforced by its host
  build (no ESP-IDF on the include path). ARCHITECTURE §10 table updated in the same
  change.

**Host tests.** `test_storage_core.c`: every state × input transition, retry and probe
cadence across `now_ms` wrap, no publish without a state change, `IO_ERROR` while not
mounted ignored, `NOT_FITTED` absorbing. `storage_core.c` 100 % lines. `fake_medium.c`
drives the port's mount/probe sequencing in a host build of `stark_storage.c` with a fake
mutex/task shim only if that shim stays under 150 lines; otherwise the port is covered by
the emulator scenarios and only the core is host-tested (record which in the PR). As
built: the core only — the port is a thin action loop, covered by both images'
scenarios.

**Emulator.** `v02-storage-boot.toml` (production image, no card): `boot: ui_ready` then
`storage: no card`; a key press after it still reaches the launcher (`menu: sel=1`);
`heap_min = 200000`; no `storage: mounted`. `storage/v02-storage-mount.toml` (storage
image): `storage: mounted emu-flashfat total=` after `boot: ui_ready`.

**Fault injection.** Host: every `mount` result (`OK`/`NOT_FOUND`/`NOT_SUPPORTED`/`IO`)
and every `probe` result in every state. Emulator: the production image's no-card boot
(every boot); GDB-driven removal arrives with STARK-0202, the unusable-card scenario
with STARK-0207.

**AC.**
1. Production-image boot logs `storage: no card` after `boot: ui_ready`; the device
   stays navigable (`v02-storage-boot.toml` in CI).
2. Storage image mounts its medium (`storage/v02-storage-mount.toml` in CI, new
   `esp-emulator-storage` job).
3. `check_emu_image.py` passes in that job: the images differ only in
   `stark_storage_medium` and the partition-table keys.
4. `storage_core.c` at 100 % lines; whole host suite green on Linux and macOS.
5. `check_layers.py` classifies both components; `grep -rIiE 'wokwi|qemu|esp_emu|emu_medium'
   components/ apps/ main/` is empty.
6. Root heap ≥ 200 kB on the production image (runner gate); the heap and flash cost of
   FATFS + SDSPI is recorded in the PR.

**Out of scope.** Eject, removal handling beyond the state machine (STARK-0202), file
helpers and paths (STARK-0203), formatting, SDMMC 4-bit, a card-detect pin, an
internal-flash fallback store in production (ADR-0007).

**Resource limits.** Heap after mount ≤ 12 kB more than V0.1 at the root (FATFS volume,
sector cache, SDSPI host); storage task stack HWM ≥ 1 kB in the emulator; flash
≤ +80 kB.

**CI.** New component pair, new host test, two scenarios, a new required job
`esp-emulator-storage` (build the storage image, run `check_emu_image.py`, run
`test/emu/storage/*.toml`), `build.sh` flag. **Security.** No auto-format: the firmware
never destroys data on a card it cannot read. **Physical HIL (deferred to V1).** Mount
of a real card at 20 MHz on the shared bus; no-card and wrong-card boots on the
breadboard; init time of a real card.

---

## STARK-0202 — Removal and reinsertion, safe eject, status bar, Storage app

**Goal.** Losing the card never panics: removal is detected, surfaced to the user and
recovered from on reinsertion; the user can eject safely; the status bar shows the card
state; a Storage app shows status and offers Eject / Mount.

**Layer.** L3 `stark_storage`; L4 `stark_ui` (status bar); composition root; L5 app.

**Files.** `components/stark_storage/{storage_core.{c,h},stark_storage.c,include/stark_storage.h}`,
`components/stark_ui/{ui_statusbar.c,include/stark_ui.h,include/stark_theme.h}`,
`main/{stark_main.c,storage_ui.{c,h} (new),app_registry.{c,h}}`, `apps/app_storage/**` (new),
`scripts/test_emu.py` (GDB `pokes`), `scripts/test_emu_harness.py`,
`test/host/{test_storage_core.c,test_ui_statusbar.c,test_ui_storage.c,CMakeLists.txt}`,
`test/emu/storage/v02-remove-insert.toml`, `test/emu/storage/v02-eject.toml`,
existing scenarios' `app: registry` lines (and the Hello/soak key paths: Storage is now
the launcher's last row), `test/host/port/ui_port_storage.{c,h}`, ARCHITECTURE
§6.7/§6.9b, TESTING §4, docs/VALIDATION.md §2.

**Deps.** STARK-0201.

**Notes.**
* **Removal** (both paths converge on one core transition): (a) a probe returns
  `NOT_FOUND`/`IO`; (b) a file operation fails with an I/O error (STARK-0203 reports it
  via `IO_ERROR`) and the immediate probe confirms. Then, under the mutex: the volume is
  unmounted, the mount generation increments, state → `REMOVED`, event published,
  `storage: card removed`. (As built: handles do not exist before STARK-0203, which
  closes them at the VFS level and marks them stale on every generation bump.) Retries resume at the retry cadence; a successful mount → `MOUNTED`.
* **Eject** — `stark_err_t stark_storage_request_eject(void)` and
  `stark_storage_request_mount(void)`: non-blocking requests handled by the storage task
  (safe from the UI task). Eject with open handles (other than the log writer's) is
  refused: `storage: eject refused: <n> open`, event re-published with the unchanged
  state so the UI can say so. Otherwise: flush/close internal files, unmount,
  `storage: ejected`, state `EJECTED`. While `EJECTED` the task runs `present()` at the
  retry cadence and never mounts: a card that stops answering moves to `ABSENT` (the
  user pulled it), so the next answer mounts it again; `REQ_MOUNT` mounts at once.
* **Status bar** — `void stark_ui_status_set_storage(stark_ui_storage_icon_t icon)`
  (`NONE`, `ABSENT`, `MOUNTED`, `ERROR`, `EJECTED`), an 8 × 10 card glyph at the right of
  the status bar, colours from `stark_theme.h`; damages only its own rectangle. `NONE`
  draws nothing (V0.1 status bar pixel-identical).
* **Composition root** (`main/storage_ui.c`): subscribes to `STARK_SYS_STORAGE`, maps
  state → icon (`NOT_FITTED`→`NONE`, `ABSENT`→`ABSENT`, `MOUNTED`→`MOUNTED`,
  `REMOVED`/`UNUSABLE`→`ERROR`, `EJECTED`→`EJECTED`) and, on `MOUNTED → REMOVED` only,
  opens `stark_ui_dialog_alert("SD card removed", "Data being written may be
  incomplete.")` (if a dialog is already open, the icon alone surfaces it). Lives in
  `main` because `stark_storage` (L3) may not call `stark_ui` (L4).
* **Storage app** (`apps/app_storage`, id `storage`, title `Storage`, category `Device`,
  registry position after `hello`): a status row (`No card`, `Mounted · <free> free of
  <total>`, `Card removed`, `Ejected`, `Card not usable`, `Not fitted`) refreshed on
  `STARK_SYS_STORAGE`; items `Eject` (confirm dialog "Eject card?"; when not mounted it
  only logs `storageapp: eject: not mounted`) and `Mount` (always a request; the core
  ignores it while mounted). Logs `storageapp: status <state>`. As built: the mounted
  status shows `stark_storage_space()`, which caches the figures at mount so the UI task
  never touches the card.
  ≤ 150 lines per file.
* **Harness** — `pokes = [ { at_ms = 2500, var = "emu_medium_present", value = 0 } ]`:
  applied at the existing core-0 breakpoint when `now_ms` first reaches `at_ms`
  (a global `set var`; the GPIO limitation does not apply to RAM). Valid only with
  `image = "storage"`; the runner rejects pokes on the production image.

**Host tests.** `test_storage_core.c` extended: removal from probe and from `IO_ERROR`,
generation bump, eject refused/accepted, `EJECTED → ABSENT → MOUNTED`, `REQ_MOUNT` in
each state; 100 % lines kept. `test_ui_storage.c` (host UI port with a settable fake
`stark_storage`; as built, one file for both): each glyph state pixel-identical to its
bitmap, `NONE` identical to the V0.1 status bar, only the glyph rectangle damaged on
change; the bridge's alert only on `MOUNTED → REMOVED`; each status text, the eject
confirm/cancel, the mount request; the mounted frame pinned after inspection.

**Emulator** (storage image). `v02-remove-insert.toml`: mounted → poke `present = 0` →
`storage: card removed`, `dialog: open "SD card removed"`, OK → poke `present = 1` →
`storage: mounted emu-flashfat`; no panic. `v02-eject.toml`: Storage app → `Eject` →
confirm → `storage: ejected` (no remount while the card still "answers") → poke
`present = 0` → poke `present = 1` → `storage: mounted`; and `Mount` after an eject
mounts at once.

**Fault injection.** Host: probe failure kinds, `IO_ERROR` during eject, eject while a
handle is open, unmount while handles are open (all closed, all stale). Emulator: GDB
removal and reinsertion at arbitrary times, including during the dialog.

**AC.**
1. Both scenarios pass in CI; removal never produces `panic:`/Guru Meditation.
2. The status bar shows each state (goldens inspected); V0.1 goldens unchanged.
3. Eject with an open file is refused and says so; eject never loses the log writer's
   buffered lines (flushed first — verified in STARK-0206 once the writer exists; here
   the hook is a no-op).
4. Host coverage: `storage_core.c` 100 %.
5. Existing scenarios still pass with only their `app: registry` lines updated.

**Out of scope.** File helpers (STARK-0203), the write test (STARK-0203), a card-detect
pin, reporting which file was being written when the card went.

**Resource limits.** Storage app ≤ 2 kB static RAM; no heap growth across 10
remove/insert cycles (emulator, root heap equal ± 256 B — card buffers are re-used).

**CI.** Two scenarios in `esp-emulator-storage`, three host tests, harness `pokes` with
unit tests. **Security/safety.** Eject is the documented safe way to remove a card
(ADR-0007); the alert tells the user unflushed data may be lost — it never claims
success it did not verify. **Physical HIL (deferred to V1).** Real removal and
reinsertion, detection latency with the CMD13 poll, behaviour of cards that answer
slowly after insertion, MISO tri-state on the shared bus when the SD CS is high.

---
## STARK-0203 — Paths, file helpers, atomic writes, Storage write test

**Goal.** Apps read and write files under `/sd/stark/{captures,logs,apps,config}`
through small helpers that validate names, stream data, write atomically, map every
failure to a `stark_err_t`, and never touch a card that has gone; the Storage app's
100 kB write test exercises them while the UI renders.

**Layer.** L3 `stark_storage` (pure helpers + POSIX I/O ops); `stark_err`; L5 app.

**Files.** `components/stark_storage/{storage_path.{c,h},storage_file.{c,h},storage_io.h,storage_io_posix.c,stark_storage.c,include/stark_storage.h}`,
`components/stark_err/{include/stark_err.h,stark_err.c}` (append `STARK_ERR_NO_SPACE`),
`apps/app_storage/**` (write test, worker), `scripts/test_emu.py` (`expect_re`),
`test/host/{test_storage_path.c,test_storage_file.c,support/fault_io.{c,h},test_err.c,CMakeLists.txt}`,
`test/emu/storage/v02-files.toml`, ARCHITECTURE §5/§6.9, TESTING §4.

**Deps.** STARK-0202.

**As built.** `components/stark_app/app_worker.c` changed too: a worker that has already
returned is reaped by the next `stark_app_worker_start()` (it used to hold the slot until
the app stopped, so the write test could run only once per launch). Host tests share
`test_ui_storage.c` for the write-test item and the CRC-32 check value; the UI port fake
gained stub file calls.

**Notes.**
* **Paths** (pure, `storage_path.c`): `typedef enum { STARK_DIR_CAPTURES, STARK_DIR_LOGS,
  STARK_DIR_APPS, STARK_DIR_CONFIG } stark_dir_t;` `stark_err_t stark_storage_path(stark_dir_t
  dir, const char *name, char *out, size_t out_len)` → `/sd/stark/<dir>/<name>`. A name is
  1–32 characters of `[A-Za-z0-9._-]`, does not start with `.`, does not end in `.tmp`
  (reserved): anything else is `STARK_ERR_INVALID_ARG` — no `/`, no `..`, no traversal.
  `out` too small → `STARK_ERR_INVALID_ARG`.
  On every mount the port creates the four directories (`mkdir`, `EEXIST` fine) and
  deletes stale `*.tmp` files in them: `storage: swept <n> tmp` when n > 0.
* **I/O ops** (`storage_io.h`): a table of `open/read/write/fsync/close/rename/unlink/mkdir/stat/opendir/readdir/closedir`
  wrappers. `storage_io_posix.c` implements it with POSIX calls and compiles unchanged on
  the host (real temp directory) and on the target (VFS → FATFS). The helpers take the
  table at init (production: POSIX; host tests: POSIX or `fault_io` wrapping it). This is
  a test seam *inside* the component, not a second storage path: the target always uses
  POSIX.
* **Handles** (`storage_file.c`): a static pool of `STORAGE_FILE_SLOTS` (4; as built the
  STARK-0201 Kconfig option `STARK_STORAGE_MAX_FILES` was folded into this constant — the
  VFS gets the same number).
  ```c
  typedef enum { STARK_FILE_READ, STARK_FILE_WRITE_ATOMIC, STARK_FILE_APPEND } stark_file_mode_t;
  typedef struct stark_file stark_file_t;
  stark_err_t stark_storage_open(stark_dir_t dir, const char *name, stark_file_mode_t mode,
                                 stark_file_t **out);
  stark_err_t stark_storage_read(stark_file_t *f, void *buf, size_t len, size_t *got);
  stark_err_t stark_storage_write(stark_file_t *f, const void *buf, size_t len);
  stark_err_t stark_storage_close(stark_file_t *f);   /* atomic: fsync, unlink old, rename */
  void        stark_storage_discard(stark_file_t *f); /* atomic: drop the temp file */
  stark_err_t stark_storage_remove(stark_dir_t dir, const char *name);
  stark_err_t stark_storage_list(stark_dir_t dir,
                                 bool (*fn)(const char *name, uint32_t size, void *ctx), void *ctx);
  ```
  `WRITE_ATOMIC` writes `<name>.tmp` and on `close` fsyncs, removes `<name>` and renames
  (FAT cannot rename over a file; the window between unlink and rename is documented —
  ADR-0007: FAT has no power-loss atomicity; the sweep removes orphaned temps; the old
  content is lost only if power fails inside that window). Each call takes the storage
  mutex for that call only — never across calls — so probes, eject and the log writer
  interleave with long streams. A handle from an older mount generation returns
  `STARK_ERR_IO` without touching the VFS; `close` on it frees the slot.
* **Error mapping** (one pure function, host-tested): `ENOSPC` → `STARK_ERR_NO_SPACE`
  (new, appended to `stark_err_t`; string "No space"); `ENOENT` → `NOT_FOUND`; `EEXIST`
  → `STARK_ERR_STATE`; `EINVAL`/`ENAMETOOLONG` → `INVALID_ARG`; anything
  else → `IO`. Every `IO` result while mounted is reported to the core as `IO_ERROR`.
  Not mounted → `STARK_ERR_STATE`; pool exhausted → `STARK_ERR_BUSY`.
* **Calling context:** the helpers block on the card, so they are called from an app
  worker (STARK-0108) or the storage task — never from a UI-task callback (ARCHITECTURE
  §6.8's 16 ms rule). `stark_storage_state()`/requests stay UI-safe.
* **Write test** (Storage app item `Write test`, enabled when mounted): the app's worker
  streams 100 kB (`CONFIG` none — fixed 102 400 B) of a deterministic pattern
  (xorshift32 from a fixed seed) in 4 kB chunks to `captures/wtest.bin` with
  `WRITE_ATOMIC`, then reads it back in 4 kB chunks comparing every byte with the
  regenerated pattern and computing CRC-32 of both. Progress (percent) reaches the screen
  through `STARK_APP_REQ_NOTIFY` every chunk. Logs (contract):
  `storageapp: wtest start`, `storageapp: wtest ok bytes=102400 crc=<8 hex> frames=<n>`
  (`frames` = UI frames rendered between start and end, from `stark_ui_stats()`), or
  `storageapp: wtest failed: <err> at <offset>`; `storageapp: wtest refused: <state>`
  when not mounted. Stopping the app joins the worker, which discards the temp file.
* **Harness** — `expect_re`: ordered regular expressions checked after `expect`, used
  for counts that must be non-zero (e.g. `frames=[1-9]`) — never for wall-clock values.

**Host tests.** `test_storage_path.c`: valid names, every rejection class, exact
output, truncation; 100 % lines. `test_storage_file.c` on the POSIX ops in a temp
directory: write/read round trip, atomic replace (old content until `close`), discard,
append, list, remove, pool exhaustion, stale-generation handles. With `fault_io`: `EIO`
at every call position of a 100 kB atomic write (open, each write, fsync, unlink,
rename, close) — each returns an error, leaves no handle allocated and reports
`IO_ERROR` exactly once; short writes are completed or reported; `ENOSPC` → `NO_SPACE`
with the temp file removed when possible; the "removed" switch makes every op `IO`.
`storage_file.c` ≥ 95 % lines; `test_err.c` covers the new code and string.

**Emulator** (storage image). `v02-files.toml`: Storage app → `Write test` →
`storageapp: wtest start` … `storageapp: wtest ok bytes=102400 crc=` (regex: non-zero
`frames=`); a second run replaces the file atomically; `storage: swept` does not appear
(no orphans). Production image: `Write test` disabled, selecting it logs
`storageapp: wtest refused: no card` (added to `v02-storage-boot.toml`).

**AC.**
1. `v02-files.toml` passes in CI: 100 kB written and read back byte-identical (byte
   compare and CRC-32) on the storage image, with UI frames rendered during the test.
2. Every injected I/O fault returns an error without a crash, leaks no handle and leaves
   no file but an orphaned `.tmp` that the next mount sweeps (host).
3. Path validation rejects traversal and reserved names (host, 100 %).
4. `STARK_ERR_NO_SPACE` appended without renumbering; `stark_err_str` covers it.
5. ARCHITECTURE §6.9 holds the `stark_storage` contract (moved from "deferred").

**Out of scope.** Capture file formats (V0.3+), directory trees below the four roots, a
file browser, file copy/move, timestamps (no RTC), encryption.

**Resource limits.** Handle pool ≤ 4 slots; helpers allocate nothing per call beyond
what newlib/FATFS allocate on `open` (released on `close`); write-test worker stack fits
the 4 kB worker slot (HWM ≥ 512 B, Diagnostics task table).

**CI.** Host tests, one storage-image scenario, harness `expect_re` with unit tests.
**Security.** Name validation closes path traversal for every future app (captures from
radios land here); nothing outside `/sd/stark/` is writable through the helpers.
**Physical HIL (deferred to V1).** The same write test on a real card, timing per 4 kB
chunk, and the worst display band-flush stall while it runs (logic analyser on SPI2).

---

## STARK-0204 — `stark_settings` over NVS: typed keys, defaults, change events, runtime appliers

**Goal.** Brightness, volume, key repeat and log level are typed, validated settings
persisted in NVS, loaded at boot with safe fallbacks, published on change and applied
live; the emulator proves they survive a chip reset.

**Layer.** L3 `stark_settings` (L2 pure core `settings_core.c` + L3 NVS port); L3
`stark_input`, `stark_buzzer` (runtime setters); L1 `stark_log`; composition root.

**Files.** `components/stark_settings/{include/stark_settings.h,settings_core.{c,h},stark_settings.c,CMakeLists.txt}` (new),
`components/stark_input/{input_core.{c,h},input_service.c,include/stark_input.h}` (`input_core_set_timing`, `stark_input_set_timing`),
`components/stark_buzzer/{buzzer.c,buzzer_volume.{c,h} (new, pure),include/stark_buzzer.h}`,
`main/{stark_main.c,settings_apply.{c,h} (new)}`, `scripts/{check_layers.py,test_emu.py,test_emu_harness.py}`,
`test/host/{test_settings_core.c,support/fake_nvs.{c,h},test_input_core.c,test_buzzer_volume.c,CMakeLists.txt}`,
`test/emu/v02-settings-store.toml`, ARCHITECTURE §6.6/§6.6a/§6.9/§7/§10, docs/VALIDATION.md §2.

**Deps.** STARK-0201 (only for the event-id table and boot order; no storage use).

**Notes.**
* **Keys** (the pure core's table; NVS namespace `stark`, values `u8`):

  | `stark_setting_t` | NVS key | Range | Default | Labels / unit |
  | --- | --- | --- | --- | --- |
  | `STARK_SET_BRIGHTNESS` | `bright` | 10–100, step 10 | 100 (V0.1 boot backlight) | % |
  | `STARK_SET_VOLUME` | `volume` | 0–3 | 3 (V0.1 duty) | Off, Low, Medium, High |
  | `STARK_SET_REPEAT` | `repeat` | 0–2 | 1 | Slow (600/180 ms), Normal (Kconfig, 400/120), Fast (250/60) |
  | `STARK_SET_LOG_LEVEL` | `loglvl` | 0–3 | 2 | Error, Warn, Info, Debug |

  plus `schema` = 1. The table is the only place a key is defined.
* **API:**
  ```c
  stark_err_t stark_settings_init(void);                    /* never fails the boot */
  uint8_t     stark_settings_get(stark_setting_t key);      /* any task */
  stark_err_t stark_settings_set(stark_setting_t key, uint8_t value); /* UI task */
  stark_err_t stark_settings_commit(void);                  /* writes dirty keys */
  stark_err_t stark_settings_restore_defaults(void);        /* set all + commit */
  const stark_setting_desc_t *stark_settings_desc(stark_setting_t key);
  ```
  `set` validates (`INVALID_ARG` out of range or off-step), updates RAM, marks dirty and,
  only if the value changed, publishes `STARK_SYS_SETTING` and logs
  `settings: <name>=<value>`. `commit` writes dirty keys and `nvs_commit`s:
  `settings: committed n=<k>` (nothing dirty → no write, no log).
* **Load** (`init`): `nvs_flash_init()`; on `ESP_ERR_NVS_NO_FREE_PAGES` /
  `ESP_ERR_NVS_NEW_VERSION_FOUND` erase and re-init (IDF's documented recovery; NVS holds
  only settings) with `settings: store reset (<reason>)` WARN. Missing key → default;
  out-of-range or off-step value → default, `settings: <name> invalid (<v>), default`
  WARN, rewritten at the next commit. A fresh store (no `schema`) writes `schema=1` and
  commits. Store unavailable (`nvs_open` fails) → RAM-only: defaults, `settings: store
  unavailable: <err>` WARN, `set` works, `commit` returns `STARK_ERR_IO`. Then exactly one
  line: `settings: loaded brightness=<v> volume=<v> repeat=<v> loglvl=<v> (<nvs|defaults|ram>)`.
* The core is pure and takes an injected store (`get_u8`/`set_u8`/`commit` returning
  `stark_err_t`); the port maps `nvs_*` onto it. Host tests run the core against
  `fake_nvs` with failure switches.
* **Appliers** (`main/settings_apply.c` — the composition root, because L3 services may
  not call each other): at boot after the services start and on every
  `STARK_SYS_SETTING`: brightness → `stark_display_set_backlight()`; volume →
  `stark_buzzer_set_volume()`; repeat → `stark_input_set_timing()`; log level →
  `stark_log_set_level("*", …)`, with the `key` tag kept at DEBUG for Info/Debug and set
  to the same level for Warn/Error (TESTING §4 contract unaffected at the default).
  Logs `settings: applied <name>=<value>`.
* `stark_err_t stark_input_set_timing(uint16_t repeat_delay_ms, uint16_t repeat_interval_ms)`
  validates with the core's existing rule, hands the value to the sampler under a
  spinlock, and the sampler applies it before its next `input_core_update()` through the
  new pure `input_core_set_timing()` — key state is kept, the next repeat uses the new
  interval.
* `stark_err_t stark_buzzer_set_volume(uint8_t level)`: 0 mutes (requests succeed
  silently), 1/2/3 → duty `buzzer_volume_duty()` = 5 / 15 / 50 % (pure, host-tested;
  loudness is a V1 measurement).
* **Harness — reset phases:** `resets = [ { at_ms = 2500 } ]` sends `reset` on the esp-emu
  `--control-tcp` channel (flash persists inside the process); presses and pokes take an
  optional `phase` (0 before the first reset, 1 after, …) and the next phase begins when
  emulated time restarts. `end_ms` applies to the last phase. If the 0.44.0 GDB stub
  does not survive a chip reset, phases run as successive esp-emu processes over one
  copied flash image with `--save-state`; either way record the mechanism in
  docs/VALIDATION.md §2 with the evidence. **As built:** the stub does not survive, so the
  key is `control = [ { at_ms, command, phase } ]`: a `"reset"` ends the phase and the next
  phase is a new run over the saved image; any other command (`erase-region …`) goes to
  the control channel, fire-and-forget.
* Boot order (ARCHITECTURE §7): `stark_settings_init()` right after `stark_event_init()`
  (log level takes effect early); appliers run after `stark_input_start()`.
* `check_layers.py`: `stark_settings` L3, sideways edge `stark_settings → stark_event`;
  `settings_core.c` pure.

**Host tests.** `test_settings_core.c`: defaults on a fresh store and `schema` written;
round trip; each invalid value class replaced and rewritten; `set` range/step rejection;
no event/log when unchanged; commit writes only dirty keys; restore defaults; every
`fake_nvs` failure (open, get type mismatch, set, commit) → RAM-only or `IO` exactly as
specified. 100 % lines of `settings_core.c`. `test_input_core.c`: timing change mid-hold.
`test_buzzer_volume.c`: duty table and mute.

**Emulator** (production image). `v02-settings-store.toml`: phase 0 on blank NVS →
`settings: loaded … (defaults)`; reset; phase 1 → `settings: loaded … (nvs)`;
`settings: applied` lines present; no `store unavailable`.

**Fault injection.** Host: every store failure above, corrupted values, a schema newer
than 1 (values still validated). Emulator: `erase-region` of the NVS partition over the
control channel between phases → next boot `(defaults)` again (proves recovery from a
wiped store).

**AC.**
1. `v02-settings-store.toml` passes in CI, including the erase-region recovery.
2. `settings_core.c` 100 % lines; input/buzzer additions covered.
3. No NVS failure can stop the boot (host, every failure switch).
4. Applied values reach their services (`settings: applied` lines; backlight/buzzer
   levels themselves are physical, deferred).
5. ARCHITECTURE §6.9 moves `stark_settings` to a contract; §6.6/§6.6a gain the setters.

**Out of scope.** The Settings app (STARK-0205), per-app settings, string/blob settings,
settings import/export to SD, factory reset of anything but these keys.

**Resource limits.** RAM ≤ 256 B static; NVS writes only on `commit` (no write per key
press); flash ≤ +24 kB (NVS is already linked by the PHY/IDF — measure).

**CI.** New component, host tests, harness `resets`, one scenario. **Security.** No
secrets in NVS; NVS encryption stays off (nothing sensitive stored) — recorded.
**Physical HIL (deferred to V1).** Survival across a real power cycle; backlight levels
visibly distinct; buzzer volume steps audible.

---

## STARK-0205 — Settings app

**Goal.** The user changes brightness, volume, key repeat and log level, sees each
change take effect immediately, restores defaults with a confirmation, and the values
survive a reboot.

**Layer.** L4 `stark_ui` (menu value column); L5 app; composition root (registry).

**Files.** `components/stark_ui/{ui_menu.c,include/ui_menu.h}` (optional value text per
item, LEFT/RIGHT hook), `apps/app_settings/**` (new), `main/app_registry.{c,h}`,
`test/host/{test_ui_settings.c,test_ui_launcher.c,CMakeLists.txt}`,
`test/emu/v02-settings-persist.toml`, existing scenarios' `app: registry` lines,
ARCHITECTURE §6.7, TESTING §4.

**Deps.** STARK-0204, STARK-0202 (registry/category placement).

**Notes.**
* `ui_menu` gains `const char *(*value)(size_t index, void *ctx)` (right-aligned value text,
  NULL = none) and `bool (*adjust)(size_t index, int dir, void *ctx)` for LEFT/RIGHT
  (returns true when the value changed → the row is damaged). Menus without them render
  pixel-identically to V0.1 (launcher goldens unchanged).
* **App** (id `settings`, title `Settings`, category `Device`, registry after `storage`):
  rows `Brightness 100%`, `Volume High`, `Key repeat Normal`, `Log level Info`,
  `Restore defaults`. LEFT/RIGHT (with key repeat) step a value → `stark_settings_set()`
  → applied live by the composition root; OK on a value row steps forward with wrap.
  `Restore defaults` → `stark_ui_dialog_confirm("Restore defaults?", …)` → OK →
  `stark_settings_restore_defaults()`. Leaving the app (`on_stop`: BACK, long-BACK,
  fault) calls `stark_settings_commit()`. ≤ 150 lines per file.
* Changing the log level to Error hides INFO scenario lines by design; the scenarios
  never leave it there.

**Host tests.** `test_ui_settings.c` on the host UI port with the real `stark_settings`
core over `fake_nvs`: each row's text and value pixel-identical to inspected goldens;
LEFT/RIGHT clamps at range ends; OK wraps; restore-defaults confirm → defaults; BACK
commits (fake store shows the writes). `test_ui_launcher.c`: Device category rows.

**Emulator** (production image). `v02-settings-persist.toml`: Settings → brightness
down twice (`settings: brightness=80`), volume down once (`settings: volume=2`) → BACK
(`settings: committed n=2`) → reset → phase 1 `settings: loaded brightness=80 volume=2
repeat=1 loglvl=2 (nvs)`, `settings: applied brightness=80`; then Settings → Restore
defaults → OK → BACK → reset → `settings: loaded brightness=100 volume=3 … (nvs)`.

**AC.**
1. `v02-settings-persist.toml` passes in CI (ROADMAP V0.2 exit 1, software half).
2. Goldens inspected; V0.1 launcher/menu goldens unchanged.
3. App files ≤ 150 lines each; no edit under `components/` except the `ui_menu`
   extension named here.

**As built.** Settings sorts before Storage in the Device category, so the launcher rows
become Device header 10, Settings 11, Storage 12; `v01-hello` (three UPs from About) and the
V0.1 soak (three DOWNs after each Hello visit) follow, as do the `sel=12 "Storage"` lines.
The host test uses a UI-port `stark_settings` over the real core and the fake NVS
(`test/host/port/ui_port_settings.c`); the opening frame is pinned after inspection.

**Out of scope.** Wi-Fi/BT/time settings, per-app settings pages, a slider widget.

**Resource limits.** App static RAM ≤ 1 kB; no heap.

**CI.** Host test, scenario. **Security.** None. **Physical HIL (deferred to V1).**
Brightness/volume perceptible on the breadboard; repeat presets feel right.

---

## STARK-0206 — Rotating file log sink for `stark_log`

**Goal.** Console log lines are also kept, bounded, on the card in
`/sd/stark/logs/`, rotating, without ever blocking the task that logged, and without
changing a single `STARK_LOG*` call site.

**Layer.** L1 `stark_log` (capture ring, pure core `log_ring.c`); L3 `stark_storage`
(writer + pure rotation plan `log_rotate.c`).

**Files.** `components/stark_log/{stark_log.c,log_ring.{c,h} (new),include/stark_log.h,Kconfig.stark (new),CMakeLists.txt}`,
`components/stark_storage/{storage_log.c (new),log_rotate.{c,h} (new),stark_storage.c,Kconfig.stark}`,
`main/Kconfig.projbuild`, `test/host/{test_log_ring.c,test_log_rotate.c,test_storage_log.c,CMakeLists.txt}`,
`test/emu/storage/v02-log-file.toml`, ARCHITECTURE §6.2a (stark_log), §8, TESTING §4.

**Deps.** STARK-0203.

**Notes.**
* **Capture** (`stark_log`): `stark_log_init()` installs an `esp_log_set_vprintf()` hook
  that forwards to the previous function (UART unchanged) and appends the formatted line
  (≤ 159 chars, truncated with `…`) to a static byte ring of `CONFIG_STARK_LOG_RING_BYTES`
  (4096; 0 disables capture) under a spinlock — no allocation, no blocking, whole lines
  only, oldest lines dropped when full and counted. API:
  `size_t stark_log_ring_take(char *buf, size_t max)` (whole lines, oldest first) and
  `uint32_t stark_log_ring_dropped(void)` (since last take). Lines logged before the card
  mounts stay in the ring, so the boot log reaches the file.
* **Writer** (`storage_log.c`, in the storage task): while mounted, every
  `CONFIG_STARK_STORAGE_LOG_FLUSH_MS` (1000) or when the ring is half full, appends the
  taken bytes to `logs/stark.log` via the STARK-0203 helpers (append mode, open and close
  per flush so a removal loses at most one flush), preceded by
  `--- <n> log lines dropped ---` when lines were lost. First write after each mount
  logs `storage: logging to logs/stark.log` once. The writer never logs on success
  (no feedback loop).
* **Rotation** (pure plan, `log_rotate.c`): before an append that would push `stark.log`
  past `CONFIG_STARK_STORAGE_LOG_FILE_KB` (64), remove `stark.<N-1>.log`, rename
  `stark.<i>.log` → `stark.<i+1>.log` downwards, rename `stark.log` → `stark.1.log`, with
  `N = CONFIG_STARK_STORAGE_LOG_FILES` (4): the log directory never exceeds
  `N × 64 kB` plus one flush. A failing step aborts that rotation and the append goes to
  the existing file; the next flush retries.
* Eject (STARK-0202) and removal: eject flushes first; removal keeps untaken lines in the
  ring. `storage: ejected log=<bytes written this mount>` replaces `storage: ejected`.
* `CONFIG_STARK_STORAGE_LOG_FILE` (y) turns the writer off without touching capture.
  **As built:** dropped — `STARK_LOG_RING_BYTES = 0` turns capture and therefore the file
  off, one knob instead of two. The writer reaches the file system through the public
  helpers plus two private engine calls (`storage_files_rename`, `storage_files_size`),
  runs outside the storage lock, and takes its ring through an injected function so the
  host tests feed it directly. Stack headroom is measured with a GDB dump of the stacks'
  fill pattern on the storage image (the Diagnostics app logs no task table):
  esp_timer task 2,500 of 3,584 B untouched, storage task 2,024 of 4,096 B.

**Host tests.** `test_log_ring.c`: whole-line semantics, wrap, oversize line, drop
counting, take into a small buffer; 100 % lines. `test_log_rotate.c`: plans for every
existing-file combination and N = 1…4; 100 % lines. `test_storage_log.c` on the POSIX ops
(temp dir) and `fault_io`: append, rotation sequence and bound after 1 MB of lines, a
failure at each rotation step, removal between take and write, dropped-lines marker.

**Emulator** (storage image). `v02-log-file.toml`: mounted → `storage: logging to
logs/stark.log`; navigate for a few seconds; Storage → `Eject` → OK →
`storage: ejected log=` with a non-zero count (`expect_re`); no panic; task table shows
every task's stack HWM ≥ 512 B (Diagnostics log line, `expect_re`).

**Fault injection.** Host: as above. Emulator: poke `present = 0` during a flush (no
panic, `storage: card removed`, the ring keeps capturing).

**AC.**
1. `v02-log-file.toml` passes in CI; no call site changed (`git diff` shows no
   `STARK_LOG*` edits outside `stark_log`).
2. The log directory is bounded by `N × size` + one flush (host, 1 MB run).
3. Logging never blocks the caller (spinlock + memcpy only; reviewed, and the 5 ms
   input timer shows no `drops=` in any scenario).
4. Host coverage: `log_ring.c` and `log_rotate.c` 100 %.

**Out of scope.** Log levels per sink, log export over USB (V0.7), timestamps beyond
esp_log's, compression, a log viewer app.

**Resource limits.** Ring 4 kB static; writer adds ≤ 512 B to the storage task's stack
HWM; per-line hook stack ≤ 192 B; flash ≤ +4 kB.

**CI.** Host tests, one scenario. **Security.** Logs stay on the device's own card;
STARK logs contain no secrets (AGENTS.md); later radio milestones decide what they may
log (SECURITY_SCOPE §5: transmissions are logged). **Physical HIL (deferred to V1).**
Write endurance and timing on a real card; log integrity after a real pull.

---

## STARK-0207 — V0.2 exit scenarios, soak, measurements, milestone close-out

**Goal.** Every V0.2 exit criterion's software half is demonstrated in CI and recorded,
and every physical half is listed, unclaimed, for V1.

**Layer.** Tests, CI, docs.

**Files.** `test/emu/v02-no-card.toml`, `test/emu/storage/{v02-write-under-render.toml,v02-remove-mid-write.toml,v02-unusable-card.toml}`,
`test/emu/soak/v02-soak.toml` (storage image), `.github/workflows/ci.yml` (soak job runs
both soaks), `docs/measurements.md`, `docs/VALIDATION.md` §3.5, `README.md`, TESTING
§4/§5, ROADMAP (V0.2 status).

**Deps.** STARK-0206.

**Notes.**
* `v02-no-card.toml` (production image, exit 4): no card → `storage: no card`; visit
  every app (About, Diagnostics, Input/Display/Buzzer/App Test, Hello, Storage — shows
  `No card`, write test refused —, Settings — change and restore a value); `drops=0`,
  `heap_min`.
* `storage/v02-write-under-render.toml` (exit 2): write test running, a DOWN press during
  it moves the selection (`menu: sel=` between `wtest start` and `wtest ok`),
  `frames=` non-zero, CRC line present.
* `storage/v02-remove-mid-write.toml` (exit 3): poke `present = 0` after
  `wtest start` → `storageapp: wtest failed: I/O error at <offset>`, `storage: card
  removed`, `dialog: open "SD card removed"`, no panic; poke `present = 1` → `storage:
  mounted`, `storage: swept 1 tmp`; a fresh write test then passes.
* `storage/v02-unusable-card.toml` (exit 4, storage image): poke `formatted = 0` and
  `present = 0` → removed → `present = 1` → `storage: unusable card: Not supported`;
  every app still reachable.
* `soak/v02-soak.toml` (storage image, 60 s emulated): V0.1 soak path plus Settings
  changes, two write tests, one remove/insert, one eject/mount; `drops=0`, root
  `heap_delta_max = 1024`. Runs in `esp-emulator-soak` with the V0.1 soak.
* `docs/measurements.md` V0.2 rows: heap at boot and at the root (production and storage
  images), storage/settings/log-ring RAM, flash delta per component, write-test duration
  *(emulated, informational)*, soak heap delta, task HWMs. A **V0.2 exit-criteria
  evidence** table with two columns per criterion: software evidence (links to CI
  scenarios and host tests) and **physical evidence: deferred to V1** (ROADMAP V1 exit 8).
* README status → "V0.2 complete (software-verified; physical microSD at V1)".

**AC.**
1. Every V0.2 exit criterion's software half demonstrably met, evidence in
   `docs/measurements.md`; every physical half listed as deferred, none claimed.
2. All V0.2 scenarios and both soaks pass in CI; `check_emu_image.py` green.
3. `grep -rIiE 'wokwi|qemu|esp_emu|emu_medium' components/ apps/ main/` is empty.
4. No scenario asserts a wall-clock value.
5. ADR-0008's risk recorded as open in ARCHITECTURE §13 with the V1 measurement that
   closes it.

**As built.** The test medium re-registers the mounted volume's diskio with
wear-levelling calls gated on `emu_medium_present`, so a pull fails the next sector
read/write (ADR-0018 §3); `v02-remove-mid-write` pulls at 1 500 ms emulated, 20 480 B
into the stream (deterministic), and forbids a failure at offset 0. The V0.2 soak runs on
the storage image (it lives in `test/emu/soak/`; the harness unit test allows storage
scenarios there), and the `esp-emulator-soak` job builds that image too.

**Out of scope.** Any hardware work; V0.3 tasks.

**CI.** Scenarios in the existing jobs; the soak job runs the V0.2 soak too.
**Security.** None new. **Physical HIL (deferred to V1).** ROADMAP V1 exit 8 in full.

---

# V0.3 — infrared lab

**Scope source:** [ROADMAP.md](ROADMAP.md) "V0.3". Nothing from V0.4+ is pulled forward;
no protocol beyond NEC, NEC-extended, RC5, RC6 mode 0 and Sony SIRC (12/15/20-bit) plus
the raw format; no code databases, brute or sweep transmission (SECURITY_SCOPE §3).

**Completion levels (ADR-0019, owner decision 2026-10-24).** *V0.3 complete* means IR
**software / protocol verified**. It never means physical IR verified. Every task lists
its software evidence and its **physical HIL evidence (deferred to V1)**, collected in
ROADMAP V1 exit 9, the V1 hardware table and `docs/bringup/v1-ir.md`.

**Validation layers** (each task uses the narrowest one that proves its claim):

* **Host (Tier 1)** — the pure IR core: timing match, every codec, the raw format, symbol
  conversion, the capture ring and the transmit gate, against committed **spec-derived
  vectors** (`test/host/vectors/ir_*.h`, generated by `scripts/gen_ir_vectors.py` from
  published protocol timings with seeded jitter; ADR-0019 §3) and malformed input.
* **Host UI port (Tier 4B)** — the IR app's screens, inspected goldens, with a fake
  `stark_ir`.
* **Emulator, production image (Tier 3)** — boot, RMT channel creation, RX/TX lifecycle,
  and with the scenario key `rmt_loopback = "0:2"` the production firmware's own
  transmissions received back: encoder → RMT TX → (baseband loop) → RMT RX → symbol
  conversion → decoder → event → app/log. Carrier, light and receiver are **not** in
  this path (ADR-0019 §2).
* **Emulator, storage test image** — the same, plus SD: captures seeded at build time
  into its FAT partition (`test/emu/storage_image/seed/stark/captures/*.ir`, spec-derived,
  documented) are browsed and replayed, received back and saved.

**Hardware.** None. `IR_TX` = GPIO 47 and `IR_RX` = GPIO 48 are already reserved
(HARDWARE.md §2.2); STARK-0303 moves them into `stark_board`.

**Exit-criteria map** (ROADMAP V0.3; each row's V1 half is ROADMAP V1 exit 9):

| Exit criterion | V0.3 software evidence | Proven by |
| --- | --- | --- |
| 1. ≥ 20 vectors per protocol | ≥ 20 spec-derived host vectors per protocol + encode → loopback → decode on the production firmware for every protocol | STARK-0301, STARK-0302 (host), STARK-0304 (loopback self-test), STARK-0307 (`storage/v03-protocols.toml`) |
| 2. Capture, save, replay | capture → save → browse → replay → captured again through the loopback on the storage image; gated, confirmed, logged | STARK-0305, STARK-0306, STARK-0307 (`storage/v03-capture-replay.toml`) |
| 3. Raw capture/replay of an unsupported protocol | raw round trip on the host; a raw-only seeded signal replayed and captured back within tolerance | STARK-0302, STARK-0307 |

**System event id** (ARCHITECTURE §6.3): 4 `STARK_SYS_IR` (`arg` = `STARK_IR_EVT_RX` 1, a
capture is ready; `STARK_IR_EVT_TX_DONE` 2; `STARK_IR_EVT_TX_FAILED` 3).

**Launcher.** The IR app forms a new category **Lab**, appended after Device; it becomes
the last row (14), so UP-from-About wrap paths in scenarios gain one press (STARK-0305).

**Common definitions** (`components/stark_ir/include/ir_types.h`, pure, used by every task):

```c
#define IR_MAX_DURATIONS 256          /* marks and spaces of one capture/transmission */
typedef enum { IR_PROTO_UNKNOWN = 0, IR_PROTO_NEC, IR_PROTO_NECX, IR_PROTO_RC5,
               IR_PROTO_RC6, IR_PROTO_SIRC12, IR_PROTO_SIRC15, IR_PROTO_SIRC20,
               IR_PROTO_COUNT } ir_protocol_t;
typedef struct { uint16_t n; uint16_t us[IR_MAX_DURATIONS]; } ir_timings_t; /* mark first */
typedef struct {
    ir_protocol_t protocol;
    uint16_t address;   /* NEC 8, NECX 16, RC5 5, RC6 8, SIRC 5/8/13 bits */
    uint16_t command;   /* NEC/NECX 8, RC5 7 (incl. field bit), RC6 8, SIRC 7 */
    bool repeat;        /* NEC/NECX repeat code */
    uint8_t toggle;     /* RC5/RC6 toggle bit */
} ir_frame_t;
typedef struct { ir_timings_t timings; uint32_t carrier_hz; ir_frame_t frame; } ir_signal_t;
```

---

## STARK-0301 — IR codec core: timing model, NEC/NEC-extended, vector generator

**Goal.** The protocol-independent timing model and the NEC family encode and decode
exactly, tolerate realistic timing error and reject malformed frames, proven on ≥ 20
deterministic vectors per protocol.

**Layer.** L2 pure core inside the new component `stark_ir` (no ESP-IDF; the RMT port
arrives with STARK-0303). Host test infrastructure.

**Files.** `components/stark_ir/{include/ir_types.h,include/ir_codec.h,ir_timing.{c,h},ir_nec.c,ir_codec.c,CMakeLists.txt}`
(new; target build compiles the pure sources), `scripts/gen_ir_vectors.py` (new) +
`scripts/test_gen_ir_vectors.py`, `test/host/vectors/ir_nec_vectors.h` (generated,
committed), `test/host/{test_ir_nec.c,test_ir_timing.c,CMakeLists.txt}`,
`scripts/test_host.sh` (coverage filter), `scripts/check_layers.py` (`stark_ir` L3),
ARCHITECTURE §6.9 (deferred row → contract stub), §10.

**Deps.** STARK-0207.

**Notes.**
* **Timing match** (`ir_timing.c`): `bool ir_match(uint32_t measured_us, uint32_t
  nominal_us, uint8_t tol_pct)` — inside `nominal ± max(tol_pct %, 60 µs)` (the absolute
  floor covers short marks where a percentage is smaller than receiver quantisation).
  Default tolerance `IR_TOL_PCT` 25. Boundary behaviour is part of the contract and
  tested at nominal ± (tol − 1) % and ± (tol + 1) %.
* **Codec API** (`ir_codec.h`):
  ```c
  stark_err_t ir_encode(const ir_frame_t *f, ir_timings_t *out, uint32_t *carrier_hz);
  ir_protocol_t ir_decode(const ir_timings_t *t, ir_frame_t *out);   /* UNKNOWN: no match */
  const char *ir_protocol_name(ir_protocol_t p);                     /* "NEC", "RC6" … */
  ```
  `ir_decode` tries each protocol decoder in a fixed order and returns the first that
  matches completely; protocol-specific decoders never see raw-format concerns.
* **NEC** (38 kHz): leader 9000/4500, bit mark 560, space 560 (0) / 1690 (1), LSB first,
  32 bits = address, ~address, command, ~command, stop mark 560. A frame whose address
  byte and its inverse do not complement is **NEC-extended** (16-bit address) when the
  command pair complements; a command pair that does not complement is rejected
  (malformed). Repeat code 9000/2250/560 → `repeat = true`, address/command 0.
  Encoding NEC requires address ≤ 0xFF; NECX encodes the 16-bit address verbatim and is
  decoded as NECX only when its low/high bytes are not complements (otherwise it is, by
  definition, standard NEC — documented, and a vector covers it).
* **Vectors** (`gen_ir_vectors.py`, standard library only, seeded PRNG, output byte-stable
  and checked in CI by regenerating and diffing): per protocol ≥ 20 frames — nominal
  timings; uniform jitter up to ± 15 %; worst-case ± 24 % on every duration (must decode);
  ± 26 % on one duration (must not decode as that protocol); edge values (address/command
  0x00, 0xFF, 0x5A/0xA5 patterns); repeat codes; truncated frames; an extra pulse; a
  missing stop mark. Each vector records `{label, timings[], expect_protocol, address,
  command, repeat, toggle}`. Header comment: "spec-derived, not recorded (ADR-0019 §3)".

**Host tests.** `test_ir_timing.c`: tolerance boundaries, floor, zero/overflow inputs.
`test_ir_nec.c`: every NEC/NECX vector decodes as labelled; encode(frame) equals the
nominal timing list exactly; encode → decode round trip for all 65 536 NEC
address/command combinations (cheap) and a 4 096-sample sweep of NECX; malformed classes
rejected (`IR_PROTO_UNKNOWN`). `ir_timing.c`, `ir_nec.c`, `ir_codec.c` 100 % lines.

**Emulator.** None (no driver yet); the target build compiles `stark_ir`'s pure sources.

**Fault injection.** The malformed vector classes above; `ir_decode` on `n = 0`,
`n = IR_MAX_DURATIONS`, odd/even `n`, durations of 0 and 65 535.

**AC.**
1. ≥ 20 NEC and ≥ 20 NECX vectors, generated deterministically, committed, regenerated
   identically in CI; all pass.
2. Tolerance boundaries behave as specified (± 24 % decodes, ± 26 % does not) on every
   duration class, not tuned to one frame.
3. Round trips exhaustive (NEC) and sampled (NECX); malformed frames rejected.
4. 100 % lines of the three core files; `check_layers.py` classifies `stark_ir`.

**Out of scope.** RC5/RC6/SIRC and the raw format (STARK-0302), any RMT code
(STARK-0303/0304), NEC variants beyond NEC/NECX (Samsung32, Apple…).

**Resource limits.** Core code ≤ 6 kB flash; no allocation; `ir_timings_t` 514 B (callers
decide where it lives).

**CI.** New host tests; `lint` regenerates the vectors and fails on a diff.
**Security.** Encode-only of user-chosen frames; no code tables. **Physical HIL
(deferred to V1).** ≥ 20 NEC/NECX vectors recorded from our own remotes and decoded.

---

## STARK-0302 — IR codec core: RC5, RC6 mode 0, Sony SIRC, raw timing format

**Goal.** The remaining protocols encode and decode under the same rules, and any
capture — decoded or not — round-trips through a documented text format for SD.

**Layer.** L2 pure core in `stark_ir`.

**Files.** `components/stark_ir/{ir_rc5.c,ir_rc6.c,ir_sirc.c,ir_raw.{c,h},ir_codec.c,include/ir_codec.h,CMakeLists.txt}`,
`scripts/gen_ir_vectors.py`, `test/host/vectors/ir_{rc5,rc6,sirc}_vectors.h`,
`test/host/{test_ir_codecs.c,test_ir_raw.c,CMakeLists.txt}`,
`scripts/test_host.sh`, `docs/ir-format.md` (new: the `.ir` file format).

**Deps.** STARK-0301.

**Notes.**
* **RC5** (36 kHz): bi-phase (Manchester), unit 889 µs, 14 bits MSB first: S1 = 1, S2 =
  inverted bit 6 of the command (RC5 with the extended field), toggle, 5 address bits,
  6 command bits; a 1 is space-then-mark. Decoding works from half-bit edges; a capture
  starting with the first mark (the leading space is invisible) is the normal case.
* **RC6 mode 0** (36 kHz): leader mark 2666 / space 889, start bit 1, mode bits 000,
  trailer (toggle) bit of double length, 8 address bits, 8 command bits, unit 444 µs,
  bi-phase with RC6's polarity (1 = mark-then-space). Other RC6 modes decode as
  `IR_PROTO_UNKNOWN` (raw).
* **SIRC** (40 kHz): start mark 2400, space 600, bit marks 1200 (1) / 600 (0), LSB first:
  7 command bits then 5 (12-bit), 8 (15-bit) or 5 + 8 (20-bit: address 5 bits, extended 8
  bits → `address` holds 13 bits) address bits; the variant is the bit count.
* **Raw format** (`ir_raw.c`, `docs/ir-format.md`): a small line-based text file, so a
  user can read it on a PC:
  ```
  stark-ir 1
  protocol NEC            # or RAW for an undecoded capture
  address 0x00F7
  command 0x0012
  carrier 38000
  timings 9000 4500 560 560 … 560
  ```
  `ir_raw_format(const ir_signal_t *, char *out, size_t len)` and
  `stark_err_t ir_raw_parse(const char *text, size_t len, ir_signal_t *out)`. The parser
  is strict and bounded: unknown keys ignored, missing `timings` or `stark-ir 1` →
  `INVALID_ARG`, more than `IR_MAX_DURATIONS` values, a value of 0 or > 65 535, a carrier
  outside 20–60 kHz, non-numeric tokens or an over-long line → `INVALID_ARG`; never reads
  past `len`. `timings` are authoritative on replay; the decoded fields are informational
  and re-derived (`ir_decode`) after parsing — a file whose fields disagree with its
  timings is accepted with the decoded values (documented).

**Host tests.** One file per protocol: every vector (≥ 20 each, same classes as
STARK-0301 adapted to bi-phase: half-bit jitter, a missing half-bit, a doubled edge),
exact nominal encodings, exhaustive round trips (RC5 all 2 × 32 × 128, RC6 all 2 × 256 ×
256, SIRC all variants × all values). `test_ir_raw.c`: format → parse round trip for
every vector (decoded and RAW); a 256-duration capture; every malformed-input class
above; a truncated buffer; fuzz loop of 10 000 seeded random byte strings never crashing
(ASan/UBSan). 100 % lines of each new file.

**Emulator.** None.

**Fault injection.** Malformed bi-phase streams, decoder ambiguity (a capture valid for
two protocols — the documented order decides, tested), parser fuzzing.

**AC.**
1. ≥ 20 vectors each for RC5, RC6-0, SIRC-12, SIRC-15, SIRC-20; all pass; tolerance
   boundaries as in STARK-0301.
2. Exhaustive round trips pass; malformed streams rejected.
3. `docs/ir-format.md` describes the format; parser fuzzing clean under ASan/UBSan.
4. 100 % lines of the new core files.

**As built.** One host file covers the five bi-phase/pulse-width tables
(`test_ir_codecs.c`) instead of one per protocol. Bi-phase decoding classifies each
duration as k units (k = round(d / unit), then a ± 25 % check against k units); RC6 tries
the nominal unit first and then a unit estimated from its leader, used only when the
leader's mark and space agree within 10 % — uniform ± 24 % scaling decodes, one pulse off
by 26 % does not. The generator's "doubled edge" class was replaced by "over-long pulse":
splitting a pulse only shifts the bi-phase phase and can produce another valid frame
(RC5/RC6 carry no checksum), so it is not a malformed-input test.

**Out of scope.** RC6 modes ≠ 0, RC-MM, Samsung, Panasonic/Kaseikyo, JVC, learning
heuristics, compression of raw timings.

**Resource limits.** All codecs + raw ≤ 14 kB flash; parse/format allocate nothing.

**CI.** Host tests; vectors regenerated in `lint`. **Security.** The parser is the
first code that reads user files from SD: bounded, strict, fuzzed. **Physical HIL
(deferred to V1).** ≥ 20 recorded vectors per protocol from our own remotes.

---
## STARK-0303 — `stark_ir` RMT RX driver

**Goal.** IR frames arriving on `IR_RX` are captured by the ESP-IDF v6 RMT RX driver,
converted to timings, decoded and offered to the UI as events — without allocation,
without blocking the ISR, and with every failure counted.

**Layer.** L3 port of `stark_ir` (`stark_ir.c`) + L2 pure helpers (`ir_symbols.c`,
`ir_capture.c`); L0 `stark_board` (pins).

**Files.** `components/stark_board/{include/stark_board.h,board_devkitc1.c,stark_board.c}`
(`ir_tx` 47, `ir_rx` 48), `diagram.json` / `scripts/check_pins.py` as the pin check
requires, `components/stark_ir/{include/stark_ir.h,stark_ir.c,ir_symbols.{c,h},ir_capture.{c,h},Kconfig.stark,CMakeLists.txt}`,
`main/{stark_main.c,Kconfig.projbuild,CMakeLists.txt}`, `scripts/{check_layers.py,test_emu.py,test_emu_harness.py}`
(`rmt_loopback` key), `test/host/{test_ir_symbols.c,test_ir_capture.c,CMakeLists.txt}`,
`test/emu/v03-ir-rx.toml`, HARDWARE.md §2, ARCHITECTURE §6.1/§6.3/§6.9/§7/§8/§9/§10,
docs/VALIDATION.md §2.

**Deps.** STARK-0302.

**Notes.**
* **API** (`stark_ir.h`):
  ```c
  #define STARK_SYS_IR 4u
  enum { STARK_IR_EVT_RX = 1, STARK_IR_EVT_TX_DONE = 2, STARK_IR_EVT_TX_FAILED = 3 };
  stark_err_t stark_ir_init(void);          /* channels created, both idle */
  stark_err_t stark_ir_rx_start(void);      /* receive-first: the app turns RX on */
  stark_err_t stark_ir_rx_stop(void);
  stark_err_t stark_ir_take(ir_signal_t *out);  /* oldest capture; NOT_FOUND if none */
  typedef struct { uint32_t frames, decoded, unknown, overflows, dropped, tx; } stark_ir_stats_t;
  stark_err_t stark_ir_stats(stark_ir_stats_t *out);
  ```
  Board without IR pins (`-1`): `init` logs `ir: not fitted`, everything else returns
  `STARK_ERR_NOT_SUPPORTED`.
* **RX channel:** `rmt_new_rx_channel` on `IR_RX`, 1 MHz resolution (1 tick = 1 µs),
  `mem_block_symbols` large enough for `IR_MAX_DURATIONS / 2` symbols without DMA (the
  ESP32-S3 lets one RX channel take consecutive blocks; record the value chosen),
  `rmt_receive` with `signal_range_min_ns` 1250 (glitch filter) and
  `signal_range_max_ns` 12 000 000 (12 ms of idle ends a frame: longer than any space
  inside a supported frame — NEC's 4.5 ms — and shorter than any inter-frame gap). The
  done callback (ISR) only copies the symbol count and re-arms into the other half of a
  static double buffer, then notifies the IR task; a frame that fills the buffer is
  flagged and counted as an overflow.
* **IR task** (static, prio `CONFIG_STARK_IR_TASK_PRIO` 3, stack
  `CONFIG_STARK_IR_TASK_STACK` 3072, core 0): converts symbols to timings
  (`ir_symbols_to_timings`, pure: RMT `{level0,duration0,level1,duration1}` pairs → an
  alternating mark/space list, merging same-level neighbours, dropping a trailing zero
  duration), runs `ir_decode`, pushes into the capture ring (`ir_capture.c`, pure, 4
  slots, drop-oldest, counted), publishes `STARK_SYS_IR`/`RX`, and logs one line per
  frame (contract): `ir: rx NEC addr=0x00 cmd=0x12` / `ir: rx NEC repeat` /
  `ir: rx RAW n=<durations>`.
* `stark_ir_init()` in `app_main` after `stark_storage_init()`; RX stays off until an
  app starts it (receive-first, SECURITY_SCOPE §4.1).
* **Harness:** scenario key `rmt_loopback = "0:2"` passes `--rmt-loopback 0:2` (the
  verified pair for the first TX and first RX channel on the esp32s3 model, ADR-0019 §2).
* `check_layers.py`: `stark_ir` L3, sideways `stark_ir → stark_event`.

**Host tests.** `test_ir_symbols.c`: symbol pairs → timings for every vector's nominal
encoding (via a pure timings → symbols helper that STARK-0304 reuses), merging, trailing
zeros, a single-level frame, an empty buffer, the maximum length and one more.
`test_ir_capture.c`: ring order, drop-oldest counting, take on empty. 100 % lines.

**Emulator.** `v03-ir-rx.toml` (production image): boot → `ir: init rx=48 tx=47`;
the IR channels exist without disturbing anything else (all V0–V0.2 scenarios still
pass); RX start/stop is exercised by STARK-0304's self-test. No injected frames (the
emulator offers no pad stimulus; frames arrive through the loopback from STARK-0304 on).

**Fault injection.** Host: overflowing captures, symbol streams with zero durations,
ring overflow. Emulator: none beyond boot until TX exists.

**AC.**
1. The production image boots with the RMT RX channel created (`ir: init …`); every
   earlier scenario passes unchanged; heap ≥ 200 kB.
2. `ir_symbols.c`, `ir_capture.c` 100 % lines.
3. Pins only in `stark_board`; `check_pins.py`, `check_layers.py` pass;
   `grep -rIiE 'wokwi|qemu|esp_emu|loopback' components/ apps/ main/` empty.
4. ARCHITECTURE documents `stark_ir` RX, the event id and the task.

**As built.** The RX hardware memory is 64 symbols (the driver ping-pongs it into a
130-symbol buffer; no DMA). Boot heap dropped 9 568 B, not the ≤ 4 kB estimated above:
≈ 6.3 kB is static (capture ring 2.1 kB, IR task stack 3 kB, symbol buffer and work
signal ≈ 1 kB) and ≈ 3.2 kB the RMT driver's own allocation; free heap stays at 279 kB
(gate 200 kB). The port is target-only (as `stark_storage.c`); the pure parts are 100 %.

**Out of scope.** TX and carrier (STARK-0304), the app (STARK-0305), learning across
multiple frames, protocol auto-repeat merging beyond NEC's repeat code.

**Resource limits.** Static RAM ≤ 6 kB (double symbol buffer + ring of 4 × 514 B +
task stack 3 kB); heap at boot drops ≤ 4 kB; flash ≤ +40 kB (RMT driver).

**CI.** New task, host tests, one scenario, harness key. **Security.** Receive-only, off
by default. **Physical HIL (deferred to V1).** TSOP-class receiver output on GPIO 48 into
RMT RX on silicon; glitch filter and idle threshold against real remotes; the
DevKitC-1 v1.0 RGB LED on GPIO 48 (cosmetic, HARDWARE.md §2.2) checked.

---

## STARK-0304 — `stark_ir` RMT TX driver with carrier and safety gating

**Goal.** A signal is transmitted on `IR_TX` with its protocol's carrier, only through a
gate that enforces SECURITY_SCOPE §4's transmit rules, every transmission is logged, and
the production firmware's own transmission is received back through the emulator
loopback for every protocol.

**Layer.** L3 port of `stark_ir` + L2 pure gate (`ir_tx_guard.c`); App Test (L5) gains a
self-test item.

**Files.** `components/stark_ir/{stark_ir.c,ir_tx_guard.{c,h},ir_symbols.{c,h},include/stark_ir.h,Kconfig.stark}`,
`apps/app_apptest/**` (`IR self-test`), `test/host/{test_ir_tx_guard.c,test_ir_symbols.c,CMakeLists.txt}`,
`test/emu/v03-ir-loopback.toml`, ARCHITECTURE §6.9, TESTING §4, docs/VALIDATION.md §2/§3.6.

**Deps.** STARK-0303.

**Notes.**
* **API:**
  ```c
  /* Starts a transmission and returns at once; STARK_SYS_IR TX_DONE / TX_FAILED follows.
     Call only after the user confirmed (SECURITY_SCOPE §4.2). */
  stark_err_t stark_ir_transmit(const ir_signal_t *s, uint8_t repeats);
  ```
  Errors: `NOT_SUPPORTED` (no IR on this board), `INVALID_ARG` (rejected by the gate),
  `BUSY` (a transmission is running or the minimum interval has not elapsed).
* **Gate** (`ir_tx_guard.c`, pure, host-tested): durations 1 … `IR_MAX_DURATIONS`, each
  50 … 65 535 µs, an odd count (ends on a mark); total signal time ≤ 1 000 ms; carrier
  30–60 kHz (default by protocol: NEC/NECX 38 kHz, RC5/RC6 36 kHz, SIRC 40 kHz; RAW
  keeps its captured value, else 38 kHz); duty fixed at 33 %; repeats ≤ 3 per call with
  the protocol's frame period (NEC 108 ms, RC5/RC6 114 ms, SIRC 45 ms, RAW: 100 ms gap);
  at least `CONFIG_STARK_IR_TX_MIN_INTERVAL_MS` (1000) between the end of one
  transmission and the start of the next. No "repeat forever" exists in the API.
* **TX channel:** `rmt_new_tx_channel` on `IR_TX`, 1 MHz, `rmt_apply_carrier`
  (frequency from the signal, duty 0.33), a copy encoder over the symbols produced by
  `ir_timings_to_symbols()` (pure). The IR task waits for `rmt_tx_wait_all_done` with a
  timeout of total time + 100 ms; a timeout disables and re-enables the channel and
  reports `TX_FAILED`.
* **Log (guardrail 5), one line per transmission:**
  `ir: tx NEC addr=0x00 cmd=0x12 carrier=38000 dur=<ms> repeats=<k>` (RAW:
  `ir: tx RAW n=<durations> carrier=<hz> dur=<ms> repeats=<k>`), then `ir: tx done` or
  `ir: tx failed: <err>`. The log file (STARK-0206) keeps them.
* **App Test → `IR self-test`:** confirm dialog ("Transmit IR test frames?", naming the
  protocols and carriers) → RX on → transmits one fixed frame per protocol (NEC 0x00/0x12,
  NECX 0x1234/0x56, RC5 0x05/0x35, RC6 0x10/0x20, SIRC-12/15/20 fixed values — the
  project's own lab test values) one after another, honouring the gate's interval →
  compares each received frame with what was sent → `apptest: ir self-test <proto>
  ok|mismatch|timeout` and a final summary. On real hardware it needs the LED and the
  receiver to see each other; in the emulator it runs through the loopback.

**Host tests.** `test_ir_tx_guard.c`: every rule and its boundary (1 000 ms exactly / + 1,
3 vs 4 repeats, 29 999 / 30 000 Hz, the interval at − 1 ms / exactly), carrier defaults
per protocol. `test_ir_symbols.c`: timings → symbols → timings identity for every vector.
100 % lines of `ir_tx_guard.c`.

**Emulator.** `v03-ir-loopback.toml` (production image, `rmt_loopback = "0:2"`): App
Test → IR self-test → confirm → for every protocol `ir: tx <proto> …`, `ir: rx <proto>
addr=… cmd=…` with the same values, `apptest: ir self-test <proto> ok`; then the gate:
an immediate second run is refused (`BUSY`) until the interval elapses; repeated
self-tests (×3) leave the heap unchanged (`heap_delta_max`). What this proves and does
not prove is stated in the scenario header (ADR-0019 §2).

**Fault injection.** Host: every gate rejection. Emulator: a transmission with the
loopback **off** (scenario without `rmt_loopback`) → every protocol reports
`timeout`, no panic, RX/TX still usable afterwards.

**AC.**
1. `v03-ir-loopback.toml` passes in CI: all seven protocol variants encoded → RMT TX →
   loopback → RMT RX → decoded to the sent values on the production firmware.
2. The no-loopback scenario reports timeouts without a panic.
3. Every transmission is logged with protocol, payload, carrier, duration and repeats;
   none happens without a confirmation (dialog line precedes every `ir: tx`).
4. `ir_tx_guard.c` 100 % lines; gate boundaries tested.
5. Heap unchanged across three self-test runs (± 256 B).

**As built.** App Test's self-test is item 7 (`IR self-test`, reached with UP from the
first item). Its worker retries a `BUSY` from the interval rule every 50 ms, so the
"immediate second run is refused" check lives in the host gate tests rather than the
scenario. The three-run heap check is a throwaway run (heap 276 084 → 276 084 B, Δ 0),
like V0.2's remove/insert check. The host UI port gained a fake `stark_ir`
(`test/host/port/ui_port_ir.c`), and the host build caught a missing `<stddef.h>` in
`ir_tx_guard.c` that the firmware build had hidden.

**Out of scope.** Transmit power control, carrier sweeps, TX from anywhere but a
confirmed user action, sequences of different signals in one transmission.

**Resource limits.** TX symbol buffer ≤ 1 kB static; TX adds ≤ 1 kB heap; flash ≤ +8 kB.

**CI.** Host tests, two scenarios (loopback and no-loopback). **Security.** The gate is
the enforcement point for SECURITY_SCOPE §4 (receive-first, confirmation, no loops, rate,
logging); it is not user-adjustable. **Physical HIL (deferred to V1).** LED current
through the NPN driver; carrier frequency/duty and frame timing on a logic analyser for
every protocol; the self-test with a real LED facing a real receiver; own-echo while
transmitting.

---

## STARK-0305 — IR app: live receive view + save to SD

**Goal.** The IR app receives continuously while open, shows each capture (protocol,
address, command, raw timings) and saves the selected one to the card.

**Layer.** L5 app; composition root (registry).

**Files.** `apps/app_ir/{app_ir.c,ir_view.{c,h},ir_files.{c,h},CMakeLists.txt}` (new),
`main/app_registry.{c,h}`, `components/stark_ir/ir_names.{c,h}` (pure: next free
`ir_NNNN.ir` name), `test/host/{test_ui_ir.c,test_ir_names.c,port/ui_port_ir.{c,h},CMakeLists.txt}`,
`test/emu/storage/v03-ir-app.toml`, existing scenarios' key paths and registry lines,
ARCHITECTURE §6.7 (launcher categories), TESTING §4.

**Deps.** STARK-0304.

**Notes.**
* App id `ir`, title `IR`, category `Lab` (new, last). On start RX goes on; on stop it
  goes off (receive-first; nothing keeps receiving after the app).
* **Receive view:** the last 6 captures, newest first: `NEC 00/12`, `RC5 05/35 t1`,
  `RAW 67`, with a detail row for the selected one (carrier, duration count, the first
  timings); `STARK_SYS_IR`/`RX` drains `stark_ir_take()`. Items `Save` and `Browse`
  (STARK-0306). Logs `ir: view <proto> …` per new capture shown.
* **Save:** writes the selected capture with `ir_raw_format` to
  `captures/ir_NNNN.ir` (next free number, `ir_names.c`) via `WRITE_ATOMIC` on the app
  worker; `irapp: saved ir_0001.ir` / `irapp: save failed: <err>`; no card →
  `irapp: save refused: no card`.
* Launcher: Lab header row 13, IR row 14. Scenarios that wrap UP from About to Storage
  gain one UP; the V0.1 soak and `v01-hello` follow (as at STARK-0202/0205).

**Host tests.** `test_ir_names.c`: next name from a directory listing (gaps, 9999,
non-matching names). `test_ui_ir.c` on the host UI port with a fake `stark_ir`: captures
of each protocol render as expected (goldens inspected), newest first, detail row, save
refused without a card. 100 % lines of `ir_names.c`.

**Emulator.** `v03-ir-app.toml` (storage image): opening the IR app turns RX on
(`ir: rx on`) and leaving it turns RX off (`ir: rx off`); the empty view logs nothing;
`Save` with nothing captured is refused (`irapp: save refused: nothing captured`); the
launcher reaches IR on row 14. Capturing and saving a real frame needs a transmitter —
in the emulator that is the app's own replay through the loopback, covered by STARK-0306.

**Fault injection.** Host: save with the card full (`NO_SPACE`), removed mid-save
(`IO`), name space exhausted.

**AC.**
1. RX is on exactly while the IR app runs (scenario).
2. Goldens inspected; captures of every protocol rendered; save errors surfaced.
3. `ir_names.c` 100 %; app files ≤ 150 lines each.
4. Earlier scenarios pass with updated key paths only.

**As built.** The IR app is registered before Storage and Settings, so the **Lab**
category sits ahead of Device: rows Lab header 10, IR 11, Device header 12, Settings 13,
Storage 14. Storage stays the last row, so the storage scenarios' UP-wrap paths are
unchanged; only `sel=` numbers, `v01-hello` (four UPs), the V0.1 soak (four DOWNs after
Hello) and `v02-no-card` (now visits IR too) move. Rows: `Save last`, `Browse saved`,
then six fixed capture rows (blank and disabled until filled — the menu model counts
rows once); OK on a capture row saves that capture. The save runs on the app worker.

* **Static RAM is 5 984 B, not ≤ 4 kB** (measured at STARK-0307 with `nm`). The
  limit above assumed compact summaries plus one full signal, but the goal and notes
  have the *selected* capture saved, so all six keep their full timings (`s_caps`,
  3 192 B); the `.ir` text and the signal handed to the worker add 2 332 B (shared with
  Browse from STARK-0306); labels, values, rows and the menu 460 B. Boot heap stays far
  above the 200 kB gate.

**Out of scope.** Editing captures, renaming files, live waveform plots, protocol
"learning" across frames.

**Resource limits.** App static RAM ≤ 4 kB (6 compact capture summaries + one full
`ir_signal_t` for save); saves run on the worker.

**CI.** Host tests, scenario. **Security.** Receive-only screen; files go only to
`captures/` through the validated helpers. **Physical HIL (deferred to V1).** Capturing
our own remotes through a real receiver.

---

## STARK-0306 — IR app: browse and replay saved signals (own devices only)

**Goal.** Saved signals are listed, inspected and transmitted after a confirmation that
names what will be sent; the replay is received back through the loopback and can be
saved again.

**Layer.** L5 app.

**Files.** `apps/app_ir/{ir_browse.{c,h},app_ir.c,ir_files.c}`, `test/host/{test_ui_ir.c}`,
`test/emu/storage_image/seed/stark/captures/*.ir` (new, spec-derived, documented),
`test/emu/storage_image/CMakeLists.txt` (seed the FAT partition at build time with
ESP-IDF's FAT image generator), `scripts/check_emu_image.py` (allows the seed),
`test/emu/storage/v03-replay.toml`, docs/VALIDATION.md §3.6.

**Deps.** STARK-0305.

**Notes.**
* **Browse:** lists `captures/*.ir` (newest number first, at most 64 shown), each parsed
  with `ir_raw_parse` on the worker; unreadable files show `(invalid)` and cannot be
  sent. Detail screen: protocol, address, command, carrier, duration count, total time.
* **Replay:** `Send` opens `stark_ui_dialog_confirm("Transmit IR?", "<proto> <addr>/<cmd>
  <carrier> Hz, <ms> ms — own devices only")`; OK → `stark_ir_transmit(signal, 0)`;
  `irapp: sent <file>` on `TX_DONE`, `irapp: send failed: <err>` otherwise; a `BUSY`
  from the interval rule shows "Wait a moment". No repeat key, no auto-send, no list
  send.
* **Seeds (storage test image only):** one file per protocol variant plus a RAW-only
  signal that matches no protocol (`ir_9001.ir` … `ir_9008.ir`), generated by
  `gen_ir_vectors.py`, header comment "spec-derived lab vectors, not recorded".
* Because the IR app keeps RX on, a replay is received back through the loopback and
  appears in the receive view — so `Save` stores it as a new file.

**Host tests.** `test_ui_ir.c`: browse list and detail goldens, invalid file row, the
confirm dialog text names protocol/payload/carrier/duration, cancel sends nothing, BUSY
message.

**Emulator.** `storage/v03-replay.toml` (storage image, `rmt_loopback`): IR → Browse →
`ir_9001.ir` (NEC) → Send → `dialog: open "Transmit IR?"` → OK → `ir: tx NEC …` →
`ir: rx NEC addr=… cmd=…` (same values) → `irapp: sent ir_9001.ir` → back → Save →
`irapp: saved ir_0001.ir` → Browse shows it first → Send it → received again with the
same values. Then the RAW seed: sent and `ir: rx RAW n=<same count>`.

**Fault injection.** A corrupted seed (`ir_9099.ir`, malformed) shows `(invalid)` and
cannot be sent; card removed while browsing → list empties, no panic; a second Send
inside the interval → "Wait a moment".

**AC.**
1. `v03-replay.toml` passes: capture → save → browse → replay → captured again through
   the loopback, and RAW replay captured back (ROADMAP V0.3 exits 2 and 3, software half).
2. No transmission without the confirmation dialog (log order checked).
3. Invalid files cannot be sent; goldens inspected.
4. `check_emu_image.py` still proves the storage image differs only in the medium (and
   now its seeded partition content).

**As built.**
* **Files.** The app keeps every file at 150 lines or fewer (the app-size rule), and is
  split as follows. `app_ir.c` holds the screen, mode switch and lifecycle; `ir_view.c`
  the receive view (STARK-0305's capture list, moved out); `ir_browse.c` the listing and
  loading; `ir_send.c` the confirmation and transmission; `ir_save.c` card I/O (save and
  load). All declarations are in the app's private `irapp.h`, with no per-file headers.
  The browse order ("saved captures first, newest first, then the rest by name") is pure,
  so it moved into `stark_ir`'s `ir_names_compare()` with host tests. `ir_tx_guard.h` became a public
  header of `stark_ir` so the confirm dialog shows the plan the driver will enforce;
  `stark_ir_transmit()` re-checks regardless.
* **Seeds** are `lab_nec.ir … lab_sirc20.ir`, `lab_raw.ir` (13 durations) and the
  malformed `lab_bad.ir`, not `ir_9001…ir_9099`: `ir_NNNN` names feed the save counter, so
  seeds named that way would make the first user save `ir_9100.ir`. Browse lists saved
  `ir_NNNN.ir` captures first (newest first), other `*.ir` after them by name.
  `check_emu_image.py` needed no change — the seed is partition content, not a code
  difference, and the check still passes.
* **No separate detail screen.** Each list row shows the decoded payload
  (`NEC 00/12`, `RAW 13`, `(invalid)`); OK opens the confirm dialog, which is the detail
  view: `"NEC 00/12, 38000 Hz, 67 pulses, 68 ms. Own devices only."` The same text is
  logged (`irapp: confirm <file>: …`) before the dialog opens, so the proposed
  transmission is auditable.
* **At most 16 files** are listed (`IRAPP_BROWSE_MAX`), each with its 24-byte name and
  description. Browse and send add 1 014 B of static RAM (list 784 B, menu rows 192 B,
  the sent file's name 24 B), within the 1 kB the 64 × 16 B budget allowed, because they
  reuse the save path's buffers instead of
  their own: one `irapp_work` (parsed signal + `.ir` text, 2 332 B) serves whichever worker
  runs, and Save is refused (`save refused: busy`) while a list or load holds it. Without
  the sharing the app grew by 2.3 kB more (measured, `nm`).
* BACK on the list returns to the receive view. Re-initialising the one menu for the
  other mode wiped the `on_exit` hook the app manager places on the app screen — BACK
  then popped the IR app without stopping it, leaving RX on. The emulator scenario caught
  it; the hook is carried across, and both the host test and `v03-replay` now assert
  `app: stop ir` after a browse round trip.
* The host UI port gained two opt-in seams (both off by default, so other UI tests are
  unchanged): an inline worker and an in-memory `captures/` directory.

**Out of scope.** Deleting/renaming files, sending lists, scheduled or repeated sends,
editing timings, importing other formats.

**Resource limits.** Browse keeps names only (≤ 64 × 16 B); one parsed signal at a time.

**CI.** Host tests, one storage-image scenario, seeded partition. **Security.** Every
send is confirmed, rate-limited and logged; the dialog says "own devices only"
(SECURITY_SCOPE §2). **Physical HIL (deferred to V1).** Replay of a captured own-remote
signal through the LED with the own device responding; raw replay of an unsupported
own device.

---

## STARK-0307 — V0.3 exit scenarios, soak, measurements, V1 IR bring-up checklist

**Goal.** Every V0.3 exit criterion's software half is demonstrated in CI and recorded;
every physical half is written down as a V1 checklist, unclaimed.

**Layer.** Tests, CI, docs.

**Files.** `test/emu/storage/v03-protocols.toml`, `test/emu/storage/v03-capture-replay.toml`,
`test/emu/soak/v03-soak.toml`, `.github/workflows/ci.yml` (soak job), `docs/bringup/v1-ir.md`
(new), `docs/measurements.md`, `docs/VALIDATION.md` §3.6, `README.md`, ROADMAP (status),
TESTING §4/§5.

**Deps.** STARK-0306.

**Notes.**
* `storage/v03-protocols.toml`: every seeded protocol file replayed and received back
  with identical fields (exit 1, software half — the loopback half).
* `storage/v03-capture-replay.toml`: the exit 2/3 flow end to end, incl. the RAW signal.
* `soak/v03-soak.toml` (storage image, `rmt_loopback`): 60 s — IR app open with RX on,
  ten replays across protocols (respecting the interval), saves, browse, App Test
  self-test once, V0.2 activity (a write test, settings), idle at the root; `drops=0`,
  heap delta ≤ 1 kB.
* `docs/bringup/v1-ir.md`: the physical checklist from ROADMAP V1 exit 9 with expected
  values and blank result columns (carrier per protocol, duty, LED current, receiver
  output, ≥ 20 recorded vectors per protocol, own-device response, range/angle/ambient,
  echo, GPIO 47/48).
* `docs/measurements.md`: V0.3 rows (heap at boot, IR static RAM, flash, task stack HWMs,
  soak heap delta, codec coverage) and a V0.3 exit table with software evidence and
  **physical: deferred to V1**; V1 hardware table gains the IR rows.
* README status → "V0.3 complete (software/protocol-verified; optical IR at V1)".

**AC.**
1. Every V0.3 exit criterion's software half met with evidence; every physical half
   listed, none claimed; `docs/bringup/v1-ir.md` exists with blank results.
2. All V0.3 scenarios and the three soaks pass in CI; `drops=0`.
3. No simulator names in production code; no scenario asserts a wall-clock value.
4. No document describes the loopback as optical evidence (grep for "optical" reviewed).

**As built.**
* `storage/v03-protocols.toml` replays the eight seeded files (seven protocol variants
  and the RAW signal); each `ir: rx` carries the sent fields. `forbid_between` keeps any
  `ir: tx` from appearing before the first confirmation.
* `storage/v03-capture-replay.toml` has no remote to capture from, so a seeded RC6 replay
  stands in for one: its capture is saved (`ir_0001.ir`), listed first, parsed back
  (the logged confirm text names the same fields), replayed and captured again. RAW goes
  through the same steps as `ir_0002.ir`, with the same 13 durations.
* `soak/v03-soak.toml` passes with root heap Δ 44 B. The CI soak job gained one step.
* Stack headroom was measured the way STARK-0206 did it: a GDB fill-pattern dump after
  every protocol was sent and received, saves included. The IR task leaves 1 152 of
  3 072 B untouched and the app worker 2 356 of 4 096 B.
* **Static RAM corrections, recorded where they belong:** STARK-0305's app holds
  5 984 B, not ≤ 4 kB, and STARK-0306's browse and send add 1 014 B after sharing the worker
  buffer. See those tasks' "As built" notes and docs/measurements.md.
* **AC3 correction:** the simulator-name grep was not empty after STARK-0303/0304. Two
  comments named the loopback; they were reworded in STARK-0304 (PR akin941/Stark-One#46),
  and the grep is now empty.
* `docs/bringup/v1-ir.md` lists 17 checks with every result blank. Check 12, the self-test
  with the LED facing the board's own receiver, would be the first optical end-to-end
  evidence.

**Out of scope.** Hardware work; V0.4.

**CI.** The soak job runs the V0.3 soak too. **Security.** None new. **Physical HIL
(deferred to V1).** `docs/bringup/v1-ir.md` in full.

---

# V0.4 — NFC lab

**Scope source:** [ROADMAP.md](ROADMAP.md) "V0.4". Nothing from V0.5+ is pulled forward
(no module discovery, no capability bits, no `caps_required` — ARCHITECTURE §6.9). Tags:
ISO 14443A at 106 kbit/s through a PN532 over I²C. NDEF read and write only on NFC
Forum Type 2 tags (NTAG213/215/216, MIFARE Ultralight family). MIFARE Classic and
ISO-DEP tags are identified only, from ATQA/SAK/UID. No SPI fallback, no ISO 14443B,
FeliCa or ISO 15693. No key recovery, key dictionaries, UID writing, cloning, emulation
or dump restore (SECURITY_SCOPE §3, ADR-0020 §5).

**Completion levels (ADR-0020, owner decision 2026-10-25).** *V0.4 complete* means NFC
**software / protocol verified**. It never means a real tag was read or written. Every
task lists its software evidence and its **physical HIL evidence (deferred to V1)**,
collected in ROADMAP V1 exit 10, the V1 hardware table and `docs/bringup/v1-nfc.md`.

**Validation layers** (each task uses the narrowest one that proves its claim):

* **Host (Tier 1).** The pure NFC core: NDEF, the PN532 frame codec, the PN532 protocol
  driver, Type 2 operations, tag identification, the poll state machine, the read and
  write flows, and the dump format. Tests use committed **spec-derived vectors**
  (`test/host/vectors/nfc_*.h`, generated by `scripts/gen_nfc_vectors.py` from UM0701-02,
  the NFC Forum Type 2 Tag and NDEF/RTD specifications and the NTAG21x data sheet;
  ADR-0020 §4).
* **Host, fake PN532.** The production driver and read/write flows run against
  `test/fake/fake_pn532.c`, which answers I²C transactions the way the chip does,
  holds a simulated tag's memory, and injects faults (ADR-0020 §3).
* **Host UI port (Tier 4B).** The NFC app's screens, inspected goldens, with a fake
  `stark_nfc`.
* **Emulator, production image (Tier 3).** Boot on an **empty** I²C bus: an address
  NACK, `nfc: no module`, the app showing it and polling nothing. No PN532 is in this
  path.
* **Emulator, test image.** The storage test image also substitutes
  `stark_nfc_transport` with one built on the fake (ADR-0020 §3). GDB pokes choose the
  tag (`emu_nfc_tag`) and inject faults (`emu_nfc_fault`). The production driver, NFC
  task, app, UI and storage run unchanged. This is integration evidence, never RF
  evidence.

**Hardware.** None. `I2C_SDA` = GPIO 1 and `I2C_SCL` = GPIO 2 are already in
`stark_board` (HARDWARE.md §2.2). The PN532 answers at 7-bit address 0x24.

**Exit-criteria map** (ROADMAP V0.4; each row's V1 half is ROADMAP V1 exit 10):

| Exit criterion | V0.4 software evidence | Proven by |
| --- | --- | --- |
| 1. UID and technology of own tags, ≥ 20/20 reads | ≥ 20 tag vectors identified through the production driver and the fake; 20/20 consecutive reads with no stale state, host and emulator test image | STARK-0402, STARK-0403 (host), STARK-0405 (`storage/v04-reads.toml`) |
| 2. Write and read back an NDEF URI record | URI message written to the fake's NTAG memory, read back byte-identical and parsed; refusals for read-only, too small and wrong tag | STARK-0401, STARK-0403, STARK-0404, STARK-0405 (`storage/v04-write-readback.toml`) |
| 3. Module absence detected, app disables itself | empty bus on the production image; absent, silent, NACKing and corrupt modules and recovery on the host | STARK-0402, STARK-0404 (`v04-nfc-absent.toml`) |

**System event id** (ARCHITECTURE §6.3): 5 `STARK_SYS_NFC` (`arg` = `STARK_NFC_EVT_TAG`
1, a tag was read; `STARK_NFC_EVT_LEFT` 2; `STARK_NFC_EVT_MODULE` 3, the module state
changed; `STARK_NFC_EVT_WRITE_DONE` 4; `STARK_NFC_EVT_WRITE_FAILED` 5;
`STARK_NFC_EVT_DUMP_DONE` 6; `STARK_NFC_EVT_DUMP_FAILED` 7).

**Launcher.** The NFC app joins **Lab**. The launcher sorts by title within a category,
so the rows are Lab header 10, IR 11, NFC 12, Device header 13, Settings 14, Storage 15.
(Corrected at STARK-0404: the plan assumed registration order placed NFC before IR.
Scenarios that walk UP from About to IR gain one press.)

**Common definitions** (`components/stark_nfc/include/nfc_types.h`, pure, used by every
task):

```c
#define NFC_UID_MAX       10   /* ISO 14443A: 4, 7 or 10 bytes */
#define NFC_T2_PAGE_BYTES 4
#define NFC_T2_MAX_PAGES  231  /* NTAG216: 0..230 */
#define NFC_NDEF_MAX      872  /* the largest Type 2 data area we support: NTAG216, CC size 0x6D x 8 */
typedef enum {
    NFC_TECH_UNKNOWN = 0, NFC_TECH_NTAG213, NFC_TECH_NTAG215, NFC_TECH_NTAG216,
    NFC_TECH_ULTRALIGHT, NFC_TECH_TYPE2,      /* other Type 2 */
    NFC_TECH_CLASSIC_MINI, NFC_TECH_CLASSIC_1K, NFC_TECH_CLASSIC_4K,
    NFC_TECH_ISO_DEP, NFC_TECH_COUNT
} nfc_tech_t;
typedef struct {
    uint8_t uid[NFC_UID_MAX];
    uint8_t uid_len;
    uint16_t atqa;            /* SENS_RES, as sent (MSB first) */
    uint8_t sak;              /* SEL_RES */
    nfc_tech_t tech;
    uint16_t pages;           /* Type 2: total pages; 0 otherwise */
} nfc_tag_t;
```

---

## STARK-0401 — NDEF parse/serialise core + host tests

**Goal.** NDEF messages are decoded and encoded exactly as the NFC Forum specifies.
Malformed input is rejected, unsupported record types pass through safely, and nothing
reads past its buffer.

**Layer.** L2 pure core in `stark_nfc` (component created here; no ESP-IDF code yet).

**Files.** `components/stark_nfc/{ndef.c,include/ndef.h,include/nfc_types.h,CMakeLists.txt}`,
`scripts/gen_nfc_vectors.py` (new), `scripts/test_gen_nfc_vectors.py`,
`test/host/vectors/nfc_ndef_vectors.h` (generated), `test/host/test_ndef.c`,
`test/host/CMakeLists.txt`, `scripts/check_layers.py` (`stark_nfc` at L3, its pure files
checked as L2 like `stark_ir`), `.github/workflows/ci.yml` (lint:
`gen_nfc_vectors.py --check`), `docs/nfc-format.md` (new: the NDEF subset).

**Deps.** None in V0.4 (V0.3 complete).

**API.**

```c
#define NDEF_MAX_RECORDS 8
typedef enum { NDEF_TNF_EMPTY = 0, NDEF_TNF_WELL_KNOWN, NDEF_TNF_MIME, NDEF_TNF_URI,
               NDEF_TNF_EXTERNAL, NDEF_TNF_UNKNOWN, NDEF_TNF_UNCHANGED } ndef_tnf_t;
typedef struct {                /* views into the caller's message buffer */
    ndef_tnf_t tnf;
    const uint8_t *type; uint8_t type_len;
    const uint8_t *id; uint8_t id_len;
    const uint8_t *payload; uint32_t payload_len;
} ndef_record_t;
typedef struct { ndef_record_t rec[NDEF_MAX_RECORDS]; uint8_t count; } ndef_message_t;

stark_err_t ndef_parse(const uint8_t *buf, size_t len, ndef_message_t *out);
size_t ndef_encode(const ndef_record_t *recs, size_t n, uint8_t *out, size_t cap); /* 0: error */
/* RTD URI ("U"): prefix codes 0x00-0x23 */
stark_err_t ndef_uri_get(const ndef_record_t *r, char *out, size_t cap);
stark_err_t ndef_uri_make(const char *uri, uint8_t *payload, size_t cap, ndef_record_t *out);
/* RTD Text ("T"): UTF-8 only */
stark_err_t ndef_text_get(const ndef_record_t *r, char *lang, size_t lcap, char *text, size_t tcap);
stark_err_t ndef_text_make(const char *lang, const char *text, uint8_t *payload, size_t cap,
                           ndef_record_t *out);
/* "URI https://...", "Text en: ...", "MIME text/plain 12 B", "External a.b:c 3 B", "Empty",
 * "Unknown 4 B"; truncated to cap with "..." */
void ndef_describe(const ndef_record_t *r, char *out, size_t cap);
```

**Notes (the rules).**
* Header byte: MB, ME, CF, SR, IL, TNF. The first record has MB set, the last has ME
  set, and nothing follows ME. SR records have a 1-byte payload length; otherwise it is
  4 bytes and must be ≤ `NFC_NDEF_MAX`. IL adds an ID length and ID.
* TNF Empty requires type, ID and payload lengths of 0. TNF Unknown and Unchanged
  require a type length of 0. TNF 7 is reserved and rejected. CF (chunked records) and
  TNF Unchanged are `STARK_ERR_NOT_SUPPORTED`: rejected safely, never half-parsed.
* More than `NDEF_MAX_RECORDS` records is `STARK_ERR_NO_SPACE`. Any length that points
  past `len` is `STARK_ERR_INVALID_ARG`.
* MIME, External, Smart Poster (`Sp`) and other well-known types parse as generic
  records and are described but not interpreted (no nested parsing).
* URI prefix codes above 0x23 are invalid. Text records with the UTF-16 bit set give
  `STARK_ERR_NOT_SUPPORTED`. A language code must be 1–63 bytes.
* `ndef_encode` sets MB/ME and chooses SR whenever payload ≤ 255. It is the exact
  inverse of `ndef_parse` for every supported record.
* No allocation. Every output is bounded by its `cap`, and strings are NUL-terminated.

**Host tests.** `test_ndef.c` over generated vectors (an independent Python encoder in
`gen_nfc_vectors.py`):
* every URI prefix code;
* Text in English and Turkish UTF-8;
* 1-, 2- and 3-record messages mixing URI, Text, MIME and External;
* an empty record;
* boundary payloads of 255 (SR) and 256 (long) bytes;
* a long record of 800 bytes;
* the maximum record count, and one more.

Malformed vectors cover:
* missing MB, missing ME, bytes after ME;
* payload, type and ID lengths that overflow;
* truncation at every byte of a 3-record message;
* CF set, TNF 7, TNF Empty with lengths;
* UTF-16 text, prefix 0x24, an empty or oversized language code.

Also: encode → parse → encode is byte-identical for every valid vector; 10 000 seeded
random mutations of valid messages parse or fail cleanly under ASan/UBSan; and
`ndef_describe` truncates without overrunning.

**Fake-PN532 tests.** None (pure format).

**Emulator.** None.

**Fault injection.** Truncation at every offset, oversized lengths, and fuzzing (above).

**AC.**
1. Every valid vector parses to the expected fields and re-encodes byte-identically;
   every malformed vector is rejected with the documented error.
2. Fuzzing is clean under ASan/UBSan; no read past `len` (sanitizer-proven).
3. `ndef.c` has 100 % line coverage; `docs/nfc-format.md` documents the subset.
4. `gen_nfc_vectors.py --check` runs in CI lint.

**As built.**
* **Vectors.** 73 NDEF vectors (52 valid, 21 malformed) and 24 URI/Text vectors from
  `gen_nfc_vectors.py`'s own encoder. The valid ones cover every URI prefix code,
  English and Turkish text, 2- and 3-record messages, IDs, MIME, External, Absolute
  URI, Unknown, an opaque Smart Poster, payloads of 255, 256, 800 and 872 bytes, and
  eight records. Two non-canonical but valid encodings (a long form for a short
  payload, IL with an empty ID) parse correctly and are excluded from the
  byte-identical re-encode check.
* **Other checks:** truncation at every byte of each 3-record message, and 10 000
  seeded mutations. `ndef.c` has 100 % line coverage (257/257).
* **Truncation marker.** Descriptions end with ASCII `...`, not `…`, so every font
  renders them. The cut backs off to a UTF-8 character boundary.
* **Build.** The component builds under the firmware's warning flags. Nothing links it
  until STARK-0402.

**Resource limits.** `ndef.c` ≤ 4 kB flash; no allocation; `ndef_message_t` ≤ 200 B.

**Out of scope.** Chunked records, nested Smart Poster parsing, UTF-16 text, signature
records, Handover/Wi-Fi/vCard interpretation.

**CI.** Host suite, lint regeneration check. **Security.** The parser reads data from
tags, so it is strict, bounded and fuzzed. **Physical HIL (deferred to V1).** NDEF
messages written by a phone to our own tag decode the same on the device.

---

## STARK-0402 — PN532 driver over I²C: framing, transport, module detection

**Goal.** The production firmware talks to a PN532 the way UM0701-02 specifies:
- framed commands, ACK/NACK, checksummed responses and the I²C ready byte;
- bounded timeouts and retries;
- detection of a missing, silent or unexpected module.

Every path is exercised against the fake PN532.

**Layer.** L2 pure cores (`pn532_frame.c`, `pn532.c`) in `stark_nfc`; L1 port
`stark_nfc_transport` (new); L3 `stark_nfc.c` (init and module detection only).

**Files.**
- `components/stark_nfc/{pn532_frame.{c,h},pn532.{c,h},stark_nfc.c,include/stark_nfc.h,CMakeLists.txt}`
- `components/stark_nfc_transport/{include/stark_nfc_transport.h,nfc_transport_i2c.c,CMakeLists.txt}` (new)
- `components/stark_board/{include/stark_board.h,board_devkitc1.c}` (create the I²C master bus at init, `stark_board_i2c_bus()`)
- `main/main.c` (`stark_nfc_init()` after `stark_ir_init()`), `main/Kconfig.stark` (I²C clock, timeouts, task)
- `test/fake/{fake_pn532.c,fake_pn532.h}` (new)
- `scripts/gen_nfc_vectors.py` (PN532 frames), `test/host/vectors/nfc_pn532_vectors.h`
- `test/host/{test_pn532_frame.c,test_pn532.c,CMakeLists.txt}`
- `test/emu/storage_image/components/stark_nfc_transport/{nfc_transport_fake.c,CMakeLists.txt}` (new)
- `scripts/check_emu_image.py` (+ test: two allowed substitutions)
- `scripts/test_emu.py` (POKE_VARS += `emu_nfc_tag`, `emu_nfc_fault`)
- `scripts/check_layers.py` (`stark_nfc_transport` at L1)
- `test/emu/v04-nfc-boot.toml`, `test/emu/storage/v04-nfc-module.toml`
- ARCHITECTURE §6.3, §6.9e, §7; VALIDATION §3.7

**Deps.** STARK-0401.

**API.**

```c
/* stark_nfc_transport.h — L1, the only code that touches the bus */
stark_err_t stark_nfc_transport_open(void);   /* device 0x24 on stark_board_i2c_bus() */
void        stark_nfc_transport_close(void);
stark_err_t stark_nfc_transport_write(const uint8_t *buf, size_t len, uint32_t timeout_ms);
stark_err_t stark_nfc_transport_read(uint8_t *buf, size_t len, uint32_t timeout_ms);
/* errors: address NACK -> STARK_ERR_NOT_FOUND, bus timeout -> STARK_ERR_TIMEOUT, other -> STARK_ERR_IO;
 * STARK_ERR_NOT_SUPPORTED when the board has no I2C pins */

/* pn532_frame.h — pure */
#define PN532_DATA_MAX 254      /* TFI + PD of a normal information frame */
size_t pn532_frame_build(uint8_t cmd, const uint8_t *params, size_t n, uint8_t *out, size_t cap);
typedef enum { PN532_RX_ACK, PN532_RX_NACK, PN532_RX_DATA, PN532_RX_APP_ERROR } pn532_rx_t;
stark_err_t pn532_frame_parse(const uint8_t *buf, size_t len, pn532_rx_t *kind,
                              const uint8_t **data, size_t *dlen);
extern const uint8_t PN532_ACK[6], PN532_NACK[6];

/* pn532.h — pure protocol driver over an injected transport */
typedef struct {
    stark_err_t (*write)(void *ctx, const uint8_t *buf, size_t len);
    stark_err_t (*read)(void *ctx, uint8_t *buf, size_t len); /* one read: status byte first */
    uint32_t (*now_ms)(void *ctx);
    void (*delay_ms)(void *ctx, uint32_t ms);
    void *ctx;
} pn532_io_t;
typedef struct { uint32_t retries, naks_sent, checksum_errors, timeouts, bus_errors; } pn532_stats_t;
typedef struct { pn532_io_t io; pn532_stats_t stats; uint8_t buf[PN532_DATA_MAX + 9]; } pn532_t;

void        pn532_bind(pn532_t *d, const pn532_io_t *io);
stark_err_t pn532_firmware(pn532_t *d, uint8_t *ic, uint8_t *ver, uint8_t *rev);
stark_err_t pn532_sam_normal(pn532_t *d);               /* SAMConfiguration 01 14 01 */
stark_err_t pn532_field(pn532_t *d, bool on);           /* RFConfiguration item 1 */
stark_err_t pn532_passive_retries(pn532_t *d, uint8_t n); /* RFConfiguration item 5 */
stark_err_t pn532_command(pn532_t *d, uint8_t cmd, const uint8_t *params, size_t n,
                          uint8_t *resp, size_t cap, size_t *got, uint32_t timeout_ms);

/* stark_nfc.h — this task: init and module state only */
typedef enum { STARK_NFC_NOT_FITTED, STARK_NFC_ABSENT, STARK_NFC_READY, STARK_NFC_LOST } stark_nfc_module_t;
stark_err_t        stark_nfc_init(void);   /* opens the transport, detects the module, field off */
stark_nfc_module_t stark_nfc_module(void);
```

**Protocol (UM0701-02 §6.2, §6.3.4).**
* Host frame: `00 00 FF LEN LCS D4 CMD PD… DCS 00`, where `LEN + LCS ≡ 0` and the sum
  of TFI, CMD, PD and DCS ≡ 0 (mod 256).
* I²C read: the first byte is the status byte; bit 0 set means the chip is ready and
  the frame follows in the same read.
* A transaction runs: write the frame, poll the ready byte for up to `ack_timeout`,
  read the ACK `00 00 FF 00 FF 00`, poll ready for up to the command's timeout, then
  read status plus a frame of up to `PN532_DATA_MAX + 7` bytes. The response must have
  TFI `D5` and code `CMD + 1`.
* Failures:
  - A NACK or bad ACK repeats the command, up to `STARK_NFC_RETRIES` (2).
  - A response with a bad LCS or DCS makes the host send `PN532_NACK`, asking for the
    response again, up to 2 times; then `STARK_ERR_IO`.
  - The application-error frame `00 00 FF 01 FF 7F 81 00` gives `STARK_ERR_IO`.
  - Extended frames (`FF FF`) give `STARK_ERR_NOT_SUPPORTED`.
  - A wrong TFI or response code gives `STARK_ERR_IO`.
  - A chip that never becomes ready gives `STARK_ERR_TIMEOUT`.
* Every failure updates `pn532_stats_t`.
* Detection: `GetFirmwareVersion` (IC must be `0x32`), then `SAMConfiguration` normal
  mode, `RFConfiguration` passive retries = 1 (so a poll returns at once with no tag),
  field off. Results:
  - Logs `nfc: pn532 fw <ver>.<rev>`.
  - An address NACK, or a timeout after retries, logs `nfc: no module (<err>)` (state
    ABSENT).
  - Another IC logs `nfc: unexpected chip 0x<ic>` (ABSENT).
  - No I²C pins logs `nfc: not fitted`.

**Fake PN532** (`test/fake/fake_pn532.h`, pure C, also linked by the test image):

```c
typedef struct {                      /* a simulated tag, spec-derived */
    uint8_t uid[10]; uint8_t uid_len; uint16_t atqa; uint8_t sak;
    bool type2; uint8_t version[8];   /* GET_VERSION reply, Type 2 only */
    uint16_t pages; uint8_t mem[NFC_T2_MAX_PAGES * 4];
    uint16_t ro_from;                 /* pages >= this ignore WRITE (lock emulation) */
} fake_tag_t;
typedef enum { FAKE_NONE, FAKE_NO_DEVICE, FAKE_BUS_ERROR, FAKE_NEVER_READY, FAKE_SEND_NACK,
               FAKE_BAD_ACK, FAKE_BAD_LCS, FAKE_BAD_DCS, FAKE_TRUNCATED, FAKE_WRONG_CODE,
               FAKE_APP_ERROR, FAKE_EXTENDED, FAKE_OTHER_IC } fake_fault_t;
void fake_pn532_reset(void);                                  /* power-on state */
void fake_pn532_fault(fake_fault_t f, int times);              /* -1: until cleared */
void fake_pn532_tag(const fake_tag_t *t);                      /* NULL: field empty */
void fake_pn532_vanish_after(unsigned exchanges);              /* tag leaves mid-transaction */
stark_err_t fake_pn532_write(const uint8_t *buf, size_t len);  /* transport-shaped */
stark_err_t fake_pn532_read(uint8_t *buf, size_t len);
const fake_pn532_stats_t *fake_pn532_stats(void);              /* frames seen, field on/off, NACKs */
```

The fake:
- validates every host frame (bad checksum → it stays silent, like the chip);
- tracks the ready state per transaction and honours a host NACK by resending;
- implements `GetFirmwareVersion` (IC 0x32, fw 1.6), `SAMConfiguration`,
  `RFConfiguration` items 1 and 5, `InListPassiveTarget` (1 target, 106 kbit/s A),
  `InDataExchange` and `InRelease`;
- for Type 2 tags, implements READ (0x30, 16 bytes with roll-over), WRITE (0xA2) and
  GET_VERSION (0x60);
- returns status 0x01 (target timeout) once the tag has vanished.

The test image's transport exposes `volatile uint8_t emu_nfc_tag, emu_nfc_fault`, which
select an entry from a fixed catalogue:

| `emu_nfc_tag` | Tag in the field |
| --- | --- |
| 0 | none |
| 1 | NTAG213 with an NDEF URI |
| 2 | blank NTAG215 |
| 3 | MIFARE Classic 1K |
| 4 | read-only NTAG213 |
| 5 | Ultralight |
| 6 | ISO-DEP |
| 7 | NTAG213 that vanishes mid-read |

**Host tests.**
- `test_pn532_frame.c`:
  - generated vectors: UM0701 frames for every command used, ACK/NACK/app-error;
  - each byte of a valid frame corrupted;
  - truncation at every offset, LEN/LCS mismatch, DCS errors, extended frame, empty input;
  - build → parse round trip for params of 0–254 bytes.
- `test_pn532.c` against the fake, one case per listed behaviour:
  - valid ACK and response;
  - PN532 NACK → retried then OK;
  - NACK every time → `STARK_ERR_IO` after 2 retries;
  - bad ACK;
  - bad LCS/DCS → host NACK → resent response accepted;
  - persistent checksum error → `IO`;
  - truncated response;
  - never ready → `TIMEOUT` with the configured timeout honoured;
  - I²C bus error;
  - address NACK → `NOT_FOUND`;
  - wrong response code;
  - app-error frame;
  - extended frame;
  - other IC;
  - re-detection after a fault clears (recovery);
  - 100 consecutive firmware queries with no stats drift.
- Fake time advances only through `delay_ms` (deterministic, no sleeps).

**Emulator.**
- `v04-nfc-boot.toml` (production image, empty bus): `nfc: no module (Not found)` after
  the I²C bus comes up, boot continues to `boot: ui_ready`, and every earlier scenario
  passes unchanged.
- `storage/v04-nfc-module.toml` (test image with the fake): `nfc: pn532 fw 1.6`.
  Detection runs at boot, before the harness's first breakpoint, so a fake-side absent
  module cannot be poked in time. The emulator's absence evidence is the production
  image's empty bus; the fake's absent, silent and corrupt modules are host-proven.

**Fault injection.** Every `fake_fault_t` on every command the driver issues (host),
counted in `pn532_stats_t`.

**AC.**
1. `pn532_frame.c` and `pn532.c` have 100 % line coverage; every fault listed above is
   tested against the fake with its documented error.
2. The production image boots on the empty emulated bus to `nfc: no module`, with no
   hang, panic or retry storm, and boot heap stays ≥ 200 kB.
3. `check_emu_image.py` passes: the test image differs only in `stark_storage_medium`
   and `stark_nfc_transport`. `grep -rIiE 'wokwi|qemu|esp_emu|esp-emu|loopback|fake_pn532|emu_nfc'
   components/ apps/ main/` is empty (comments describing host-test fakes are allowed,
   as elsewhere; no production code may reference the fake device or its switches).
4. I²C pins are named only in `stark_board`; layers check passes; ARCHITECTURE
   documents the transport, the driver and the event id.

**As built.**
* **Detection is pure.** The detection sequence is `pn532_detect()` in the pure driver,
  so its decisions (IC check, SAM, retries, field off, each step's failure) are
  host-tested; `stark_nfc.c` only logs the outcome. Boot calls it from
  `main/stark_main.c`, and the options live in `components/stark_nfc/Kconfig.stark`.
* **Response size.** A response is read with a length sized from the caller's `cap`.
  Over I²C a frame cut short therefore reads as zeros and fails its data checksum; it
  never looks short. A response longer than `cap` fails the same way, so there is no
  separate overflow path.
* **Fake.**
  - `FAKE_SILENT` (no ACK) was added for the missing-ACK path.
  - An armed fault also corrupts the resend a host NACK asks for, so persistent
    corruption is modelled.
  - Its frame code is independent of `pn532_frame.c`.
* **Emulator switches.** The test image's transport has `emu_nfc_fault` now;
  `emu_nfc_tag` arrives with the tag catalogue in STARK-0403. Detection runs before the
  harness's first breakpoint, so `v04-nfc-module` uses no pokes.
* **Board.** `stark_board_init()` creates the I²C master bus (`I2C_NUM_0`, internal
  pull-ups, glitch filter 7) and `stark_board_i2c_bus()` hands it out.
* **Measured.**
  - Boot heap −2 428 B (I²C driver, device, `pn532_t`); production boot heap 264 272 B.
  - `pn532_frame.c` 57/57 and `pn532.c` 126/126 lines; 36 frame vectors, two of them
    UM0701's own examples, asserted byte for byte in the generator.

**Resource limits.** pn532 cores ≤ 6 kB flash, `pn532_t` ≤ 300 B; the transport ≤ 2 kB
flash plus the ESP-IDF I²C driver; boot heap drop ≤ 4 kB.

**Out of scope.** SPI and UART PN532 transports, the IRQ and RSTO pins (polling only),
low-power modes, ISO 14443B/FeliCa, `TgInitAsTarget` (emulation), firmware updates.

**CI.** Host suite, both images, harness tests. **Security.** No command beyond those
listed is built; the API exposes no raw-command passthrough to apps. **Physical HIL
(deferred to V1).** PN532 at 0x24 answering on GPIO 1/2 with the board's pull-ups;
I²C waveform on a logic analyser; detection and initialisation time; module unplugged
at boot.

---

## STARK-0403 — Tag detection, identification and Type 2 read (state machine + NFC task)

**Goal.** While an app asks for it, the NFC task polls for a tag, identifies it, reads
a Type 2 tag's capability container and NDEF message, and reports arrival, removal and
module loss through events. The decisions are made by pure, host-tested code.

**Layer.** L2 pure cores (`nfc_ident.c`, `nfc_type2.c`, `nfc_reader.c`, `nfc_poll.c`)
and the L3 NFC task in `stark_nfc.c`.

**Files.**
- `components/stark_nfc/{nfc_ident.{c,h},nfc_type2.{c,h},nfc_reader.{c,h},nfc_poll.{c,h},stark_nfc.c,include/stark_nfc.h}`
- `main/Kconfig.stark` (poll period, task)
- `scripts/gen_nfc_vectors.py` (tag catalogue), `test/host/vectors/nfc_tag_vectors.h`
- `test/host/{test_nfc_ident.c,test_nfc_type2.c,test_nfc_reader.c,test_nfc_poll.c}`
- ARCHITECTURE §6.9e

**Deps.** STARK-0402.

**API (added to `stark_nfc.h`).**

```c
typedef struct {
    nfc_tag_t tag;
    stark_err_t read_err;        /* STARK_OK, or why the NDEF read stopped */
    bool ndef_present;           /* Type 2 with a valid CC and an NDEF TLV */
    bool writable;               /* CC access 0x00 */
    uint16_t ndef_capacity;      /* bytes the CC allows for the NDEF TLV value */
    uint16_t ndef_len;
    uint8_t ndef[NFC_NDEF_MAX];
} stark_nfc_read_t;
stark_err_t stark_nfc_start(void);   /* field on, polling every STARK_NFC_POLL_MS */
stark_err_t stark_nfc_stop(void);    /* field off, polling stops, tag forgotten */
stark_err_t stark_nfc_take(stark_nfc_read_t *out); /* the current tag's snapshot */
```

**Notes.**
* **Identification** (`nfc_ident.c`, NXP AN10833 and the NTAG21x data sheet):
  - SAK 0x00 is Type 2; GET_VERSION then tells NTAG213/215/216 apart by storage byte
    0x0F/0x11/0x13. Ultralight (EV1) has product type 0x03. No GET_VERSION reply means
    plain Ultralight or another Type 2.
  - SAK 0x09 is Classic Mini, 0x08 Classic 1K and 0x18 Classic 4K: identified only.
  - SAK bit 0x20 is ISO-DEP: identified only.
  - Anything else is UNKNOWN, shown with its raw ATQA/SAK.
* **Type 2** (`nfc_type2.c`, NFC Forum Type 2 Tag §2–§4):
  - READ returns 4 pages.
  - CC (page 3): `E1`, version major 1, size byte × 8 = data-area bytes, access 0x00
    read/write or 0x0F read-only. Any other value means "no NDEF" (not an error).
  - TLV walk over the data area: NULL 00, Lock Control 01 and Memory Control 02
    (skipped by their length), NDEF 03 (1-byte length, or FF + 2 bytes), Terminator FE,
    unknown types skipped by length. The walk stops at the data-area end.
  - An NDEF length beyond the data area is `STARK_ERR_INVALID_ARG`.
  - Read only as many pages as the TLV needs.
* **Read flow** (`nfc_reader.c`, pure, over `pn532_t`): `InListPassiveTarget` → ident
  (+ GET_VERSION for SAK 0x00) → for Type 2: CC, TLV, NDEF pages → `InRelease`. A target
  timeout mid-read (the tag left) ends the read with `read_err = STARK_ERR_NOT_FOUND`
  and keeps the identification; nothing from a previous tag survives into the snapshot.
* **Poll state machine** (`nfc_poll.c`, pure):
  - States: IDLE, PRESENT(uid), RECOVERING, ABSENT.
  - A tag with a new UID gives TAG (read it); the same UID while present gives nothing.
  - Two consecutive empty polls give LEFT, so a tag is not lost to one missed poll.
  - Three consecutive transport errors give MODULE (lost) → RECOVERING, which
    re-detects every `STARK_NFC_RECOVER_MS`; success gives MODULE (ready).
* **Task** (`stark_nfc`, prio 3, 4 kB, core 0): runs only between `start` and `stop`.
  The field is on only while polling (receive-first, ADR-0020 §5). Logs:
  - `nfc: field on` / `nfc: field off`;
  - `nfc: tag <tech> uid=<hex> atqa=<hex> sak=<hex>`;
  - `nfc: ndef <n> B` / `nfc: no ndef` / `nfc: read stopped: <err>`;
  - `nfc: tag left`;
  - `nfc: module lost` / `nfc: module back`.
  Each is published as `STARK_SYS_NFC`.

**Host tests.**
- `test_nfc_ident.c`: ≥ 20 generated tag vectors:
  - 4-byte UIDs (Classic) and 7-byte UIDs (NTAG);
  - NTAG213/215/216, Ultralight, Ultralight EV1, Classic Mini/1K/4K, ISO-DEP;
  - unknown SAKs.
- `test_nfc_type2.c`:
  - CC variants: valid, read-only, wrong magic, version 2, zero size;
  - TLV layouts: NDEF first, after Lock/Memory Control, after NULLs, long-form length,
    no terminator, unknown TLV, NDEF past the data area, empty NDEF TLV.
- `test_nfc_reader.c` (production reader + driver + fake):
  - every catalogue tag read and identified;
  - 20/20 consecutive reads of one tag, identical snapshots;
  - the tag vanishing after each possible exchange: identification kept, `read_err`,
    no stale NDEF;
  - a different tag after removal shows no residue of the first;
  - checksum errors and NACKs mid-read recovered;
  - a timeout mid-read.
- `test_nfc_poll.c`: arrival, same tag repeated, removal debounce (one miss is not
  LEFT), flapping, a new tag without a gap, module lost after 3 errors, recovery
  retries and back.

**Emulator.** The NFC task starts only through `stark_nfc_start`, and the app that
calls it is STARK-0404, so emulator detection scenarios land there. This task adds no
scenario of its own; its emulator effect is that every earlier scenario passes
unchanged (polling off ⇒ field off, no I²C traffic after init).

**Fault injection.** Mid-read vanish at every exchange, faults during polling, and
module loss and return (host). The emulator exercises the same through `emu_nfc_fault`
from STARK-0404.

**AC.**
1. ≥ 20 tag vectors identified correctly; 20/20 consecutive reads with identical
   snapshots (host).
2. Every removal, flap and recovery sequence produces the documented events; a vanished
   tag never leaves stale data.
3. `nfc_ident.c`, `nfc_type2.c`, `nfc_reader.c` and `nfc_poll.c` have 100 % line
   coverage.
4. Polling and the field are off unless started; earlier scenarios unchanged.

**As built.**
* **Tag catalogue.** 26 spec-derived tags, generated into `test/fake/fake_tag_catalog.h`
  (not `test/host/vectors/`) because the emulator test image's transport also serves
  them. The memory layouts follow the NFC Forum Type 2 and NTAG21x specifications:
  UID with its BCC bytes, lock bytes, CC, configuration pages with AUTH0 = FF, and
  GET_VERSION replies. They include every identification-only technology, every TLV
  layout listed above, an NDEF TLV beyond the first READ, NTAG216 filled to capacity,
  and a tag that vanishes on its third exchange.
* **Reader.** It sizes nothing from the tag beyond the CC. A plain Ultralight NAKs
  GET_VERSION and is selected again (the fake models the NAK sending the tag back to
  IDLE). A CC larger than 872 bytes is `STARK_ERR_NOT_SUPPORTED`. A swap between poll
  and read stops the read at once.
* **NFC task.** It owns the driver after init. `start`/`stop` only set a flag and wake
  it, and the field follows that flag. While the module is lost, the field is left
  alone and detection retries every second.
* **Emulator switches.** `emu_nfc_tag` is wired in the test image's transport, entries
  1–7 being the catalogue's first seven. No scenario uses it until the app
  (STARK-0404).
* **Coverage.** `nfc_ident.c`, `nfc_type2.c`, `nfc_reader.c` and `nfc_poll.c` are at
  100 % lines.

**Resource limits.** Snapshot ≤ 1 kB, task stack 4 kB, NFC static total ≤ 8 kB; flash
≤ +12 kB.

**Out of scope.** Several tags at once (the first target only), anti-collision tuning,
Classic sector reads, ISO-DEP APDUs, NTAG counters/signature/password commands.

**CI.** Host suite. **Security.** No authentication command is built; Classic and
ISO-DEP stop at identification. **Physical HIL (deferred to V1).** Detection range and
orientation, removal latency, weak and noisy tags, two tags in the field, ≥ 20/20 real
reads.

---

## STARK-0404 — NFC app: tag view, NDEF viewer, confirmed NDEF write

**Goal.** The NFC app shows the tag that is present (technology, UID, ATQA/SAK, size)
and its NDEF records. It writes a chosen NDEF URI record to our own writable Type 2 tag
after a confirmation, then reads it back. When the module is absent it says so and does
nothing.

**Layer.** L5 app; L3 additions (write request) in `stark_nfc`; composition root.

**Files.**
- `apps/app_nfc/{app_nfc.c,nfc_view.c,nfc_write.c,nfcapp.h,CMakeLists.txt}` (new; each
  ≤ 150 lines)
- `components/stark_nfc/{nfc_writer.{c,h},stark_nfc.c,include/stark_nfc.h}`
- `main/app_registry.{c,h}` (NFC before IR)
- `test/host/{test_nfc_writer.c,test_ui_nfc.c,port/ui_port_nfc.{c,h},CMakeLists.txt}`
- `test/emu/v04-nfc-absent.toml`, `test/emu/storage/v04-nfc-app.toml`
- existing scenarios' `sel=` lines; ARCHITECTURE §6.7, §6.9e; TESTING §4

**Deps.** STARK-0403.

**API (added to `stark_nfc.h`).**

```c
/* Writes msg as the tag's NDEF TLV, only to the tag whose UID is given, then reads it back.
 * Returns at once; STARK_SYS_NFC WRITE_DONE / WRITE_FAILED follows. */
stark_err_t stark_nfc_write_ndef(const uint8_t *uid, uint8_t uid_len,
                                 const uint8_t *msg, size_t len);
```

**Notes.**
* **Screen:** one menu.
  - Module present: a status row ("Hold a tag near" / technology), UID, ATQA/SAK, size,
    one row per NDEF record (`ndef_describe`), then `Write URI` and `Save dump`
    (STARK-0405).
  - Classic, ISO-DEP and read-only tags show `Write URI` disabled with the reason.
  - Module absent or not fitted: a single disabled row `No NFC module`; the app never
    calls `stark_nfc_start`, and logs `nfcapp: no module`.
  - Opening the app starts polling; leaving it stops polling (field off).
* **Write content:** the device has no text entry (a `stark_ui` task, not V0.4), so
  `Write URI` offers a fixed list of lab payloads: `https://example.com/stark`,
  `https://example.org/lab`, and a Text record "STARK ONE lab". This is the project's
  own lab test data, like the IR lab frames.
* **Confirmation (SECURITY_SCOPE §2, ADR-0020 §5):** `"Write NFC tag?"` with
  `"<UID>: URI https://example.com/stark (<n> B of <cap>). Own tags only."`. The same
  text is logged (`nfcapp: confirm …`) before the dialog opens. Only OK writes.
* **Writer** (`nfc_writer.c`, pure, over `pn532_t`):
  - Re-selects the tag and requires the same UID; another or no tag is
    `STARK_ERR_STATE`.
  - Requires a CC with access 0x00 (read-only is `STARK_ERR_NOT_SUPPORTED`).
  - Requires the TLV `03 len msg FE` to fit the CC size (`STARK_ERR_NO_SPACE`).
  - Writes pages from 4 only, within the data area, never lock, OTP or configuration
    pages.
  - Reads back and compares; a mismatch is `STARK_ERR_IO`.
  - Logs `nfc: write ok <pages> pages` / `nfc: write failed: <err>`.
* The app logs `nfcapp: wrote <uid>` / `nfcapp: write refused: <why>` /
  `nfcapp: write failed: <err>`, and shows the tag re-read afterwards.

**Host tests.**
- `test_nfc_writer.c` (production writer + driver + fake):
  - URI and Text written to a blank NTAG215 and read back byte-identical, then parsed;
  - the largest message that fits, and one byte more;
  - a read-only CC;
  - a wrong UID, and no tag;
  - the tag vanishing after each page write (partial write reported, never claimed
    done);
  - a checksum error mid-write recovered;
  - the fake's lock emulation (pages ≥ `ro_from` ignore WRITE) caught by read-back;
  - a proof that no page < 4 or beyond the data area is ever written (the fake records
    every WRITE address).
- `test_ui_nfc.c` (fake `stark_nfc` on the UI port):
  - no-module screen;
  - waiting screen;
  - NTAG with a URI;
  - Classic (write disabled);
  - read-only (write disabled);
  - confirm text exact; cancel writes nothing;
  - write done / failed / refused;
  - goldens inspected.

**Emulator.**
- `v04-nfc-absent.toml` (production image): open NFC → `nfcapp: no module`, no
  `nfc: field on`, BACK → `app: stop nfc`.
- `storage/v04-nfc-app.toml` (test image), driven by pokes:
  - `emu_nfc_tag=1` → `nfc: tag NTAG213 …`, `nfc: ndef …` and the URI shown;
  - `emu_nfc_tag=0` → `nfc: tag left`;
  - `emu_nfc_tag=2` → write `https://example.com/stark` → confirm → `nfc: write ok` →
    re-read shows the URI;
  - `emu_nfc_tag=4` → write refused (read-only);
  - `emu_nfc_tag=3` → `nfc: tag CLASSIC_1K …`, write disabled;
  - `emu_nfc_tag=7` → `nfc: read stopped: Not found`;
  - `emu_nfc_fault` set to bus errors for three polls → `nfc: module lost` → cleared →
    `nfc: module back`;
  - leaving the app → `nfc: field off`.
  - `forbid_between`: no `nfc: write` before `dialog: ok`.

**Fault injection.** Above, on the host and in the test image.

**AC.**
1. The app shows the module, tag, NDEF and absence states; goldens inspected.
2. No write without the confirmation (log order checked); a write is followed by a
   read-back that matches, or the failure is surfaced.
3. Writes never touch pages 0–3, lock, OTP or configuration pages, or anything outside
   the CC data area (host proof); read-only and too-small tags are refused.
4. Module absence: the production image's app shows `No NFC module` and starts no
   polling. Earlier scenarios pass with only `sel=` numbers changed.

**As built.**
* **Launcher rows (corrects the preamble).** The launcher sorts apps by title within a
  category, so registration order does not place them. Lab is IR 11, NFC 12; Device
  header 13, Settings 14, Storage 15. The IR scenarios that walked UP from About
  therefore gained one UP (Storage, Settings, NFC, IR); `v01-hello` passes NFC too;
  the V0.1 soak's DOWN run after Hello gained one DOWN. `v02-no-card` now also opens
  NFC on the production image and sees it disabled. The `sel=` lines for Settings and
  Storage moved by one.
* **A bug the emulator caught.** After a module recovery the NFC task waited forever,
  because it only woke on the poll period while the field was on, and recovery leaves
  the field off. Polling never resumed. The task now wakes whenever polling is wanted;
  `storage/v04-nfc-app` asserts `nfc: field on` after `nfc: module back` and
  `nfc: field off` after the app stops.
* **Screen details.**
  - Both modes keep the title "NFC": the status bar does not redraw when the menu is
    re-initialised, so a mode title would go stale.
  - A lost module shows only its status row.
  - The confirm text is logged (`nfcapp: confirm <uid>: <record> (<n> B of <cap>). Own
    tags only.`) before the dialog opens.
* **UI goldens.** Six frames (no module, waiting, NTAG with two records, Classic,
  read-only, module lost) were inspected and pinned. They are identical on macOS and
  Linux clang.
* **Writer.** It builds each page of the TLV on the fly (`nfc_t2_tlv_page`) rather than
  holding a second copy of the message, which keeps `stark_nfc` within the 8 kB static
  budget of STARK-0403 (8 249 B with the copy, measured at STARK-0405). The fake records
  every WRITE page address, and every writer test checks them all against the data
  area in `tearDown`. `nfc_writer.c` has 100 % line coverage.

**Resource limits.** App static ≤ 3 kB (its copy of the snapshot is ~0.9 kB; the dump
buffer of STARK-0405 ~0.95 kB); app files ≤ 150 lines each; `nfc_writer.c` ≤ 3 kB
flash.

**Out of scope.** Text entry, writing to Classic or ISO-DEP tags, formatting a blank
non-NDEF tag, lock/read-only commands, password protection, copying one tag's NDEF to
another.

**CI.** Host suite, both images. **Security.** Writes are confirmed, limited to the
confirmed UID and the NDEF area, and never lock. **Physical HIL (deferred to V1).**
Writing our own NTAG and reading it back on the device and with a phone; a write
interrupted by pulling the tag away.

---

## STARK-0405 — Dump-to-SD format, V0.4 exit scenarios, soak, measurements, V1 NFC checklist

**Goal.**
- A tag's identification and readable Type 2 memory can be saved to the card in a
  documented, non-proprietary text format, and read back losslessly.
- Every V0.4 exit criterion's software half is demonstrated in CI.
- Every physical half is written down for V1.

**Layer.** L2 pure core (`nfc_dump.c`), app addition, tests, CI, docs.

**Files.**
- `components/stark_nfc/{nfc_dump.c,include/nfc_dump.h,stark_nfc.c,include/stark_nfc.h}` (dump request)
- `apps/app_nfc/nfc_save.c`
- `docs/nfc-format.md` (dump section)
- `test/host/test_nfc_dump.c`
- `test/emu/storage/{v04-reads.toml,v04-write-readback.toml,v04-dump.toml}`,
  `test/emu/soak/v04-soak.toml`
- `.github/workflows/ci.yml` (soak job)
- `docs/bringup/v1-nfc.md` (new), `docs/measurements.md`
- `docs/VALIDATION.md` §3.7, `README.md`, ROADMAP (status), TESTING §4/§5

**Deps.** STARK-0404.

**API.**

```c
/* nfc_dump.h — pure */
#define NFC_DUMP_LINE_MAX 32      /* longest line: "page 230 XXXXXXXX" */
typedef struct { nfc_tag_t tag; uint16_t n_pages; uint8_t mem[NFC_T2_MAX_PAGES * 4]; } nfc_dump_t;
/* Streams the text: writes as many whole lines as fit from *cursor on, advances it,
 * returns the bytes written (0 once done). A full NTAG216 dump is ~4.2 kB, so the app
 * writes it through a small buffer instead of holding it. */
size_t      nfc_dump_format(const nfc_dump_t *d, size_t *cursor, char *out, size_t cap);
stark_err_t nfc_dump_parse(const char *text, size_t len, nfc_dump_t *out); /* strict, bounded */

/* stark_nfc.h — the NFC task reads every readable page of the present tag into *out
 * (the caller's buffer, valid until the event); STARK_SYS_NFC DUMP_DONE / DUMP_FAILED. */
stark_err_t stark_nfc_request_dump(nfc_dump_t *out);
```

**Format (`stark-nfc 1`).** A first line `stark-nfc 1`, then the fields:

```
uid 04A1B2C3D4E5F6
atqa 0044
sak 00
tech NTAG213
pages 45
page 0 04A1B2C3
...
```

* `#` lines are comments; field order is fixed; the parser is strict and bounded, like
  `ir_raw.c`.
* Only pages the tag returned are present; Classic and ISO-DEP dumps carry no pages.
* Saved as `captures/nfc_NNNN.nfc` (next free number) on the app worker, atomically.
* There is no import back to a tag: a dump is for inspection only (ADR-0020 §5).

**Notes (close-out, as STARK-0307).**
* `storage/v04-reads.toml`: 20 arrive/leave cycles of each Type 2 catalogue tag →
  20/20 `nfc: tag` lines with identical fields per tag (exit 1, software half).
* `storage/v04-write-readback.toml`: write → read back → the same URI (exit 2).
* `storage/v04-dump.toml`: save a dump → `nfcapp: saved nfc_0001.nfc`.
* `v04-nfc-absent.toml` (from STARK-0404) carries exit 3.
* `soak/v04-soak.toml` (test image), 60 s:
  - NFC app polling, 10 arrivals and removals, 2 writes, 2 dumps, faults recovered;
  - an IR replay and a write test;
  - then idle at the root;
  - gates: `drops=0`, heap Δ ≤ 1 kB.
* `docs/bringup/v1-nfc.md`: every ROADMAP V1 exit 10 item with expected values and
  blank results.
* `docs/measurements.md`: V0.4 rows and the exit table (physical: deferred to V1).
* README status → "V0.4 complete (software/protocol-verified; real tags and RF at V1)".

**Host tests.** `test_nfc_dump.c`:
- format → parse round trip for every catalogue tag;
- NDEF storage round trip: dump → parse → pages → TLV → `ndef_parse` gives the same
  records;
- malformed dumps: every line truncated, bad hex, page out of range, wrong version,
  reordered fields;
- 10 000 fuzzed inputs.

**Emulator.** The scenarios above, and the soak in the CI soak job.

**Fault injection.** Card absent or full during a dump save (host UI port and the
storage image's medium switch).

**AC.**
1. Every V0.4 exit criterion's software half is met with evidence; every physical half
   is listed and none claimed; `docs/bringup/v1-nfc.md` exists with blank results.
2. All V0.4 scenarios and the four soaks pass in CI; `drops=0`.
3. `nfc_dump.c` has 100 % line coverage; the simulator-name grep of STARK-0402 AC3 is
   still empty.
4. No document describes fake or emulator results as a real tag read (grep for "tag
   read", "real tag" and "RF" reviewed).

**Resource limits.** One `nfc_dump_t` (~0.95 kB) in the app, filled by the NFC task and
written by the app worker through a 256-byte line buffer; `nfc_dump.c` ≤ 3 kB flash.

**As built.**
* **Dump read.** `nfc_reader_dump()` (pure) selects the tag again by UID and reads every
  page 4 at a time. The NFC task fills the app's buffer, and the app worker streams it
  through a 256-byte buffer to `captures/nfc_NNNN.nfc`. A save is refused without a
  card or while one is in flight, and the state resets when the app stops.
* **Record logging.** The app logs each NDEF record when a tag is read
  (`nfcapp: record URI …`). That is the evidence `v04-write-readback` uses to show the
  written URI coming back.
* **20/20 reads.** `storage/v04-reads` gives 20 arrive/leave cycles for the NTAG213 and
  one cycle for each other emulator catalogue tag; 20 cycles of every Type 2 tag would
  have tripled the wall time for no new path.
* **Static RAM.** The 0404 writer's second copy of the message put `stark_nfc` over the
  8 kB budget (8 249 B). It now builds TLV pages on the fly, leaving 7 369 B; the fix
  is folded into STARK-0404.
* **Measured.**
  - NFC task stack peak 1 632 of 4 096 B.
  - `stark_nfc` 946/946 lines.
  - The soak's heap delta is in docs/measurements.md.

**Out of scope.** Dump import or write-back, dumps of protected memory, Classic sector
dumps, a dump browser (files are read on a PC).

**CI.** The soak job runs the V0.4 soak too. **Security.** Dumps hold only what our own
tag returns to an unauthenticated read; no keys, no restore. **Physical HIL (deferred to
V1).** `docs/bringup/v1-nfc.md` in full.

---

# V0.5 — expansion / module bus

**Scope source:** [ROADMAP.md](ROADMAP.md) "V0.5". Nothing from V0.6+ is pulled forward:
no Sub-GHz driver or capability bit, no dynamic app loading, no EEPROM programming tool
in firmware.

**Completion levels (ADR-0021, owner decision 2026-11-05).** *V0.5 complete* means
**software / module-protocol verified**. It never means a real module was plugged in.
Every task lists its **physical HIL evidence (deferred to V1)**, collected in ROADMAP V1
exit 11 and `docs/bringup/v1-modules.md`.

**Topology (ADR-0021).** IR is onboard. The NFC reader is a detachable bus device with no
EEPROM of its own. Slots hold ID EEPROMs. The connector has no presence pin. Slot 0 is
wired (EEPROM 0x50, `MOD_CS` 40, `MOD_IRQ0` 41, `MOD_IRQ1` 42); slot 1 is identification
only (EEPROM 0x51). `MOD_EN` is unassigned.

**Validation layers.**

* **Host (Tier 1).** Pure core: descriptor parser, discovery state machine, capability
  resolution, claims. Committed vectors from `scripts/gen_module_vectors.py`, an
  independent Python encoder (`test/fake/fake_module_catalog.h`).
* **Host, fake 24C02.** Production discovery over `test/fake/fake_24c02.c`.
* **Host UI port (Tier 4B).** Launcher gating and the inspector, inspected goldens.
* **Emulator, production image.** An empty bus: both slots "no ID", NFC dimmed, boot
  unaffected.
* **Emulator, test image.** `stark_module_transport` substituted (third allowed
  substitution). Pokes: `emu_mod_slot0`, `emu_mod_slot1` (catalogue entry, 0 = none),
  `emu_mod_fault` (a `fake_24c02_fault_t`). The PN532 is absented with the existing
  `emu_nfc_fault`. Integration evidence only.

**Exit-criteria map** (each row's V1 half is ROADMAP V1 exit 11):

| Exit criterion | V0.5 software evidence | Proven by |
| --- | --- | --- |
| 1. Plugging a module changes the app list without a firmware change | Same firmware image: the module's PN532 appears → NFC row enabled; it leaves → dimmed; slot EEPROM appears and leaves in the inspector | STARK-0502, STARK-0504, STARK-0505 (`storage/v05-hotplug.toml`) |
| 2. Unknown/absent EEPROM gives a generic entry, never a boot failure | Every corrupt vector → generic, no capabilities; absent → "no ID"; production empty bus boots | STARK-0501, STARK-0502, STARK-0505 (`v05-empty-bus.toml`) |
| 3. Two modules share SPI without corrupting the display | **V1 HIL gate.** Software half: claims, chip-select assignment and lease revocation for two wired slots on the host; module SPI traffic alongside rendering on the test image | STARK-0503 |

**System event id** (ARCHITECTURE §6.3): 6 `STARK_SYS_MODULE` (`arg` = 0, the table or
effective capabilities changed).

**Capability bits** (`components/stark_module/include/stark_caps.h`; `0` in
`caps_required` means "no requirement"):

| Bit | Name | Meaning | Confirmed by |
| --- | --- | --- | --- |
| 0 | `STARK_CAP_IR_TX` | Can emit IR through the onboard LED driver | `stark_ir` (board has the pin, RMT channel up) |
| 1 | `STARK_CAP_IR_RX` | Can receive IR through the onboard demodulator | `stark_ir` (same) |
| 2 | `STARK_CAP_NFC` | A PN532-class reader answers on the shared I²C bus | `stark_nfc` |
| 3 | `STARK_CAP_MOD_SPI` | Slot module uses `MOD_CS` on the shared SPI2 | Descriptor; enables a claim, never an app |
| 4 | `STARK_CAP_MOD_IRQ` | Slot module uses `MOD_IRQ0/1` | Descriptor; enables a claim, never an app |

Bits 5–31 are unknown to this firmware: shown in the inspector, otherwise ignored, so a
future module is listed rather than refused. Bits 0–1 are onboard-only: a slot declaring
them is an unsupported combination. Bit 2 with bit 3 is unsupported (our NFC path is I²C
only).

---

## STARK-0501 — Module descriptor format + I²C ID EEPROM layout

**Goal.** A module's ID EEPROM has one documented, versioned layout. Any content either
parses to validated fields or is rejected with a reason, without overrunning or
allocating.

**Layer.** L2 pure core in new `stark_module`; `test/fake` for the device.

**Files.** `components/stark_module/{CMakeLists.txt,module_desc.c,include/module_desc.h,include/stark_caps.h}`,
`scripts/gen_module_vectors.py`, `scripts/test_gen_module_vectors.py`,
`test/fake/{fake_24c02.c,fake_24c02.h,fake_module_catalog.h}`,
`test/host/{test_module_desc.c,test_fake_24c02.c,CMakeLists.txt}`, `scripts/check_layers.py`,
`.github/workflows/ci.yml` (lint: `gen_module_vectors.py --check`),
`docs/module-format.md`, `HARDWARE.md` §6 (frozen pinout).

**Deps.** None in V0.5 (V0.4 complete).

**Format v1** (24C02: 256 B, 8-byte pages; 32 bytes at offset 0, little-endian; the rest
of the chip is unused and never read):

| Offset | Size | Field | Rule |
| --- | --- | --- | --- |
| 0 | 2 | Magic | `53 4D` ("SM") |
| 2 | 1 | Format version | 1 |
| 3 | 1 | Reserved | 0 |
| 4 | 2 | Module ID | Non-zero, not 0xFFFF |
| 6 | 1 | Hardware revision | Any |
| 7 | 1 | Reserved | 0 |
| 8 | 4 | Capability bits | See the table above |
| 12 | 18 | Name | 1–18 printable ASCII (0x20–0x7E), first byte not a space, NUL-padded; nothing after the first NUL |
| 30 | 2 | CRC-16/CCITT-FALSE | Over bytes 0–29 |

**API.**

```c
#define MODULE_DESC_SIZE 32
#define MODULE_NAME_MAX  18
typedef struct { uint16_t id; uint8_t rev; uint32_t caps; char name[MODULE_NAME_MAX + 1]; } module_desc_t;
typedef enum { MODULE_DESC_OK = 0, MODULE_DESC_BLANK, MODULE_DESC_BAD_MAGIC, MODULE_DESC_BAD_VERSION,
               MODULE_DESC_BAD_CRC, MODULE_DESC_BAD_FIELD, MODULE_DESC_TRUNCATED } module_desc_result_t;
module_desc_result_t module_desc_parse(const uint8_t *raw, size_t len, module_desc_t *out);
bool module_desc_caps_supported(uint32_t caps);  /* the combination rules above */
const char *module_desc_result_str(module_desc_result_t r);
```

`*out` is written only on `MODULE_DESC_OK`. All-0xFF is `BLANK`. Order of checks: length,
blank, magic, version, CRC, fields; a future version is reported as `BAD_VERSION`, not as
a CRC failure. There is no encoder in firmware: the firmware cannot produce or write a
descriptor. The Python encoder is the independent implementation.

**Fake 24C02.** Up to 8 devices by address. `fake_24c02_put(addr, image, len)`,
`_remove(addr)`, `_probe(addr)`, `_read_at(addr, off, buf, len)`, and raw `_write`/`_read`
that keep the word-address pointer (auto-increment, wraps at 256). Faults
`fake_24c02_fault(kind, count)`, `count` -1 = until cleared: `NACK_ADDR`, `NACK_DATA`,
`TIMEOUT`, `BUS_ERROR`, `TRUNCATE` (removed after n bytes), `BIT_FLIP`.

**Host tests.** Every catalogue vector. Valid: minimum and maximum name, every known cap,
unknown bits, zero caps, id 1 and 0xFFFE. Invalid, each with its exact result: blank, all
zero, bad magic, versions 0/2/255, a CRC flip at every byte and every bit, id 0 and
0xFFFF, non-zero reserved bytes, unprintable names, bytes after the NUL, leading space,
empty name, truncation at every length. 10,000 seeded mutations under ASan/UBSan. Fake
tests: pointer wrap, 8-byte reads, every fault.

**Fake EEPROM scenarios.** Catalogue load and read through the raw transaction API.

**Emulator.** None. **Fault injection.** Truncation, flips, fuzzing, fake faults.

**AC.**
1. Each vector yields its documented result; no allocation; `*out` untouched on failure.
2. Fuzzing is clean under sanitizers; the core is at 100 % line coverage.
3. `gen_module_vectors.py --check` is enforced in CI; `docs/module-format.md` and
   HARDWARE §6 document the format and pinout.
4. `grep` proves no EEPROM write path exists under `components/`.

**As built.** Fault `count` 0 clears. The parser needs at least 32 bytes and ignores
anything after them. `module_desc_caps_supported()` allows unknown bits.

**Security.** Input is untrusted; names are sanitised before any log or screen.
**Budget.** Flash ≤ 1 kB; no static RAM. **Physical HIL (V1).** Programming and reading a
real 24C02, its write-cycle time, and address straps.

---

## STARK-0502 — `stark_module`: enumeration, capability bits, `caps_required`, hotplug

**Goal.** Slots are discovered at boot and followed afterwards. Malformed or missing
devices are handled in bounded time. Capabilities are published. `stark_app_t` gains
`caps_required`, and launching an app whose capabilities are missing is refused.

**Layers.** L2 `module_core.c` (pure, injected I/O); L1 new `stark_module_transport`
(`i2c_master`, the only module code on the I²C bus); L3 `stark_module.c` (task, mutex,
event); L4 `stark_app`; root `main/module_bridge.c` (bus event → `stark_app_set_caps()`).

**Files.** `components/stark_module/{module_core.c,module_core.h,stark_module.c,include/stark_module.h,Kconfig.stark}`,
`components/stark_module_transport/*`, `components/stark_app/{app_manager.c,include/stark_app.h}`,
`main/{module_bridge.c,module_bridge.h,stark_main.c,CMakeLists.txt}`,
`test/emu/storage_image/{CMakeLists.txt,components/stark_module_transport/*}`,
`scripts/{check_emu_image.py,test_check_emu_image.py,check_layers.py,test_emu.py}`,
`test/host/{test_module_core.c,test_app_caps.c,CMakeLists.txt}`, `test/emu/v05-empty-bus.toml`,
`test/emu/storage/v05-discovery.toml`, ARCHITECTURE §6.3, §6.9f, §7, §8, §10.

**API.**

```c
typedef enum { STARK_MODULE_ONBOARD, STARK_MODULE_BUS, STARK_MODULE_SLOT } stark_module_kind_t;
typedef enum { STARK_MODULE_ABSENT,  /* a slot: "no ID" (no presence pin, ADR-0021 §4) */
               STARK_MODULE_KNOWN,   /* a valid descriptor, or a driver-confirmed provider */
               STARK_MODULE_GENERIC, /* answered, content unusable: no capabilities */
               STARK_MODULE_CONFLICT /* overlaps another entry: its capabilities are withheld */
} stark_module_state_t;
typedef struct {
    stark_module_kind_t kind; stark_module_state_t state;
    uint8_t slot;             /* STARK_MODULE_SLOT */
    uint16_t id; uint8_t rev;
    uint32_t declared;        /* descriptor bits, unknown ones included */
    uint32_t confirmed;       /* the subset a driver has confirmed */
    module_desc_result_t why; /* GENERIC: why it was rejected */
    char name[MODULE_NAME_MAX + 1];
} stark_module_entry_t;

stark_err_t stark_module_init(void);
size_t stark_module_list(stark_module_entry_t *out, size_t max);  /* copies; returns the total */
uint32_t stark_module_caps(void);                                  /* effective; any task */
void stark_module_confirm(uint32_t caps, bool present);            /* drivers, via the root */

/* stark_module_transport.h: read-only by construction */
stark_err_t stark_module_transport_open(void);
stark_err_t stark_module_transport_probe(uint8_t addr, uint32_t timeout_ms);
stark_err_t stark_module_transport_read(uint8_t addr, uint8_t off, uint8_t *buf, size_t len, uint32_t timeout_ms);

/* stark_app.h */
uint32_t caps_required;   /* new last field of stark_app_t; 0 = no requirement */
void stark_app_set_caps(uint32_t caps);  /* UI task; logs `app: caps 0x%08x` */
bool stark_app_available(const stark_app_t *app);
/* stark_app_launch: STARK_ERR_NOT_SUPPORTED + `app: <id> needs caps 0x%08x` when missing */
```

**Discovery rules** (`module_core_tick()`, once per `CONFIG_STARK_MODULE_POLL_MS`, default
1000). Each tick does at most one probe and one 32-byte read per slot, each bounded by
`CONFIG_STARK_MODULE_I2C_TIMEOUT_MS` (20), so a tick is bounded even if every call times
out.
* **Presence.** Probe = address ACK with no data transaction, so an empty slot logs
  nothing. 2 consecutive misses remove a module. One miss does nothing.
* **Content.** A present slot is read every tick. A new or changed descriptor is accepted
  only after 2 identical reads. A valid entry survives a single bad read.
* **Read errors.** 3 consecutive read errors on a new slot give `GENERIC`; a later good
  pair upgrades it. Errors never stop polling, so recovery is automatic.
* **Replacement.** A different valid descriptor replaces the entry within 2 ticks,
  revoking claims (STARK-0503) as a removal does.
* **Unsupported.** Unsupported combinations give `GENERIC`, with `declared` kept for
  display and no capabilities.
* **Conflict.** Two slots declaring the same exclusive capability (`NFC`), or the same
  module ID with any exclusive capability, are both `CONFLICT`, and that capability is
  withheld from the effective set until one leaves. Two slots with the same ID and no
  exclusive capability are compatible.
* **Effective set.** `confirmed & ~withheld & KNOWN_MASK`. Declared bits alone never
  count. Bits 3–4 are never effective.

Logs: `module: slot <n> <name> id=0x%04x rev=%u caps=0x%08x`, `module: slot <n> generic
(<why>)`, `module: slot <n> removed`, `module: slot <n> conflict`, `module: caps 0x%08x`.
Boot logs a line per slot. A change publishes `STARK_SYS_MODULE`.

**Task.** `stark_module`, static stack `CONFIG_STARK_MODULE_TASK_STACK` (2560), priority
below the UI, core 0, no allocation after init. It cannot live on `esp_timer` because
bus calls may block for the timeout. Init failure is logged and never fails the boot.

**Host tests.** Over the fake: valid; absent; insertion; removal; replacement; two
compatible; duplicate ID; conflicting caps; every corrupt catalogue entry → generic with
reason; unsupported combination; unknown bits; NACK, timeout, bus error (count bounded,
polling continues); a transient of 1 changes nothing; recovery; removal mid-read; 10,000
random ticks of random presence and faults hold the invariants (effective ⊆ confirmed,
table consistent, I/O calls per tick bounded). `test_app_caps.c`: all, one, none present;
launch refused; `caps_required = 0` unaffected.

**Emulator.** Production `v05-empty-bus.toml`: `module: slot 0 generic (bad magic)`
(esp-emu acknowledges 0x50 and reads zeros, found while implementing this task),
`module: slot 1 no id`, heap ≥ 200 kB, no I²C error log spam (`forbid`). Test image `storage/v05-discovery.toml`:
insertion, corruption, replacement, removal and recovery by pokes. `check_emu_image.py`
allows exactly three substitutions, with a negative test.

**Fault injection.** All fake faults and poke-driven faults above.

**AC.**
1. Host tests cover each discovery rule; ASan/UBSan clean; core at 100 % lines.
2. A tick's I/O is bounded, proven by the host call counter; no allocation after init.
3. No descriptor, however malformed, makes an entry `KNOWN` or adds a capability.
4. `caps_required = 0` apps behave exactly as before: all existing goldens and scenarios
   pass unchanged.
5. Both emulator scenarios pass; production has no fake or simulator reference.

**Security.** A descriptor grants nothing (ADR-0021 §2). **Budget.** `stark_module` +
transport static ≤ 3.5 kB including the stack; flash ≤ 6 kB; boot heap cost ≤ 3.5 kB
(the static RAM above is what the boot heap loses; corrected from a planned 1 kB, which
forgot it); task stack peak ≤ 2 kB, measured. **Physical HIL (V1).** Real probe and read, pull-ups, hotplug
on a live bus, bus recovery if SDA is held low by a departing module.

---

## STARK-0503 — SPI CS / IRQ arbitration for multiple modules

**Goal.** A module driver can use a slot's chip select and IRQ lines only through a claim
that names its owner, and a removed module's claim stops working at once. Module chip
selects idle high from boot, so modules ignore panel and SD traffic.

**Layers.** L0 `stark_board` (slot table, CS pull-ups); L2 `module_core.c` claims; L3
`stark_module_spi.c` (the third legitimate SPI2 user, ARCHITECTURE §8).

**Files.** `components/stark_board/{board_devkitc1.c,stark_board.c,include/stark_board.h}`,
`components/stark_module/{module_core.c,stark_module_spi.c,include/stark_module.h}`,
`test/emu/storage_image/components/stark_module_transport/module_traffic.c` (test only),
`test/host/{test_module_claim.c,test_board.c}`, `test/emu/storage/v05-spi-traffic.toml`,
`scripts/test_emu.py`, HARDWARE §2.2, §2.3, §6, ARCHITECTURE §8, §13.

**API.**

```c
typedef struct { int cs, irq0, irq1, en; uint8_t eeprom_addr; } stark_board_module_slot_t;
/* stark_board_pins_t gains: stark_board_module_slot_t module[STARK_BOARD_MODULE_SLOTS]; */

typedef struct { uint8_t slot; uint32_t gen; } stark_module_lease_t;
stark_err_t stark_module_claim(uint8_t slot, uint32_t caps, const char *owner, stark_module_lease_t *out);
void stark_module_release(const stark_module_lease_t *l);
bool stark_module_lease_valid(const stark_module_lease_t *l);
stark_err_t stark_module_lease_pins(const stark_module_lease_t *l, int *cs, int *irq0, int *irq1);
stark_err_t stark_module_spi_attach(const stark_module_lease_t *l, uint32_t hz, uint8_t mode, stark_module_spi_t **out);
stark_err_t stark_module_spi_xfer(stark_module_spi_t *d, const void *tx, void *rx, size_t len);
void stark_module_spi_detach(stark_module_spi_t *d);
```

**Rules.** A claim needs a `KNOWN` slot whose descriptor declares every requested
`MOD_SPI`/`MOD_IRQ` bit and whose lines are wired (else `STARK_ERR_NOT_SUPPORTED`). One
owner per slot (`STARK_ERR_BUSY`). Removal or replacement increments `gen`, so every old
lease, and every `xfer` on it, returns `STARK_ERR_STATE`; a `STARK_SYS_MODULE` event
follows and the owner detaches. Transactions go through ESP-IDF's `spi_master` bus lock;
STARK adds no bus mutex (ADR-0018 §4). Validation rejects duplicate slot pins and any
collision with the existing map. Module chip selects are pulled up in `stark_board_init()`
as `SD_CS` is.

**Host tests.** Against an injected table with **two wired slots**: independent claims,
distinct chip selects never crossed, double claim, missing declared bit, unwired slot,
claim on empty, generic and conflict slots, release and reclaim, stale lease after removal,
replacement and reinsertion, 10,000 random claim/remove sequences. `test_board.c`: slot
table collisions.

**Fake EEPROM scenarios.** Removal during an active claim, by fake removal plus ticks.

**Emulator.** Test image: `module_traffic.c` (test only) claims slot 0 when
`emu_mod_traffic` is set and runs real `spi_device` transactions on `MOD_CS` to nothing,
while the launcher renders. Scenario asserts `xfer` results, a stale lease after poke
removal, frames rendered, and no frame overruns or display errors. This shows software
coexistence on the emulator's bus model, **not** signal integrity.

**AC.**
1. All listed claim rules are proven on the host; a stale lease can never reach an SPI call.
2. Production slot table matches ADR-0021 §5; slot 1 SPI claim is refused.
3. `v05-spi-traffic` passes; only `stark_display`, `stark_storage_medium` and
   `stark_module_spi.c` call `spi_device_*` (lint).
4. ROADMAP V0.5 exit 3 remains, marked as V1 gate 11.

**As built.** `check_layers.py` is the SPI lint. A conflict also revokes claims on the
slots involved. A claim hands out only the lines it asked for.

**Security.** No generic raw-SPI app or passthrough. **Budget.** Flash ≤ 2 kB; static ≤
100 B; attached device handles only while a driver holds them. **Physical HIL (V1).** Two
modules on SPI with the display (logic analyser), CS isolation, MISO release, bus contention
and timing, a chip select for the second slot.

---

## STARK-0504 — Retrofit IR and NFC behind the module interface

**Goal.** IR and NFC publish their capabilities and appear in the module table. The NFC
reader is followed while no app is open, so the capability reflects reality. Protocol
logic is untouched.

**Layers.** L3 `stark_nfc`, `stark_ir` (status only); L1 transport; pure `nfc_poll`; root
`module_bridge.c`.

**Files.** `components/stark_nfc/{stark_nfc.c,nfc_poll.c,nfc_poll.h,Kconfig.stark}`,
`components/stark_nfc_transport/{nfc_transport_i2c.c,include/stark_nfc_transport.h}`,
`test/emu/storage_image/components/stark_nfc_transport/nfc_transport_fake.c`,
`components/stark_ir/{stark_ir.c,include/stark_ir.h}`, `components/stark_module/*`,
`main/{module_bridge.c,stark_main.c}`, `test/host/{test_nfc_poll.c,test_module_core.c}`,
`test/emu/storage/v05-nfc-module.toml`, ARCHITECTURE §6.9d, §6.9e, §6.9f.

**API.**

```c
stark_err_t stark_nfc_transport_present(uint32_t timeout_ms); /* address ACK only */
void stark_module_provide(stark_module_kind_t kind, const char *name, uint32_t caps); /* onboard/bus entry */
bool stark_ir_fitted(void);
/* nfc_poll.h, pure: 2 misses lose an idle module; an answer triggers detection */
nfc_idle_action_t nfc_idle_step(nfc_idle_t *s, bool answered, bool ready);
```

**Behaviour.**
* The NFC task always runs when the bus exists. With no field on, it checks presence every
  `CONFIG_STARK_NFC_IDLE_MS` (2000). An answer from an absent reader runs the existing
  `pn532_detect`; 2 misses mark a ready idle reader absent; each change publishes the
  existing `STARK_NFC_EVT_MODULE`. Polling, read, write and dump flows do not change. The
  RF field stays off while idle (detection leaves it off).
* `stark_nfc_start()` keeps its semantics. An open app on a lost reader keeps its
  "module lost" view and recovers as in V0.4. The capability drops at once and returns
  with the module.
* The bridge maps `STARK_NFC_EVT_MODULE` → `stark_module_confirm(STARK_CAP_NFC, ready)`.
  IR: `stark_ir_fitted()` at boot → `confirm(IR_TX | IR_RX, true)`. A failed `stark_ir_init`
  leaves them off.
* A slot declaring NFC is shown as declared; only the reader's answer confirms it.

**Host tests.** `nfc_idle_step` table; over the fake PN532: appears, disappears, wrong
chip, garbage, recovery, an app-open loss. Confirm mapping: removal during background work
drops the bit; restoration returns it; a slot's declaration with no PN532 confirms nothing.
All V0.3/V0.4 tests unchanged.

**Emulator.** `storage/v05-nfc-module.toml`: PN532 leaves and returns while idle
(`emu_nfc_fault`), `module: caps` changes both ways, no `nfc: field on` while idle.
Regression: every `v03-*`, `v04-*` scenario.

**Fault injection.** Existing PN532 faults, idle.

**AC.**
1. Capability bits follow the reader while idle, both ways, in both image types' logs.
2. No field while idle (asserted); protocol files are not in the diff beyond the listed ones.
3. All earlier IR/NFC host tests and scenarios pass unchanged.

**As built.** Providers are listed after the slots. A device at 0x24 that answers and is
not a usable reader logs once and stays absent. An idle reader that goes away reads
`LOST`, as an app-open one does.

**Security.** The field rule of ADR-0020 §5 stands. **Budget.** ≤ 500 B flash; no new
task; idle bus load ≤ one address probe per 2 s. **Physical HIL (V1).** Module unplugged
and replugged idle; real PN532 power-up time after insertion.

---

## STARK-0505 — Module inspector app + capability-gated menu entries

**Goal.** Apps grey out when their capabilities are absent, without a firmware change.
The inspector shows what the device found. The V0.5 exit scenarios and V1 checklist exist.

**Layers.** L4 `stark_app`; L5 new `app_modules`, `app_ir`, `app_nfc`; root.

**Files.** `components/stark_app/app_manager.c`, `apps/app_modules/*`, `apps/app_ir/app_ir.c`,
`apps/app_nfc/app_nfc.c`, `main/{app_registry.c,app_registry.h,CMakeLists.txt}`,
`test/host/{test_ui_launcher_caps.c,test_ui_modules.c,CMakeLists.txt}`, `port/ui_port_*`,
`test/emu/{v04-nfc-absent.toml,v05-empty-bus.toml}`, launcher-walking scenarios,
`test/emu/storage/v05-hotplug.toml`, `test/emu/soak/v05-soak.toml`,
`docs/bringup/v1-modules.md`, `docs/measurements.md`, `docs/VALIDATION.md` §3.8, `TESTING.md`,
`ROADMAP.md` (status, V1 exit 11), `README.md`, ARCHITECTURE §12.

**Behaviour.**
* `app_ir`: `caps_required = IR_TX | IR_RX`. `app_nfc`: `caps_required = NFC`.
* `stark_app_set_caps()` updates the launcher's `disabled` flags on the UI task. The
  selection stays on its app if that app is still enabled, otherwise moves to the nearest
  enabled row. Rows repaint; nothing allocates. An open app is not closed by a capability
  change: it uses its own lost-module view, and the launcher is correct when it returns.
* `app_modules` ("Modules", category Device, no capabilities required): a list of every
  entry (`IR  Onboard`, `NFC reader  Absent`, `Slot 0  <name>`, `Slot 1  No ID`). OK opens
  a read-only detail: kind, state, ID, revision, declared and confirmed bits by name,
  unknown bits in hex, reason for generic. It refreshes on `STARK_SYS_MODULE`. It has no
  write or SPI action. Text states "not proof of identity" in its generic and declared
  lines where relevant. Registry n = 12; Device rows become Modules 14, Settings 15,
  Storage 16.
* `v04-nfc-absent.toml`: the row is dimmed on the empty bus, so the scenario asserts it
  cannot be opened and the app is never started. The app's no-module screen stays covered
  by `test_ui_nfc.c` and by module loss in `v04-nfc-app`.

**Host tests.** Launcher: all, one and none present; selection on a row that becomes
disabled; restored; unknown `caps` bits ignored; goldens after inspection. Inspector:
known, generic, conflict, no-ID, unknown bits, 18-character name, refresh, removal while
viewing detail (returns to a valid view, no stale data).

**Emulator.** `storage/v05-hotplug.toml` (exit 1, same image): reader leaves → NFC
dimmed, row skipped → reader returns → enabled and opens; EEPROM inserted, corrupted,
replaced, removed → inspector follows; module removed while the NFC app is open → lost
view → back → launcher dimmed → restored → recovers. `v05-empty-bus.toml` (exit 2).
`soak/v05-soak.toml`: 60 s of hotplug cycles and navigation, heap Δ within the existing
tolerance, drops 0. Existing scenarios updated only for the new row index or dimmed NFC.

**Fault injection.** Corrupt EEPROM and bus faults during the hotplug scenario.

**AC.**
1. ROADMAP V0.5 exits 1–2 are met in software as mapped above; exit 3 is an open V1 gate.
2. Only row index and dimmed-NFC changes appear in pre-existing scenarios, each explained.
3. Inspector goldens are inspected and pinned; removal while viewing is safe under ASan.
4. `docs/bringup/v1-modules.md` has blank checks for every item below; ROADMAP V1 exit 11
   and `docs/measurements.md` are updated.
5. Boot heap ≥ 200 kB; heap and binary deltas, stack peaks and per-component RAM and flash
   are recorded.

**As built.** The launcher moves a selection off a dimmed row without a click: nobody
pressed anything. With an app open it waits until the app leaves, so a reader that drops
out and returns does not move the cursor off its app's row (found by `v04-soak`, which CI
runs only on pull requests). Walks in `v03-*`/`v04-*` on the test image press UP every 100 ms to fit
the extra Modules row before their first OK. `v04-nfc-absent` now asserts the skip.

**Security.** Read-only inspector; no raw bus tools (those are V0.7). **Budget.** `app_modules`
static ≤ 1.5 kB, flash ≤ 3 kB, launcher ≤ 100 B extra.

**Physical HIL (deferred to V1, `docs/bringup/v1-modules.md`).** Real 24C02 communication;
pull-up values and I²C signal integrity; connector pinout continuity; 3V3 and VBAT limits,
300 mA budget; physical insertion and removal; hotplug electrical safety; bus recovery
after disconnection; two modules on SPI without display corruption; CS isolation; bus
contention and timing; module power-up behaviour; `MOD_EN`; second-slot pin allocation;
IR and NFC module operation on the final topology. None of these is claimed by V0.5.

---

## STARK-0506 — Optional: link-time app registration (ADR-0009 revisit)

**Goal.** Evaluate the trigger and record the decision. Implement only if the app count
justifies it.

**Files.** `DECISIONS.md` (ADR-0009 revisit note), `ARCHITECTURE.md` if the note changes it.

**Deps.** STARK-0505. **Tests.** Docs lint only; no firmware change unless the trigger fires.

**Evaluation.** The trigger is ~15 apps or apps outside the repository. V0.5 has 12 apps,
all in the repository. Expected result: keep the static array and record when to look
again. Link-time registration is implemented only if measurement contradicts this.

**AC.** The decision and the numbers behind it are written down. If kept, no code changes.

**As built.** Kept: 12 apps, all in the repository (ADR-0009 revisit note). No code changed.

**Security.** Unchanged: no dynamic loading. **Physical HIL.** None.

# V0.6 — Sub-GHz laboratory module

**Scope source:** [ROADMAP.md](ROADMAP.md) "V0.6" and [docs/SECURITY_SCOPE.md](docs/SECURITY_SCOPE.md).
Nothing from V0.7+ is pulled forward: no GPIO, I²C, UART or SPI lab tools, no other band,
no protocol database.

**Completion levels (ADR-0022, 2026-11-23).** *V0.6 complete* means **software /
RF-protocol verified**. It never means a radio transmitted or received. Every task lists
its **physical HIL evidence (deferred to V1)**, collected in ROADMAP V1 exit 12 and
`docs/bringup/v1-subghz.md`.

**Hardware (ADR-0021 §5, ADR-0022).** A CC1101 module in slot 0: EEPROM 0x50 declaring
`SUBGHZ | MOD_SPI | MOD_IRQ`, `MOD_CS` 40, GDO0 on `MOD_IRQ0` 41 (data into the chip in
asynchronous serial mode), GDO2 on `MOD_IRQ1` 42 (data out of the chip). 26 MHz crystal.
Shared SPI2 through `stark_module_spi` only.

**Fixed limits (ADR-0022 §5–6, constants, never Kconfig):** tune 433.05–434.79 MHz
only; `PATABLE` 0x60; at most 360 s of TX in any rolling 3600 s and an off-time of at
least 9× the last transmission; one transmission ≤ 2048 symbols and ≤ 2 s; one
transmission per confirmation; source is a raw capture file only.

**Validation layers.**

* **Host (Tier 1).** Pure cores: register profiles, the driver over an injected
  transport, RSSI and scan, the raw format, the decoders, the TX policy. Spec-derived
  vectors from `scripts/gen_subghz_vectors.py`, an independent Python implementation
  (`test/fake/fake_subghz_scenes.h`).
* **Host, fake CC1101.** The production service over `test/fake/fake_cc1101.c`.
* **Host UI port (Tier 4B).** The Sub-GHz app, inspected goldens.
* **Emulator, production image.** Slot 0 is "generic (bad magic)": no `SUBGHZ`, the row
  dimmed, boot unaffected.
* **Emulator, test image.** `stark_subghz_transport` substituted (fourth allowed
  substitution). Pokes: `emu_mod_slot0 = 32` puts the CC1101 module's EEPROM in slot 0
  (catalogue entry 32, appended by STARK-0601 so existing indices keep their meaning); `emu_sg_chip` (0 none, 1 CC1101 0x14, 2 wrong
  chip), `emu_sg_carrier_khz` and `emu_sg_level` (the air: one carrier and its dBm),
  `emu_sg_scene` (a scene index, played on GDO2 once per write), `emu_sg_own_rx` (feed
  GDO0 back into GDO2), `emu_sg_fault` (a `fake_cc1101_fault_t`). Integration evidence
  only.

**Exit-criteria map** (each row's V1 half is ROADMAP V1 exit 12):

| Exit criterion | V0.6 software evidence | Proven by |
| --- | --- | --- |
| 1. RSSI/scan shows our own transmitter, tracks distance | RSSI conversion vectors; scan finds the injected carrier's channel; the meter follows `emu_sg_level` | STARK-0602 |
| 2. Raw capture reproduces documented timing | Spec-derived scenes captured, saved, parsed back, measured within ±1 symbol tick and decoded | STARK-0603, STARK-0604 |
| 3. Replay triggers our own receiver | The replay leaves GDO0 symbol for symbol; `emu_sg_own_rx` captures it back within tolerance | STARK-0605 |
| 4. TX impossible without confirmation, duty cap respected | Every refusal path on the host and the test image; `PATABLE` only ever 0x60 | STARK-0605 |

**Capability bit** (adds to the V0.5 table): bit 5 `STARK_CAP_SUBGHZ`, "a CC1101-class
radio answers on a claimed slot", confirmed by `stark_subghz`. Exclusive. Unsupported
unless both `MOD_SPI` and `MOD_IRQ` are declared.

**System event id** (ARCHITECTURE §6.3): 7 `STARK_SYS_SUBGHZ` (`arg` =
`STARK_SUBGHZ_EVT_MODULE` / `_RSSI` / `_SCAN_DONE` / `_CAPTURE_DONE` / `_TX_DONE` /
`_TX_FAILED` / `_TX_REFUSED`).

**Launcher.** Sub-GHz is a Lab row after NFC: Lab header 10, IR 11, NFC 12, Sub-GHz 13,
Device header 14, Modules 15, Settings 16, Storage 17. Every pre-existing walk that
passes it gains one press; the row is dimmed on the production image, so production walks
skip it without a press.

---

## STARK-0601 — CC1101 driver: transport seam, register profiles, detection, capability

**Goal.** A CC1101 in slot 0 is claimed, identified by its own answer, configured for the
433 MHz band, and confirmed as `STARK_CAP_SUBGHZ`; anything else stays absent with a
reason. The test image has a fake CC1101.

**Layers.** L2 `components/stark_subghz/{cc1101_regs.c,cc1101_drv.c}` (pure; the driver
takes an injected `xfer`); L1 `components/stark_subghz_transport` (production:
`stark_module_spi` + RMT on the claimed IRQ lines); L3 `components/stark_subghz/stark_subghz.c`
(task, claim, events); root `main/module_bridge.c` (confirm). `stark_module`: bit 5 and
its rule.

**Files.** `components/stark_module/{include/stark_caps.h,module_desc.c,module_core.c}`,
`scripts/gen_module_vectors.py` (+ the CC1101 module entry), `test/fake/fake_module_catalog.h`,
`components/stark_subghz/*`, `components/stark_subghz_transport/*`,
`main/{module_bridge.c,stark_main.c,CMakeLists.txt,Kconfig.projbuild}`,
`test/fake/{fake_cc1101.c,fake_cc1101.h}`,
`test/emu/storage_image/{CMakeLists.txt,components/stark_subghz_transport/*}`,
`scripts/{check_emu_image.py,test_check_emu_image.py,check_layers.py,test_emu.py}`,
`test/host/{test_cc1101_regs.c,test_cc1101_drv.c,test_fake_cc1101.c,test_subghz_service.c,CMakeLists.txt}`,
`test/emu/v06-subghz-absent.toml`, `test/emu/storage/v06-detect.toml`, `docs/module-format.md`,
ARCHITECTURE §6.3, §6.9g (new), §7, §8, §10, HARDWARE §6–7.

**Transport API** (`stark_subghz_transport.h`, the only Sub-GHz code that touches SPI
or RMT):

```c
typedef int32_t subghz_sym_t;   /* µs: > 0 high (carrier on), < 0 low; |v| 1..1 000 000 */
stark_err_t stark_subghz_transport_open(const stark_module_lease_t *lease);
void        stark_subghz_transport_close(void);
stark_err_t stark_subghz_transport_xfer(const uint8_t *tx, uint8_t *rx, size_t len);
stark_err_t stark_subghz_transport_rx_start(void);              /* GDO2 → symbols */
size_t      stark_subghz_transport_rx_take(subghz_sym_t *out, size_t max, uint32_t timeout_ms);
void        stark_subghz_transport_rx_stop(void);
stark_err_t stark_subghz_transport_tx(const subghz_sym_t *s, size_t n, uint32_t timeout_ms); /* GDO0 */
```

**Register profiles** (`cc1101_regs.h`, pure): `cc1101_freq_regs(hz, out[3])` =
round(hz · 2¹⁶ / 26 MHz), `STARK_ERR_INVALID_ARG` outside 433 050 000–434 790 000;
`cc1101_rate_regs(baud, &mdmcfg4, &mdmcfg3)` for 600–50 000 Bd; presets `OOK_RX`,
`OOK_TX`, `FSK2_RX` as complete register lists (asynchronous serial mode: `PKTCTRL0` =
0x32, `IOCFG2` = 0x0D, `IOCFG0` = 0x2E for RX and 0x2D for TX, `FREND0` = 0x11 for OOK).
The `PATABLE` value is the constant `CC1101_PA_CAP` (0x60); nothing takes a power argument.

**Driver** (`cc1101_drv.h`): `cc1101_reset` (`SRES`, then `MARCSTATE` IDLE within 5 ms),
`cc1101_detect` (`PARTNUM` 0x00 and `VERSION` 0x14 or 0x04, else `STARK_ERR_NOT_FOUND`,
logging what answered), `cc1101_configure(preset, hz, baud)`, `cc1101_strobe`,
`cc1101_rssi_raw`, `cc1101_marcstate`. Every call is bounded; a chip that never reaches
the expected state gives `STARK_ERR_TIMEOUT`, never a hang.

**Service.** On `STARK_SYS_MODULE`, when a slot is `KNOWN` and declares `SUBGHZ`, claim
it (`SUBGHZ | MOD_SPI | MOD_IRQ`), open the transport, reset and detect, then
`stark_module_confirm(STARK_CAP_SUBGHZ, true)` through the bridge and publish
`STARK_SUBGHZ_EVT_MODULE`. A lost lease, an SPI error or the slot leaving: release,
unconfirm, publish. Logs: `subghz: cc1101 version 0x%02x`, `subghz: no module`,
`subghz: not a cc1101 (partnum 0x%02x version 0x%02x)`, `subghz: module lost`.
Task `stark_subghz`, static stack `CONFIG_STARK_SUBGHZ_TASK_STACK` (4096), core 0, below
the UI. No allocation after init.

**Fake CC1101** (`test/fake/fake_cc1101.c`): the status byte on every transfer;
single and burst register access (0x00–0x2E), `PATABLE` (8 bytes, records every write),
status registers 0x30–0x3D with the burst bit; strobes `SRES`, `SRX`, `STX`, `SIDLE`,
`SFRX`, `SFTX`, `SNOP` driving `MARCSTATE` (IDLE 0x01, RX 0x0D, TX 0x13); `PARTNUM`,
`VERSION` settable; RSSI = the injected air at the tuned frequency (one carrier ±50 kHz
at its level, else -110 dBm) encoded as the chip encodes it with offset 74; GDO2 plays
injected scenes while in RX, GDO0 records while in TX; `own_rx` copies the recording into
GDO2. Faults: `NO_ANSWER` (MISO all 0xFF), `STUCK` (`MARCSTATE` never changes),
`BIT_FLIP`, `SPI_ERROR`, each with a count.

Existing catalogue vectors that set bit 5 as an "unknown" bit change their expected
result under the new rule; each such change is listed in the commit.

**Host tests.** Frequency registers at both band edges and 433.92 MHz against values
from the datasheet formula computed in Python; out-of-band refused; every preset's
register list; detect with 0x14, 0x04, a wrong chip and no answer; reset timeout; every
fake fault (bounded, recovers); the service over the fake: declared without chip →
nothing confirmed; chip appears → confirmed; slot removed → unconfirmed and released.

**Emulator.** Production `v06-subghz-absent.toml`: `subghz: no module`, effective caps
without bit 5, heap ≥ 200 kB. Test image `storage/v06-detect.toml`: `emu_mod_slot0 = 32`
and `emu_sg_chip = 1` → `subghz: cc1101 version 0x14`, caps include 0x20; `emu_sg_chip
= 2` → `not a cc1101`, bit 5 withdrawn; `emu_mod_slot0 = 0` → `module lost`.
`check_emu_image.py` allows exactly four substitutions, with a negative test.

**AC.**
1. A descriptor alone never sets bit 5; only `cc1101_detect` success does (host + test image).
2. No frequency outside 433.05–434.79 MHz reaches the chip; `PATABLE` is only ever written with 0x60 (fake records).
3. Every driver call is bounded under every fake fault; ASan/UBSan clean; pure cores at 100 % lines.
4. Both emulator scenarios pass; production has no fake or simulator reference; four substitutions exactly.
5. Pre-existing scenarios and goldens pass unchanged.

**As built.** Differences from the plan, each the smallest sound choice:

* **The transport is class L3, not L1.** `stark_subghz_transport` uses `stark_module`'s
  lease and SPI device, which are L3, so an L1 component could not require them under
  `check_layers.py`. It is classed L3 with two same-layer edges (`stark_subghz_transport →
  stark_module`, `stark_subghz → stark_subghz_transport`), plus `stark_subghz →
  stark_module` and `→ stark_event`. ARCHITECTURE §10 and the script say so.
* **A fourth pure core, `subghz_svc.c`.** The service's decisions (find, claim, identify,
  configure, re-check, drop) are pure over an injected I/O table, so `test_subghz_service.c`
  runs them against the real module core, the fake 24C02 and the fake CC1101. `stark_subghz.c`
  is the thin port and task. The event handler cannot run on the service task (the UI task
  is the bus's one consumer), so the task polls the module table every 250 ms instead of
  reacting to `STARK_SYS_MODULE`.
* **The claim names the wiring bits only.** `stark_module_claim()` accepts only `MOD_SPI`
  and `MOD_IRQ`; the radio bit is checked against the table before claiming.
* **`PATABLE` is `{0x00, 0x60, 0, 0, 0, 0, 0, 0}`, written with every configuration.** OOK
  needs index 0 as the "off" level, so "only ever 0x60" is read as: no byte above the cap
  is ever written and the only non-zero value is 0x60 (the fake counts both). Writing it in
  receive presets too leaves the chip's power-on default (0xC6, about +10 dBm) overwritten
  before anything could ever transmit.
* **No transmit path at all.** `cc1101_strobe()` refuses `STX` (`STARK_ERR_NOT_SUPPORTED`)
  and `SRX` before a configuration; `stark_subghz_transport_tx()` returns
  `STARK_ERR_NOT_SUPPORTED` in production and in the test image. STARK-0605 adds both.
* **Detection also fails closed on a stuck reset.** The service identifies the chip even
  when the reset times out, so the log says what answered, but a chip whose reset never
  completes is `subghz: module not usable: timeout`, not ready.
* **A ready module is identified again every round**, so a chip swapped under a ready
  module withdraws bit 5 (two failed checks in a row, 0.5 s); a rejected module is identified
  again after 2 s, then 4 s, then every 8 s while the same rejection repeats, and a repeat
  is not logged again (found by `storage/v06-detect`: a wrong chip logged a claim every 2 s).
* **Catalogue.** Entry 32 is the CC1101 module (`0x0A01`, caps `0x38`); entry 33 is a new
  "unknown bit 6" vector (`0x80000040 | MOD_IRQ`) so the "unknown bits are listed and ignored"
  tests keep meaning. Entry 10 `unknown_bits` (`0x80000020 | MOD_IRQ`) is unchanged but now
  declares a radio without `MOD_SPI`: an unsupported combination (generic, "unsupported
  caps"). `test_module_core`/`test_module_desc` follow.
* **Pokes.** `emu_sg_chip`, `emu_sg_carrier_khz`, `emu_sg_level`, `emu_sg_own_rx` and
  `emu_sg_fault` exist now (the air, the own receiver and faults are cheap in the fake);
  `emu_sg_scene` waits for the scene catalogue of STARK-0603. The modules inspector names
  bit 5 "Sub-GHz".
* **No `gen_subghz_vectors.py` yet.** The frequency and data-rate vectors in
  `test_cc1101_regs.c` were computed in Python from the datasheet formulas and are written
  out in the test; the generator arrives with the scenes (STARK-0603).
* **Analogue register values** (`FSCAL`, `TEST`, `AGCCTRL`, the 203 kHz channel filter) are
  the datasheet's recommended 433 MHz settings; nothing in software can show they are best
  on the real board (V1).

**Security.** No TX path in this task. **Budget.** `stark_subghz` + transport static ≤
5 kB including the stack; flash ≤ 8 kB. **Physical HIL (V1).** SPI at the chosen clock,
the `CHIP_RDYn` wait on MISO after chip select, reset timing, GDO pins through RMT.

---

## STARK-0602 — RSSI meter, band scan, the Sub-GHz app

**Goal.** The Sub-GHz app shows a live RSSI meter at a chosen frequency and a scan of
the whole band, and finds the strongest channel.

**Layers.** L2 `components/stark_subghz/subghz_rssi.c` (conversion, scan state machine);
L3 service modes; `apps/app_subghz` (meter and scan views); registry.

**Rules.** dBm = (raw ≥ 128 ? (raw − 256) / 2 : raw / 2) − 74. The scan steps 25 kHz
from 433.075 to 434.775 MHz (69 channels), settles 1 ms after each retune, takes the
maximum of 4 reads, and reports the peak channel and level; one sweep takes ≤ 500 ms.
The meter samples every 50 ms. The radio is in RX only while a view is open; leaving the
app returns it to IDLE (`MARCSTATE` asserted on the fake).

**Files.** `components/stark_subghz/{subghz_rssi.c,include/subghz_rssi.h,stark_subghz.c}`,
`apps/app_subghz/*`, `main/app_registry.c`, `test/host/{test_subghz_rssi.c,test_ui_subghz.c,port/ui_port_subghz.c}`,
`test/emu/storage/v06-scan.toml`, updated walks in pre-existing scenarios.

**Host tests.** Every raw byte 0–255 to dBm; the scan state machine with an injected
reader (peak at each edge and the middle, ties, a flat floor, a read error mid-sweep);
UI goldens for meter, scan, "No Sub-GHz module", module lost while open.

**Emulator.** `storage/v06-scan.toml`: module in, open Sub-GHz, scan → `subghz: peak
433.925 MHz -40 dBm` for `emu_sg_carrier_khz = 433920`, `emu_sg_level = -40`; the meter
follows `emu_sg_level` -40 → -70 → -55 (logged); leaving → `subghz: idle`.

**AC.**
1. The scan peak is the injected carrier's channel on the host and the test image.
2. The meter tracks the injected level within 1 dB.
3. The radio is never left in RX after the app leaves.
4. Pre-existing scenario changes are row indices only, each explained.

**Security.** Receive only. **Budget.** `app_subghz` static ≤ 2 kB, flash ≤ 4 kB.
**Physical HIL (V1).** Our own transmitter at its frequency; level against distance.

**As built.** Differences from the plan, each the smallest sound choice:

* **The service hosts the measurements; no separate "modes" file.** `subghz_rssi.c` is the
  conversion, the text helpers and the scan state machine over an injected probe; the
  meter, the stop and the scan's driving live in `subghz_svc.c` next to the module checks
  they share a lock and a failure policy with. `subghz_rssi.h` is public (`include/`) because
  the app formats levels with it and because the band's edges are defined once there
  (`SUBGHZ_BAND_MIN_HZ` / `_MAX_HZ`; `cc1101_regs.h` takes `CC1101_HZ_MIN` / `_MAX` from them).
* **Public API.** `stark_subghz_meter_start(hz)`, `stark_subghz_scan_start()`,
  `stark_subghz_stop()` and `stark_subghz_status()`; `STARK_SUBGHZ_EVT_RSSI` (2) and
  `_SCAN_DONE` (3). The requests only change state under one mutex and return at once; the
  service task carries them out. `subghz_svc_step()` now returns the ms to wait (1 ms between
  scan channels, the time to the next sample while metering, 250 ms otherwise), so the task
  samples every 50 ms without polling the module table at that rate; `subghz_svc_io_t`
  gained `notify` (the event), and `test_subghz_service.c`'s initialiser follows.
* **Two driver calls, `cc1101_tune_rx()` and `cc1101_idle()`.** The scan retunes 69 times, so
  it cannot rewrite the profile each time: SIDLE, the three frequency registers in one burst,
  SRX, and a bounded wait for `MARCSTATE` RX. The band lock is still in `cc1101_freq_regs()`.
* **A scan is one sweep, and the radio is back in IDLE when it ends.** Spec: "the radio is in
  RX only while a view is open". A finished sweep has nothing more to listen to, so the service
  idles the chip first and then publishes `_SCAN_DONE`; the scan view shows the peak and a
  `Scan again` row. If the chip cannot be put in IDLE the sweep is not announced.
* **Failure policy: fail closed.** A tune, read or idle that fails is tried once more on the
  next round; two in a row drop the module exactly like a failed check (transport closed,
  capability withdrawn, `subghz: module not usable: <error>`), and it is identified again, with
  a reset, after 2 s. So a chip that never reaches IDLE or RX is never left listening and never
  trusted without a reset.
* **Events and logs are bounded.** The meter publishes `_RSSI` only when the level (half-dB
  steps) changed, and logs `subghz: rssi <dBm> dBm` only when it moved by 3 dB or more since the
  last logged level (and for the first sample after a retune), so a noisy real channel cannot
  stream log lines. `subghz: idle` is logged once the chip reports IDLE after a stop, and not
  at all when nothing was running.
* **The fake's carrier is half a scan channel wide (12.5 kHz), not 50 kHz** (STARK-0601's
  figure). With 50 kHz, a carrier at 433.920 MHz put the same level on five neighbouring
  channels and a tie went to the lowest; the spec's `peak 433.925 MHz` needs a carrier to occupy
  its own channel. `test_fake_cc1101.c` follows. Nothing about a real chip's filter (203 kHz) is
  claimed (V1).
* **The sweep's settle wait is a floor.** `io_delay()` in the target port waits one tick more
  than asked (FreeRTOS tick 1 ms), so "1 ms after each retune" is never shorter. The injected
  clock bounds the sweep: 69 channels take 2 ms each in the host test (≤ 500 ms), about 140 ms
  of waiting plus the SPI transfers on the device; V1 measures it.
* **App.** `apps/app_subghz` (Lab, `caps_required = STARK_CAP_SUBGHZ`): a home list (RSSI meter,
  Band scan), the meter (Frequency row, LEFT/RIGHT step 25 kHz and retune, clamped to the band;
  RSSI in dBm with half steps; a 12-cell bar from -110 to -30 dBm), the scan (progress notice,
  then Peak, Level and Scan again). The frequency chosen is kept until the app stops. BACK from
  a view stops the radio and returns to the home list; leaving the app stops it too. With no
  module the app says `No Sub-GHz module`; a module lost while a view is open returns it to the
  home list showing `Sub-GHz module lost` (nothing resumes by itself when the module returns).
  A scan's progress is not shown while it runs (the service publishes no progress events; a
  sweep is a fraction of a second).
* **Launcher rows and registry.** Sub-GHz sorts after NFC by title: Lab 10, IR 11, NFC 12, Sub-GHz 13, Device
  14, Modules 15, Settings 16, Storage 17. The only edits to pre-existing scenarios are the
  `menu: sel=` expectations (Modules 14 → 15, Settings 15 → 16, Storage 16 → 17) in
  `v04-nfc-absent`, `v02-settings-persist`, `storage/v02-eject`, `storage/v02-log-file` and
  `storage/v05-hotplug`; the row is dimmed on every pre-existing scenario's module state, so no
  walk gained a press. The other expected consequence of one more app is the boot log's
  registry line (`app: registry n=13 …,ir,subghz,modules,…`) in `v0-boot` and `v01-hello`. Each
  changed line is a row index or that registry line, and nothing else.
* **Not here.** `emu_sg_scene` still waits for STARK-0603's scene catalogue; capture, the raw
  format, decoders and any transmit path are untouched (`STX` is still refused, `tx()` still
  `STARK_ERR_NOT_SUPPORTED`, `PATABLE` unchanged).

---

## STARK-0603 — Capture: GDO2 symbols, raw format, save, timing view

**Goal.** A capture records the demodulated data line as timed symbols, saves it as
`captures/rf_NNNN.rf`, reads it back exactly, and shows its timing.

**Layers.** L2 `components/stark_subghz/subghz_raw.c` (format, parse, histogram);
L3 capture mode; `apps/app_subghz` capture and saved views.

**Format** (`rf` v1, text, like `.ir` and `.nfc`): `stark-subghz 1`, `freq <hz>`,
`mod ook|2fsk`, `rate <baud>`, `symbols <n>`, then symbol lines of at most 16 signed
decimal µs values. Signs alternate starting with a positive value; |v| 1..1 000 000;
n 1..2048; the total ≤ 2 s; nothing after the last symbol. Comments `#` allowed. The
parser is strict and rejects everything else with `STARK_ERR_INVALID_ARG`.

**Capture.** RX in the chosen preset; symbols until the user stops, 2048 symbols or 2 s;
leading silence dropped; adjacent same-sign symbols merged; the histogram groups
durations into ≤ 8 bins by ±20 % and shows count and mean per bin.

**Files.** `components/stark_subghz/{subghz_raw.c,include/subghz_raw.h,stark_subghz.c}`,
`apps/app_subghz/*`, `scripts/gen_subghz_vectors.py`, `scripts/test_gen_subghz_vectors.py`,
`test/fake/fake_subghz_scenes.h`, `test/host/test_subghz_raw.c`, `test/emu/storage/v06-capture.toml`,
`.github/workflows/ci.yml` (lint: `gen_subghz_vectors.py --check`).

**Host tests.** Round trip of every scene; every malformed case (sign order, zero, too
long, too many, trailing data, bad header) rejected; 10 000 seeded mutations under
ASan/UBSan; capture limits; the histogram on every scene.

**Emulator.** `storage/v06-capture.toml`: `emu_sg_scene` plays a PWM scene; capture, save
→ `subghzapp: saved rf_0001.rf (n sym)`; reopening it shows the same symbol count and
histogram means within one 1 µs tick of the scene's.

**AC.**
1. Saved and parsed symbols equal the captured ones exactly.
2. Scene timing is reproduced within ±1 µs per symbol through the production pipeline on the test image.
3. Malformed files never crash, allocate past their buffer, or partly load.
4. The parser is at 100 % lines; fuzzing clean.

**Security.** Captures are our own data; no import of third-party sets.
**Budget.** Capture buffer 2048 × 4 B static (the only large one); flash ≤ 4 kB.
**Physical HIL (V1).** A capture of our own remote against its documented timing.

**As built.** Differences from the plan, each the smallest sound choice:

* **A streaming format core and no whole-file buffer.** `subghz_raw.c` writes a file through a
  cursor-driven formatter (`subghz_raw_format()`: whole lines into any chunk of at least 200
  bytes, refusing a capture that would not read back identically) and reads it through a byte-fed
  strict parser (`subghz_raw_parser_init/feed/finish`, one 160-byte line buffer, any split of the
  input), so neither side holds the up to 19 kB of text (the plan's `subghz_raw.c` "format,
  parse, histogram" assumed a buffer; IR keeps 1.8 kB, a 2048-symbol file is ten times that).
  `subghz_raw_parse()` is the one-shot wrapper tests use. The same file also owns the capture
  rules (`subghz_cap_feed()`), the FNV-1a fingerprint, the file names and the histogram.
* **The parser also refuses a frequency outside 433.05–434.79 MHz** (docs/subghz-format.md) and
  files over 24 576 bytes; blank lines and comments are allowed anywhere. STARK-0605's policy
  still checks the band itself. ADR-0022's addendum records this and the next two readings.
* **"2 s" is the span of the kept signal**, not wall-clock time: a capture waits for a remote for
  as long as the user likes and ends at 2048 symbols or when the kept symbols add up to 2 s (the
  last one is cut to fit). A symbol is cut to 1 s, which is why a merged symbol can saturate.
* **The histogram is order-independent.** The shortest duration not yet grouped, `lo`, starts a
  bin of every duration up to 1.5 × `lo` (±20 % about 1.25 × `lo`), at most eight, ascending;
  longer ones are counted as `other` ("Longer" in the app). Mean is rounded to the nearest µs.
  Highs and lows share the histogram.
* **Service: a `CAPTURE` mode over three new transport calls.** `subghz_svc_io_t` gained
  `rx_start`, `rx_take` and `rx_stop` (so `test_subghz_service.c` and `test_subghz_measure.c`
  initialisers follow). `stark_subghz_capture_start(mod, hz, buf, cap)` configures the OOK or
  2-FSK preset at 4800 Bd, tunes, starts the receiver, and each round takes at most 128 symbols
  (waiting at most 20 ms) into `subghz_cap_feed()`. `STARK_SUBGHZ_EVT_CAPTURE` (progress, at
  most ten a second) and `_CAPTURE_DONE` (4 and 5) are published; the capture ends on
  `stark_subghz_capture_finish()`, 2048 symbols or 2 s, with the receiver stopped and the radio in
  IDLE first (a 2-FSK capture also writes the OOK profile back, which the meter and scan expect).
  Any failure is bounded and fails closed exactly like the meter's: tried again once, the second
  in a row drops the module (receiver stopped, radio idled, capability withdrawn). The status
  gained `capture_done`, `symbols` and `span_us`.
* **The capture buffer is the app's and lives on the heap.** The plan's "2048 × 4 B static"
  would be 8 kB of RAM for the life of the firmware; instead `apps/app_subghz/subghz_files.c`
  `malloc`s it when a capture starts or a file is opened and frees it when the app stops (after the
  worker is joined and the service stopped), and the service borrows it only between a start and
  the end of the capture or a stop. ADR-0022's addendum records it. Production boot heap is
  unaffected (nothing is held at boot).
* **Transport: the gap is a symbol.** A frame ends at the RMT idle threshold, whose low time the
  hardware does not report; `stark_subghz_transport_rx_take()` appends it as a 20 ms low when a
  frame ends high, or the next frame's first high would merge into the last of this one. The
  hardware path (RMT frame size 64 symbols, idle 20 ms, ping-pong re-arm) is still exercised only
  on hardware: V1 measures what a real remote's repeats look like.
* **The fake CC1101 shrank.** `fake_cc1101_scene()` keeps the caller's pointer instead of copying
  into a 8.4 kB array (the scene catalogue lives in flash), `fake_cc1101_gdo2_take()` hands a scene
  out in pieces of at most `max` (a 2400-symbol scene reaches a 128-symbol service in 19 takes;
  `test_fake_cc1101.c` follows: it used to deliver once), and the 8.4 kB recording buffer is
  allocated at the first STX. Test image boot heap: see measurements.
* **Scenes and the generator.** `scripts/gen_subghz_vectors.py` (with
  `scripts/test_gen_subghz_vectors.py` and a CI lint step) writes `test/fake/fake_subghz_scenes.h`:
  five spec-derived scenes (1 `pwm24`, 2 `ppm24` with 8 ms of leading silence, 3
  `manchester32`, 4 `dense` — 2400 symbols, 5 `slow` — 10 symbols of 300 ms) and, for each,
  what a capture must keep (symbols, µs, FNV-1a fingerprint, histogram) computed independently of
  the firmware. `emu_sg_scene` (0 none, 1…5) joins the test image's pokes (`test_emu.py`
  `POKE_VARS`); `check_emu_image.py` still allows exactly four substitutions.
* **App.** Home list: RSSI meter, Band scan, Capture, Saved. Capture opens a setup (Frequency —
  shared with the meter — and Modulation, LEFT/RIGHT, then Start; nothing is received before
  Start), then progress (symbols, time, Stop), then the result: symbols, duration, the histogram
  as rows (mean µs, count; up to 8 and "Longer"), Save and Capture again. Save writes the next
  `captures/rf_NNNN.rf` atomically on the app worker (`subghzapp: saved rf_0001.rf (192 sym) hash
  0x…`); Saved lists the newest sixteen (name and size, no per-file parse), OK reads one back
  through the strict parser (`subghzapp: opened …`, `subghzapp: hist …`) into a read-only file
  view, and a file that does not load is logged and never half-opens. BACK goes one level up
  (file → list, otherwise home, stopping the radio); a lost module returns to the home list; a
  card that goes forgets the list. Logs carry the FNV-1a fingerprint of the symbols so a
  scenario can prove the saved and re-read capture is exactly the scene.
* **Pre-existing tests touched.** `test_fake_cc1101.c` (scene pieces, above);
  `test_subghz_service.c` / `test_subghz_measure.c` (initialiser); `test_ui_subghz.c`: the
  home list has two more rows, so its four home pins (`home`, `home_after_meter`,
  `refused_retune`, `home_refused`, `home_again`) changed after inspection, and `tearDown` now
  pops the app so one failed test does not cascade. No pre-existing scenario changed.
* **Budget.** The 8 kB symbol buffer is on the heap (above). Flash: `subghz_raw.c` is 2.8 kB,
  inside the "≤ 4 kB", but with the service's capture mode and the three views the whole task
  is +7.7 kB (`stark_subghz` 4 677 → 8 356 B, `app_subghz` 1 663 → 5 670 B); static RAM
  `stark_subghz` +568 B, `app_subghz` 1 665 B (≤ 2 kB). Production boot heap 243 164 B
  (gate ≥ 200 kB), binary 474 272 B. docs/measurements.md has every figure and the evidence.
* **Not here.** Decoders (STARK-0604), the analysis view, and any transmit path: `STX` is still
  refused, `tx()` still `STARK_ERR_NOT_SUPPORTED`, `PATABLE` unchanged.

---

## STARK-0604 — Generic OOK decoders and the analysis view

**Goal.** A capture can be read as bits by generic PWM, PPM or Manchester demodulation,
with the timing that was measured.

**Layer.** L2 `components/stark_subghz/subghz_decode.c` (pure); the analysis view in
`apps/app_subghz`.

**Rules.** Split bursts on a low longer than 4× the shortest cluster. Two-cluster
classification of highs and lows. PWM: highs short/long, lows near the period remainder.
PPM: highs equal, lows short/long. Manchester: durations T and 2T. A burst is accepted at
≥ 8 bits with every symbol within ±25 % of its cluster; otherwise "unknown". Output per
burst: kind, short and long (or T) in µs, bit count ≤ 128, bits as hex. No protocol
names, no device database, no transmit path from bits (ADR-0022 §7).

**Files.** `components/stark_subghz/{subghz_decode.c,include/subghz_decode.h}`,
`scripts/gen_subghz_vectors.py` (decoder scenes), `test/host/test_subghz_decode.c`,
`apps/app_subghz/*`, `test/emu/storage/v06-decode.toml`.

**Host tests.** ≥ 20 spec-derived scenes per kind with ±10 % jitter decoding to their
bits; tolerance edges just inside and outside 25 %; noise, single pulses, mixed kinds,
empty input → "unknown"; 10 000 random captures never crash and never report > 128 bits.

**Emulator.** `storage/v06-decode.toml`: a PPM scene captured and opened → `subghzapp:
ppm short=… long=… bits=24 hex=…` matching the scene.

**AC.**
1. Every vector decodes to its bits and kind; no false decode of noise vectors.
2. The decoder is at 100 % lines; fuzzing clean.
3. The view shows the result read-only; nothing in it can transmit.

**Security.** Analysis of open, generic modulations only. **Budget.** Flash ≤ 4 kB,
no static buffers beyond 256 B. **Physical HIL (V1).** Decoding our own remote.

**As built.** Differences from the plan, each the smallest sound choice (rules in
docs/subghz-decode.md, readings recorded in ADR-0022's STARK-0604 addendum):

* **The rules were underspecified in six places; each is the conservative reading.** The shortest
  cluster that sets the 4× gap is the first histogram group with at least two members (a lone
  glitch does not turn every low into a gap; "longer than 4×" is strict). A burst drops the low
  after its last high (the gap, or a low cut by the capture's end), so pulse-distance needs its
  closing pulse and pulse-width does not check its last low. "Two clusters" means two-means
  with the long mean at least 1.5× the short; a single cluster (all bits equal, a clock) does not
  decode. Manchester reads a burst that starts on the second half of its first cell and one that
  ends on a high whose low half is the gap, and needs a 2T symbol, so at most one alignment
  reads. A burst that two kinds both accept, or that has fewer than 8 or more than 128 bits, is
  "unknown" (a burst is never truncated to 128). The conventions are the generic ones (long = 1,
  high-low = 1); the app shows what the timing says, not what a device means.
* **Output is per distinct decode, not per burst.** `subghz_decode()` fills a fixed 232-byte
  `subghz_dec_result_t`: up to eight distinct (kind, bits, data) decodes in the order first seen,
  each with its repeat count and the measured short/long (or T) µs, and counters for bursts that
  decoded, did not, or did not fit. A signal's repeats (the scenes have three or four) are one
  row, not four. `subghz_decode()` refuses (`STARK_ERR_INVALID_ARG`, nothing decoded) any input
  that is not a capture: a zero, a magnitude over 1 000 000, `INT32_MIN`, broken alternation, a
  low first, more than 2048 symbols.
* **Vectors and the independent reference.** `scripts/gen_subghz_vectors.py` gained `ref_decode()`
  (lists and integer arithmetic where the firmware streams; written from the rules, not the C)
  and the decoder vectors in `test/fake/fake_subghz_decode_vectors.h`, host tests only so the
  test image carries none of it (185 kB of text): 24 jittered (±10 %) captures per kind from 8 to
  128 bits, three exact ones, 28 tolerance edges, the 7/8 and 128/129-bit limits of every kind,
  Manchester starts and ends of both parities, 16 noise captures and the other negatives, two
  kinds in one capture, ten distinct bursts (more than a result keeps), an ambiguous burst and 48
  mutated captures. Every vector's expectation is built from the bits it was made of and
  generation fails unless the reference agrees; the firmware's result, including the measured
  clusters to the µs, is then compared with the reference's. "Just inside and outside 25 %" is 15
  permille either side of where the reference first refuses the burst: an outlier moves its own
  cluster's mean (12 to 25 members), so the edge is at 1.26–1.29×, not exactly 1.25×.
* **App.** The Decode row is the last row of a finished capture (after Capture again, so the
  selection still starts on Save) and the first row of a saved file's view. It opens
  `SGAPP_DECODE`: bursts decoded/total, Unknown, then for each of the first four distinct decodes
  its kind, bits and repeats, its hex (16 digits a row) with `short/long µs` beside it, and
  "Not shown +n"; the log lists every distinct decode (`subghzapp: ppm short=400 long=1200
  bits=24 hex=5a3cc3 x4`, Manchester `t=500`). Every row is selectable though none acts, because a
  menu scrolls only to rows it can select. BACK returns to the capture or the file. Nothing in it
  can transmit: the app has no transmit call to make (`STX` is still refused). `app_subghz`
  gained 241 B of static RAM (the 232-byte result) and no other buffer.
* **Pre-existing tests touched.** `test_ui_subghz.c`: five pins changed after inspection because
  a row was added (`cap_done`, `cap_done_empty`, `cap_saved`, `cap_save_failed`, `file_view`),
  and the step "OK on the file view activates nothing" became "OK opens its one selectable row,
  Decode" (then BACK twice; the list's own pin is unchanged). No scenario changed.
* **Emulator.** `storage/v06-decode.toml` captures the pulse-distance scene, opens Decode, saves,
  reopens the file from Saved and decodes it again: both readings are the scene's. The pulse-width
  and Manchester scenes are decoded on the host only (`test_subghz_decode`, `test_ui_subghz`):
  the emulator costs 11–16 s of wall time per emulated second. 25 s of emulated time, a little over the 20 s
  guideline, like `v06-capture`.
* **Budget.** Flash: `stark_subghz` +1 938 B (≤ 4 kB), `app_subghz` +1 047 B. Static RAM: none in
  the decoder; the app's 232-byte result is the only new static buffer (≤ 256 B). Stack: about
  340 B for `subghz_decode()` and its callee on the UI task. Production boot heap 242 924 B (gate
  ≥ 200 kB), test image 239 476 B, binary 477 712 B. docs/measurements.md has every figure.
* **Not here.** Replay and any transmit path (STARK-0605). Physical HIL: decoding our own
  remote (V1).

---

## STARK-0605 — Gated replay of our own captures

**Goal.** A saved capture can be sent once, after an explicit confirmation, within the
fixed limits, logged; every other attempt is refused with a reason.

**Layers.** L2 `components/stark_subghz/subghz_txpolicy.c` (pure, injected clock); L3 TX
mode; `apps/app_subghz` replay dialog.

**Policy** (ADR-0022 §6, checked when the dialog opens and again when OK is pressed):
in band; ≤ 2048 symbols; ≤ 2 s; rolling 3600 s budget of 360 s; off-time ≥ 9× the last
transmission. Refusals: `subghz: tx refused: <band|length|duration|budget|offtime|file|no module|busy>`.
The dialog text: `Send <file>? <freq> MHz, <ms> ms, <n> symbols. Own devices only.`
Cancel sends nothing. OK sends exactly once. TX: configure `OOK_TX`, `PATABLE` 0x60,
`STX`, symbols on GDO0, `SIDLE`, then back to the previous mode. Logged
`subghz: tx rf_0001.rf 433920000 Hz 64 sym 52 ms` to the console and the log file.

**Files.** `components/stark_subghz/{subghz_txpolicy.c,include/subghz_txpolicy.h,stark_subghz.c}`,
`apps/app_subghz/*`, `test/host/{test_subghz_txpolicy.c,test_subghz_tx.c,test_ui_subghz.c}`,
`test/emu/storage/v06-replay.toml`.

**Host tests.** Every refusal reason, budget arithmetic across the window edge, the
off-time rule, clock wrap, a failure mid-transmission (counts against the budget, logged,
radio back to IDLE), the fake's `PATABLE` record holds only 0x60, no transmission
without OK, one transmission per OK.

**Emulator.** `storage/v06-replay.toml`: capture a scene, save, open, Replay → dialog;
BACK → `tx cancelled`, nothing recorded on GDO0; OK → `subghz: tx …`; with
`emu_sg_own_rx = 1` the transmission is captured back and matches within ±1 µs per
symbol; an immediate second OK → `tx refused: offtime`.

**AC.**
1. No GDO0 symbol without a confirmation (host and test image).
2. Every policy limit is enforced at its exact boundary; none is configurable.
3. The replay leaves GDO0 equal to the file and the fake's own receiver gets it back.
4. Every transmission and refusal is logged.

**Security.** ADR-0022 §6 in full; SECURITY_SCOPE §3 non-features stay absent.
**Budget.** Flash ≤ 4 kB. **Physical HIL (V1).** Our own receiver triggered; power and
on-air time on a spectrum analyser.

**As built.** Differences from the plan and the readings the spec left open, each the smallest
sound choice (ADR-0022's STARK-0605 addendum records them):

* **The policy is `subghz_txpolicy.{c,h}`** (pure, injected clock, 100 % lines, public header
  because the app shows its numbers): the limits are constants, `subghz_txpolicy_check()` reports
  the first broken limit in the order band, length, duration, budget, off-time, and
  `subghz_txpolicy_record()` charges an attempt. The refusal reasons are the spec's plus `file`
  (not an OOK capture, or its symbols changed since the confirmation), `no module` and `busy`; the
  log text is `subghz: tx refused: <reason>` exactly.
* **The duty window is RAM and starts with the longest off-time running.** The ADR said "starts
  empty at boot"; the task asked that a boot not reopen more than a fresh window. A boot (the start
  of the service) therefore begins with an 18 s off-time (9 × the longest transmission) already
  running: a reboot cannot dodge the off-time rule, and because the off-time alone holds the duty
  at 10 %, power-cycling cannot exceed the cap. The first Replay is refused as `offtime` for the
  first 18 s after boot; the test image shows it (`v06-replay`). The window lives in the service, so
  unplugging and replugging the radio does not reset it. The ledger is 192 entries (1.5 kB of
  static RAM), exact up to 192 transmissions an hour (180 × 2 s fill the budget), conservative
  beyond (the two oldest merge). Time is a wrapping `uint32` ms clock and every comparison is a
  difference; a clock that steps back only makes the policy stricter.
* **Accounting.** A transmission is charged its signal rounded up to a ms. An attempt that
  reached the radio is charged in full whether it succeeded, failed or timed out, and its end is
  the later of the planned and the real end; a refusal is not charged. A transmission leaves the
  window exactly 3600 s after it ended; the budget is spent at exactly 360 000 ms.
* **`cc1101_tx_start()` is the only way into TX** (`cc1101_strobe()` still refuses `STX`). It
  needs the `OOK_TX` profile at that very frequency, re-checks the band, reads `FREQ2..0` and
  `PATABLE` back from the chip (`STARK_ERR_IO` on any difference), sends `STX` and waits (bounded)
  for `MARCSTATE` TX. The driver remembers the preset and frequency it configured.
* **Four checks, then the line.** The app's `stark_subghz_tx_check()` when Replay is chosen (it
  shows the file, `433.920 MHz, 202 ms, 192 symbols`, the duty left and "Own devices only";
  refusals are alerts with the reason, the wait for an off-time included), `stark_subghz_tx_start()`
  on OK (checks again and refuses unless the symbols still hash to what was shown), the service
  task's own check when it carries the request out, and the chip read-back; the transport enforces
  1–2048 symbols, 2 s and its own timeout whoever calls it (`stark_subghz_tx_ok()`, shared with the
  test transport). Numbers are recomputed from the symbols every time.
* **One confirmation, one attempt.** The request is consumed before the radio is touched; nothing
  retries a failure; `stop()`, any other request or a lost module drops one that has not started.
  The attempt is `OOK_TX` (the file's rate), read-back, `STX`, the symbols on GDO0 with a timeout of
  the signal plus 100 ms, then `SIDLE` and the receive profile back on every outcome; a chip that
  cannot be shown IDLE afterwards is dropped like any failed module. Only `mod ook` files are
  sent: a 2-FSK capture is `file`.
* **The service mutex is held for the transmission** (at most 2.1 s). The capture buffer belongs
  to the app and is freed on exit, so `stop()` must not run while symbols are read from it; the app
  therefore swallows every key while a transmission runs, and only closing the app waits. The
  alternative (release around the transport call and copy 8 kB) was rejected.
* **App.** The file view gained a Replay row after Decode (a freshly made capture has no Replay:
  only a file read back through the strict parser can be sent). The send state redraws the view
  (`sending...`, then `sent`, `failed` or `refused` as the row's value); after the result the app
  calls `stop()` so the status returns to idle. The dialog title is `Send rf_0001.rf?`. `sgsend_*`
  is `apps/app_subghz/subghz_send.c`, modelled on `ir_send.c`.
* **Production transport.** `stark_subghz_transport_tx()` creates an RMT transmit channel on the
  lease's GDO0 for one transmission (a streaming simple encoder, durations over 15 bits split, the
  line ending low), deletes it after every outcome, and is exercised only on hardware (V1), like
  the receive path. GDO0 is not touched at any other time.
* **Test image.** The fake transport's `tx` waits out the on-air time, refuses what
  `stark_subghz_tx_ok()` refuses and a symbol that arrives while the fake chip is not in TX;
  the fake counts symbols carried and refused on GDO0 (`gdo0_symbols`, `gdo0_refused`). No fifth
  substitution (`check_emu_image.py` still allows exactly four). `emu_sg_own_rx` and the existing
  pokes are all `v06-replay` needs.
* **Pre-existing tests touched.** The three service-test initialisers gained the two new I/O
  members (`NULL`); `test_cc1101_drv.c` renamed `test_transmit_is_not_available_in_this_task` to
  `test_stx_is_never_a_generic_strobe` (same assertions); `test_ui_subghz.c`: the `file_view` pin
  changed after inspection (a Replay row under Decode). No scenario changed.
* **Host evidence (AC 1–4).** `test_subghz_txpolicy` (20 tests: every limit at its exact boundary,
  the refusal order, the boot lock, the window edge to the millisecond, off-time for seven
  durations, failed attempts, a wrapping and a backward clock, a full ledger, the transport
  limits); `test_subghz_tx` (30 tests over the real service and the fake: the file sent once and
  recorded exactly, every refusal with nothing on GDO0, the transmit-path checks, a failure at
  every one of the 92 transfers of a send and a bus dead from every transfer on, a stuck chip, a hot or
  corrupted `PATABLE` and a retuned chip read back before `STX`, pending requests dropped, the
  window across a lost module and a clock wrap, and a greedy sender asking every 250 ms for two
  hours whose accepted transmissions an independent checker holds to 360 s in any hour and nine
  times each transmission between two); `test_cc1101_drv` (+4); `test_ui_subghz` (+6, nine new
  pins inspected). Pure cores at 100 % lines; ASan and UBSan clean.
* **Emulator.** `storage/v06-replay` (31 s of virtual time): a capture saved and opened; the first
  Replay, 16 s after boot, is refused for the boot lock (`subghz: tx refused: offtime`, an alert);
  after the lock the dialog opens, BACK logs `tx cancelled` and nothing reaches GDO0; OK logs
  exactly one `subghz: tx rf_0001.rf 433920000 Hz 192 sym 202 ms` and `sent`; an immediate second
  Replay is refused for the off-time; with `emu_sg_own_rx = 1` a Capture then receives 192 symbols
  with the file's own fingerprint `0x78a82ac5`, so the transmission was the file exactly (every
  symbol to the µs). `forbid_between` and `forbid_after` rules assert nothing was sent before the
  confirmation and that the transmission line appears once.
* **Budget.** Flash +5 504 B in the image (spec ≤ 4 kB): `stark_subghz` +2 062 B (the policy,
  the transmit path and `cc1101_tx_start`), `app_subghz` +1 081 B, the transport and the rest
  +2.3 kB, mostly strings; static RAM `stark_subghz` +1 616 B (the 1 536-byte ledger). Production
  boot heap 240 732 B (gate ≥ 200 kB), test image 237 812 B, binary 483 216 B. docs/measurements.md
  has every figure.
* **Not here.** The V0.6 exit, soak and the V1 checklist (STARK-0606). Physical HIL: our own
  receiver triggered by a replay; power and on-air time on a spectrum analyser (V1).

---

## STARK-0606 — V0.6 exit: soak, measurements, V1 Sub-GHz checklist

**Goal.** The software halves are proven end to end and measured; the physical halves
are written down as blank V1 checks.

**Files.** `test/emu/soak/v06-soak.toml` (60 s, test image: detect, meter, scan,
capture, save, decode, a refused and an accepted replay, module lost and back; drops 0,
heap Δ ≤ 1 kB), `.github/workflows/ci.yml` (soak step), `docs/bringup/v1-subghz.md`,
`docs/VALIDATION.md` §3.9, `docs/measurements.md`, `ROADMAP.md` (status), `README.md`,
`TESTING.md`.

**AC.**
1. Every exit criterion's software half has its evidence named in measurements.
2. `docs/bringup/v1-subghz.md` lists every physical half as a blank check.
3. Production boot heap ≥ 200 kB; heap, binary, static RAM, flash and stack peaks recorded with deltas from V0.5 (250 344 B, 456 656 B).
4. The soak passes in CI.

**Security.** None new. **Physical HIL.** The whole of `docs/bringup/v1-subghz.md`.

---

**As built.** Differences from the plan, each the smallest sound choice (ADR-0022's STARK-0606
addendum records the readings):

* **The soak is two passes of 25 s, in `test/emu/soak/v06-soak.toml` (62.5 s of virtual time,
  like v04 and v05).** One pass cannot be shorter than about 25 s: the first transmission waits for
  the 18 s boot lock. Each pass is detect (the first by a poke, the second by the replug), the RSSI
  meter (−40, −70, −55 dBm), the module pulled and plugged back in view (the app falls to its home
  list; the chip is claimed and identified again), the band scan (`peak 433.925 MHz -55 dBm`), a
  capture of the pulse-width scene, its save (`rf_0001.rf`, `rf_0002.rf`), the saved file read back
  and decoded (`pwm short=400 long=1200 bits=24 hex=a5c3e1 x4`), one confirmed replay and a second
  replay at once, refused for the off-time (the alert is dismissed), then the launcher. The
  `expect` list is the whole sequence in order, twice; `forbid_between` and `forbid_after` pin one
  transmission per confirmation and none before it; every other refusal reason (`band`, `length`,
  `duration`, `budget`, `file`, `busy`, `no module`) and every failure line is forbidden. Gates are
  the earlier soaks': `drops=0` and first-versus-last root heap within 1 kB.
* **One edit to the test fake, and none to production.** The first heap gate compares a line taken
  at 1 s with the last, and the fake CC1101 allocated its 8.4 kB recording of GDO0 at the first
  `STX` and kept it: an 8.4 kB "leak" that is the fake's, not the firmware's. The test image's
  transport now calls `fake_cc1101_gdo0_release()` (new, with a host test) after a transmission
  when `emu_sg_own_rx` is 0, so nothing is held when nothing listens; with the own receiver on
  (`storage/v06-replay`) the recording stays, because the next capture plays it. No firmware
  source, scenario or production heap figure changed (binary 483 216 B, the same as STARK-0605).
* **Stack peak measured.** 0601 recorded the stack's size, never its use. A fill-pattern dump after
  the soak (method in docs/measurements.md): `stark_subghz` peaks at 1 600 of 4 096 B (2 496 B never
  touched), so the 4 096 B Kconfig default stays: it is not cut, because V1 may show a deeper
  path (check 28 of the bring-up). The app worker peaks at 2 484 of 4 096 B, the module task at
  1 472 of 2 560 B.
* **`docs/bringup/v1-subghz.md` is 28 blank checks**, each with how, a pass criterion and an empty
  result and evidence column: wiring, descriptor, chip identification, SPI signal, `CHIP_RDYn` and
  reset timing, a wrong or absent chip, hot-plug, shared SPI, supply (1–9); RSSI floor, against a
  known level, our own transmitter at five distances, the scan (10–13); capture timing, 2-FSK,
  decode of our own remote, capture limits (14–17); receive never transmits, transmit refusals on
  silicon (18–19); the RMT transmit path on GDO0 and its 20 ms frame-end counterpart on receive,
  power at `PATABLE` 0x60, on-air time and duty, spurious emissions, replay triggering our own
  receiver, boot lock, antenna, frame rate and stack on silicon (20–28). It is lab- and
  own-equipment-only, transmits into a dummy load except in checks 24 and 26, and stops on any carrier without
  a log line. The pass threshold for conducted power (+3 dBm) is mine; ADR-0022's addendum records
  why.
* **Docs.** ROADMAP V0.6 is "complete (software / RF-protocol-verified)" with V1 exit 12 pointing at
  the checklist; VALIDATION §3.9 (new), README, TESTING (the V0.6 rows and the soak step in the
  CI job's description), `.github/workflows/ci.yml` (the soak step), and measurements (the V0.6
  figures, the exit-criteria table and eight blank V1 rows).
* **Evidence.** AC 1: docs/measurements.md "V0.6 exit criteria" names, per criterion, the host
  tests and scenarios. AC 2: 28 checks in the bring-up. AC 3: production boot heap, binary, static
  RAM, flash and the three stack peaks, each with its delta from V0.5 (250 344 B, 456 656 B).
  AC 4: `soak/v06-soak` passes (525 s of wall time), and is wired into the `esp-emulator-soak` job.
* **Not here.** Anything physical; every row of `docs/bringup/v1-subghz.md` is blank.

---

# V0.7 — diagnostics & lab tools

**Scope source:** [ROADMAP.md](ROADMAP.md) "V0.7", [docs/SECURITY_SCOPE.md](docs/SECURITY_SCOPE.md) §2 and §4.6,
and ADR-0023. Nothing from V0.8+ or V1 is pulled forward: no USB bridge, no lab header,
no second UART, no other module type, no scripting.

**Completion levels (ADR-0023, 2026-11-23).** *V0.7 complete* means **software /
lab-protocol verified**. It never means a pad was driven, a wire was measured or a real
peripheral answered. Every task lists its **physical HIL evidence (deferred to V1)**,
collected in ROADMAP V1 exit 13 and `docs/bringup/v1-labtools.md`.

**Hardware (HARDWARE §2.4, ADR-0023 §3).** Offered pins: `LAB` 38 and 39 always; `SLOT`
40, 41, 42 only while slot 0 reads `ABSENT`; every other GPIO is `RESERVED` and is never
offered. Shared I²C on 1 and 2, shared SPI2 only through `stark_module_spi` on a leased
slot. 3.3 V logic only.

**Fixed limits (ADR-0023 §3–7, constants, never Kconfig):**

| Area | Limit |
| --- | --- |
| Pins | weakest drive strength; output, PWM and pulse need an arm after a confirmation; read-back after every drive, hi-Z on a mismatch; hi-Z and no pull on exit, withdrawal and failure |
| PWM | LEDC channel 2, 100 Hz to 40 kHz, duty 0 to 100 % in 1 % steps; one output at a time |
| Pulse | 10 µs, 100 µs, 1 ms, 10 ms, 100 ms, 1 s; one pulse per key press |
| Measurement | 1 Hz to 50 kHz; 1024-edge ring; window 10 ms to 4 s; frequency ±0.5 % to 10 kHz and ±2 % to 50 kHz, duty ±2 points to 10 kHz and ±5 to 50 kHz (the host proves arithmetic and bounds; real accuracy is V1) |
| I²C | scan 0x08 to 0x77 address-only, 5 ms per probe; 100 or 400 kHz; read 1 to 16 bytes; dump 256 bytes after a confirm; write 1 to 8 bytes, each confirmed; module EEPROM addresses and the PN532 (while NFC is confirmed) never written; at most 48 hints |
| SPI | only a leased slot declaring `MOD_SPI` and no function bit; 1 to 32 bytes; 100 kHz to 4 MHz; mode 0 to 3; one transaction per confirmation |
| UART | UART1, 38/39; 1 200 to 921 600 Bd from a list; 8N1 8E1 8O1 8N2 7E1; 4 kB ring; send 1 to 32 bytes, one per key press; log ≤ 1 MiB per file |
| Self-test | RAM block ≤ 32 kB and free heap never below 128 kB; flash read-only; report ≤ 16 kB |

**Validation layers.**

* **Host (Tier 1).** Pure cores: the pin offer and arm, the measurement, the I²C rules and
  hints, the UART ring, auto-baud, loop check and formatting, the SPI rules, the self-test
  core and the report. Spec-derived vectors from `scripts/gen_lab_vectors.py`, an independent
  Python implementation (`test/fake/fake_lab_vectors.h`).
* **Host, fake lab.** The production services over `test/fake/fake_lab.c`: pads with an
  external source and wires, an I²C bus of five known devices, SPI devices, a UART peer, and
  faults. The host `stark_hal` fake gains the pad calls.
* **Host UI port (Tier 4B).** Each app, inspected goldens.
* **Emulator, production image.** The real transport and drivers on esp-emu 0.44.0: the I²C
  app finds exactly 0x50 and reads zeros, a write to it is refused, the GPIO app offers
  exactly 38 and 39 and a pull-up read of an unconnected pin is high, boot and heap unaffected;
  UART through `--uart1-tcp` only if the STARK-0705 probe passes.
* **Emulator, test image.** `stark_lab_transport` substituted (the fifth and last allowed
  substitution). Integration evidence only.

**Test-image pokes** (`scripts/test_emu.py` `POKE_VARS`, added by the task that needs them):
`emu_lab_ext_pin`, `emu_lab_ext_mode` (0 none, 1 high, 2 low, 3 square wave),
`emu_lab_ext_hz`, `emu_lab_ext_duty` (an external source on one pad); `emu_lab_wire`
(`a * 64 + b`, 0 none: pad a's output or PWM appears on pad b); `emu_lab_i2c_devs` (a bitmask
over the five catalogue devices), `emu_lab_i2c_fault`; `emu_lab_uart` (0 silent, 1 TX looped
to RX, 2 echo peer, 3 a stream scene), `emu_lab_uart_baud` (the peer's baud: a mismatch of
more than 3 % delivers framing errors), `emu_lab_uart_fmt`; `emu_lab_spi` (0 none, 1 JEDEC
flash, 2 echo); `emu_lab_fault` (a `fake_lab_fault_t`). The module poke `emu_mod_slot0 = 34`
puts the SPI breakout in slot 0 (catalogue entry 34, appended so existing indices keep
their meaning).

**Exit-criteria map** (each row's V1 half is ROADMAP V1 exit 13):

| Exit criterion | V0.7 software evidence | Proven by |
| --- | --- | --- |
| 1. I²C scan finds devices at the expected addresses | five fake devices found exactly; production image finds 0x50 only | STARK-0704 |
| 2. UART bridge round-trips at 115200 | the 64-byte loop pattern, every baud and format, mismatch reported; auto-baud | STARK-0705 |
| 3. Reserved pins cannot be configured | every GPIO -1 to 64 against every call; arm; hot-plug withdrawal; EEPROM write and radio-slot refusals | STARK-0701, 0702, 0704, 0706 |
| 4. Frequency and duty measurement | synthetic edge sets within tolerance; a PWM wired to a pad reads back (host, ADR-0023 0703 addendum 10); an external source measured through the app (test image) | STARK-0703 |
| 5. Self-test and export | every check passes and fails on injection; attested never `pass`; the report | STARK-0707 |

**System event ids** (ARCHITECTURE §6.3): 8 `STARK_SYS_LAB` (`arg` = `STARK_LAB_EVT_PINS` /
`_MEASURE_DONE` / `_SCAN_DONE` / `_UART_DATA` / `_UART_ERROR` / `_SPI_DONE`); 9
`STARK_SYS_SELFTEST` (`arg` = `STARK_SELFTEST_EVT_STEP` / `_DONE`). No capability bit is
added (ADR-0023 §2, §6).

**Launcher.** Today: Lab header 10, IR 11, NFC 12, Sub-GHz 13, Device header 14, Modules
15, Settings 16, Storage 17. None of the new rows is capability gated, so none is dimmed and
every pre-existing walk that passes a new row gains one press (unlike V0.6). Rows are
re-derived and listed by each task; the end state after STARK-0707 is: System header 0,
About 1, Diagnostics 2, Self-Test 3, Tests header 4, App Test 5, Buzzer Test 6, Display Test
7, Input Test 8, Examples header 9, Hello 10, Lab header 11, GPIO 12, I2C 13, IR 14, NFC 15,
SPI 16, Sub-GHz 17, UART 18, Device header 19, Modules 20, Settings 21, Storage 22. The row
order comes from `app_catalog_sort()` (categories by the registry, titles by `strcmp`).

**Budget summary (ADR-0023 §10).** Production boot heap now 240 732 B; the total V0.7
cost is at most 16 kB (closing figure ≥ 224 kB, gate ≥ 200 kB); binary now 483 216 B,
ceiling +52 kB (restated at the exit to +90 kB, ADR-0023 0708 addendum); test image boot heap now 237 812 B. Per-task limits are below. No new
FreeRTOS task is added by any V0.7 task.

---

## STARK-0701 — Pin safety, the lab transport seam, the fifth substitution

**Goal.** One place decides which pins a lab tool may touch, every pin call is checked
against it, and the test image has a fake pad model. No app yet: the first user is
STARK-0702. The behaviours the emulator is said to model are probed and recorded.

**Layers.** L0 `components/stark_board` (pin classes, `lab_uart_*`, validation); L1
`components/stark_hal` (pad calls, host fake); L3 `components/stark_lab_transport`
(production wrapper over `stark_hal`; pads group only in this task); L2 + L3
`components/stark_lab` (`lab_pins.c` pure, `stark_lab.c` service); root
`main/stark_main.c` (boot log).

**Files.** `components/stark_board/{include/stark_board.h,board_devkitc1.c,stark_board.c}`,
`components/stark_hal/{include/stark_hal.h,stark_hal_esp.c}`,
`test/host/support/stark_hal_host.c` (+ control header),
`components/stark_lab/{CMakeLists.txt,Kconfig.stark,lab_pins.c,lab_pins.h,stark_lab.c,include/stark_lab.h}`,
`components/stark_lab_transport/{CMakeLists.txt,include/stark_lab_transport.h,lab_transport_hal.c}`,
`test/fake/{fake_lab.c,fake_lab.h}`,
`test/emu/storage_image/{CMakeLists.txt,components/stark_lab_transport/*}`,
`scripts/{check_emu_image.py,test_check_emu_image.py,check_layers.py,test_emu.py}`,
`test/host/{test_board_pins.c,test_lab_pins.c,test_fake_lab.c,test_lab_service.c,CMakeLists.txt}`,
`test/emu/v07-lab-boot.toml`, `test/emu/storage/v07-pins.toml`, `docs/VALIDATION.md` §2
(probe rows), ARCHITECTURE §6.1, §6.2, §6.9h (new), §10, HARDWARE §2.4 (as planned).

**Board API** (`stark_board.h`):

```c
typedef enum { STARK_PIN_RESERVED, STARK_PIN_LAB, STARK_PIN_SLOT } stark_pin_class_t;
/* RESERVED for every number the table does not offer, including < 0 and > 48.
   For SLOT, *slot is the module slot (0..1); otherwise -1. */
stark_pin_class_t stark_board_pin_class(int gpio, int *slot);
/* The offer table, in the order lab_uart_tx, lab_uart_rx, then each slot's cs, irq0, irq1
   (-1 lines omitted): at most 8 entries; `name` is "LAB_UART_TX", "SUBGHZ_CS", … */
size_t stark_board_lab_pins(const stark_board_lab_pin_t **out);
```

`stark_board_pins_t` gains `lab_uart_tx` (38) and `lab_uart_rx` (39). The class table is
derived from the struct (`lab_uart_*` and `module[i].cs/irq0/irq1`), so no number is
written twice. `stark_board_validate()` counts the two new pins for collisions and range.

**HAL API** (`stark_hal.h`, host-includable, no ESP-IDF headers):

```c
typedef enum { STARK_HAL_PULL_NONE, STARK_HAL_PULL_UP, STARK_HAL_PULL_DOWN } stark_hal_pull_t;
/* Input, optional pull, input buffer on. */
stark_err_t stark_hal_gpio_config_in(int pin, stark_hal_pull_t pull);
/* Output with the weakest drive strength and the input buffer left on, so the level can be read back. */
stark_err_t stark_hal_gpio_config_out_weak(int pin, bool initial);
/* Input, no pull, interrupts off: the pad is released. */
stark_err_t stark_hal_gpio_hiz(int pin);
```

**Lab service API** (`stark_lab.h`, L3):

```c
typedef struct { int pin; const char *name; stark_pin_class_t cls; bool offered; bool held; } stark_lab_pin_t;
size_t      stark_lab_pins(stark_lab_pin_t *out, size_t max);  /* the whole table, offered flag as of now */
stark_err_t stark_lab_acquire(int pin, const char *owner);     /* NOT_SUPPORTED: not offered; BUSY: held */
void        stark_lab_release(int pin);                        /* hi-Z, arm cleared; any task */
void        stark_lab_release_all(void);
stark_err_t stark_lab_arm(int pin);                            /* after the app's confirm; STATE if not held */
stark_err_t stark_lab_input(int pin, stark_lab_pull_t pull);
stark_err_t stark_lab_read(int pin, bool *level);
stark_err_t stark_lab_state(int pin, stark_lab_pinstate_t *st); /* FLOATING / HIGH / LOW: each pull for 2 ms */
stark_err_t stark_lab_write(int pin, bool level);              /* STATE unless armed; contention → hi-Z, STARK_ERR_IO */
void        stark_lab_refresh(void);                           /* recompute the offer; withdraw and hi-Z lost pins */
```

**Rules.** The offer is: `LAB` always; `SLOT` when `stark_module_list()` shows that slot
`ABSENT` and no lease holds it; everything else never. Every call checks the offer first
and then the lease (`stark_lab_acquire`); a pin that is not offered returns
`STARK_ERR_NOT_SUPPORTED` before any hardware is touched, from the service and again from
the transport. `stark_lab_refresh()` runs from the apps on `STARK_SYS_MODULE`: it withdraws
every held pin that is no longer offered (hi-Z first, then a `lab: pin <n> withdrawn
(slot <s>)` log line and `STARK_LAB_EVT_PINS`). One mutex guards the table; no task, no
allocation after init. The contention check: after `stark_lab_write()` the service waits 1 ms
and reads the pad back; a mismatch puts the pin in hi-Z, logs `lab: contention pin <n>` and
returns `STARK_ERR_IO`.

**Transport API** (`stark_lab_transport.h`, pads group; later tasks append):

```c
stark_err_t stark_lab_transport_open(void);
void        stark_lab_transport_close(void);
stark_err_t stark_lab_transport_pad_in(int pin, uint8_t pull);          /* 0 none, 1 up, 2 down */
stark_err_t stark_lab_transport_pad_out(int pin, bool level);           /* weak drive, read-back enabled */
stark_err_t stark_lab_transport_pad_read(int pin, bool *level);
stark_err_t stark_lab_transport_pad_hiz(int pin);
```

Production calls `stark_hal_gpio_*` and re-checks the class with `stark_board_pin_class()`.
The fake (`fake_lab.c`) models each pad as hi-Z, input with a pull, or output with a level,
and an **external source** (none, high, low, square wave) set by the harness: an input reads
the external level when one is driving and else the pull (floating without a pull reads
low); an output reads back the external level when one is driving against it (contention),
else its own. `fake_lab_wire(a, b)` makes pad a's output the external source of pad b.
Faults (`fake_lab_fault_t`): `PAD_STUCK_LOW`, `PAD_STUCK_HIGH`, `CONFIG_ERROR`, each with a
count.

**Boot.** `stark_lab_init()` logs `lab: pins <list of offered pins>` after the module
table is first read (production image: `lab: pins 38 39`).

**Probes (recorded, not asserted).** A throwaway build on the production image records in
docs/VALIDATION.md §2 whether esp-emu 0.44.0: reads an output pad back as an input
(`GPIO_MODE_INPUT_OUTPUT`), reads a pull-down as low, delivers a GPIO interrupt when
software toggles another pad, and routes LEDC to a pad that is then read. Each outcome is a
row; none is an acceptance criterion, and a "no" means that behaviour stays host- and
test-image-only.

**Host tests.** `test_board_pins.c`: the class of every number from -1 to 64 (only 38, 39,
40, 41, 42 are not `RESERVED`; slot 1 gives none; the table has five entries); the table is
derived from the struct (changing a pin in a test struct moves the class); `validate` with
the new fields. `test_lab_pins.c`: for every GPIO number from -1 to 64 and every service
call, anything not offered returns `STARK_ERR_NOT_SUPPORTED` and touches nothing (the fake
counts calls); the offer with slot 0 in each of `ABSENT`, `GENERIC`, `KNOWN`, `CONFLICT` and
leased; acquire, busy, release; `write` before `arm` is `STARK_ERR_STATE`; the arm is cleared
by release, withdrawal and `release_all`; the state probe on floating, pulled and driven pads;
contention detected, pin in hi-Z, error; a fault mid-sequence leaves the pin hi-Z; a hot-plug
withdrawal while an output is high. `test_fake_lab.c`: the pad model, wires and faults.
ASan/UBSan clean.

**Emulator.** Production `v07-lab-boot.toml`: `lab: pins 38 39`, heap ≥ 200 kB, no panic.
Test image `storage/v07-pins.toml`: slot 0 empty → `lab: pins 38 39 40 41 42`;
`emu_mod_slot0 = 32` → `lab: pin 40 withdrawn (slot 0)` (and 41, 42), offer `38 39`;
`emu_mod_slot0 = 0` → offered again. `check_emu_image.py` allows exactly five substitutions
(`stark_storage_medium`, `stark_nfc_transport`, `stark_module_transport`,
`stark_subghz_transport`, `stark_lab_transport`) with a negative test; `check_layers.py`
and ARCHITECTURE §10 classify `stark_lab_transport` (L3, a port, edge `→ stark_module` later)
and `stark_lab` (L3, cores L2) with the edges `stark_lab → stark_event`, `stark_lab →
stark_module`, `stark_lab → stark_lab_transport`.

**AC.**
1. No GPIO number other than the offered ones is accepted by any call, from the service or the transport, in any mode (host sweep, ASan/UBSan clean).
2. A `SLOT` pin is offered only while its slot is `ABSENT` and unleased; a hot-plug withdraws it, drives it to hi-Z and logs it (host and test image).
3. An output is refused until armed; the arm never survives release, withdrawal or `release_all`; contention ends in hi-Z with an error.
4. `stark_board` owns every number: the service, transport and apps name pins only through `stark_board_pin_class()` and `stark_board_lab_pins()` (no GPIO literal in code under `components/stark_lab*`, `apps/` or `main/`; test numbers live in `test/`); the class table is derived from the pin map.
5. Pure cores at 100 % lines; the probe rows are in VALIDATION §2; production has no fake or simulator reference; five substitutions exactly; `gpio-centralized` in `scripts/check.sh` unchanged and green.
6. Pre-existing scenarios and goldens pass unchanged; production boot heap ≥ 200 kB.

**Security.** No tool can reach a pin another owner has (SECURITY_SCOPE §4.6). **Budget.**
`stark_lab` + transport static ≤ 1.5 kB, boot heap cost ≤ 1.5 kB, flash ≤ 3 kB.
**Physical HIL (V1).** The offered pins are the only reachable ones; drive strength and
hi-Z on the board.

---

**As built.** Differences from the plan and the readings the spec left open, each the smallest
sound choice (ADR-0023's STARK-0701 addendum records them):

* **The probes ran, and two of the four are "no".** esp-emu 0.44.0 (production image, a throwaway
  probe task; every row in docs/VALIDATION.md §2): the output pad **reads back**, a self-driven pad
  **raises its GPIO interrupt** (20 of 20 edges), the I²C sweep over 0x08 to 0x77 finds exactly
  0x50; **pull-down reads do not work** (every unconnected input reads high whatever the pull) and
  **LEDC does not reach a pad** (a pad on LEDC reads low at every duty). The built-in EEPROM at
  0x50 also **accepts writes**, which corrects the earlier "reads zeros": STARK-0704's refusal is
  firmware's alone. No acceptance criterion depends on a "no": the pad-state probe and PWM-to-pad
  measurement are host and test-image evidence, and STARK-0702 and 0703 are told so (ADR-0023
  addendum). The probe code was never committed.
* **Board API.** `stark_board_lab_pins()` copies into a caller buffer (`out`, `max`) instead of
  returning a pointer into a table built on first use, and each function has a map-taking form
  (`stark_board_pin_class_of()`, `stark_board_lab_pins_of()`) for the host tests. The names are
  board-neutral (`MOD0_CS`, `MOD0_IRQ0`, `MOD0_IRQ1`), not `SUBGHZ_CS`. A line the map does not
  wire, or a number outside 0 to 48, is never in the table.
* **The service is split like `stark_subghz`.** `lab_pins.c` (pure, 100 % lines) holds every
  decision over an injected I/O table; `stark_lab.c` (target) adds the mutex, the log, the event
  and `esp_rom_delay_us()` (a busy wait: 1 ms for the read-back and 2 ms per pull of the state
  probe, 4 ms at most in one call). `STARK_SYS_LAB` (8) and `STARK_LAB_EVT_PINS` (1) are in
  `stark_lab.h`; the other event arguments arrive with their tasks. No `Kconfig.stark`: there is
  no option. `stark_lab_state()`, `read` and `input` also go to hi-Z on failure, not only `write`.
* **The transport's guard reads the module table**, so a slot pin that is withdrawn is refused by
  the transport too, not only a number the board never offered (AC 1 says "any call, from the
  service or the transport"). The layer edge `stark_lab_transport -> stark_module` therefore exists
  now. `pad_hiz` is the one call allowed on any classified pin, because withdrawal must release a
  pin that has just stopped being offered. The offer rule and the guard are `static inline` in
  `stark_lab_transport.h`, shared by the hardware and the test transport like
  `stark_subghz_tx_ok()`. The pull constants are `STARK_LAB_PAD_*` (`STARK_LAB_PULL_*` is the
  service's enum).
* **Hot-plug is checked live and refreshed by the root.** Every call asks the module table, so a
  pin is never used between the module's arrival and the refresh; `main/module_bridge.c` calls
  `stark_lab_refresh()` on `STARK_SYS_MODULE`, so the hi-Z and the log happen with no app open. The
  service logs `lab: pin <n> withdrawn (slot <s>)` for every pin that leaves the offer, held or
  not, and `lab: pins <list>` whenever the offer changes: the test image has no app yet, so this is
  what `storage/v07-pins` asserts. A failed drive (contention or a transport error) also clears
  the arm.
* **HAL.** `stark_hal_gpio_config_in`, `config_out_weak` and `hiz` as specified, plus the pad
  tracking ESP-IDF needs (it warns `gpio: conflict found` on every repeated output configuration of
  a reserved pad and LEDC refuses one): a driven pad that is driven again only has its level set,
  and any other configuration of it resets the pin first. The host fake records mode, pull and
  drive for the tests (`hal_host_pad()`); `stark_hal_host_control.h` now includes `stark_hal.h`.
* **No fifth-substitution pokes.** The test transport is `lab_transport_fake.c` over
  `test/fake/fake_lab.c` (pads, an external source per pad with a square wave on an injected
  clock, up to four wires, `PAD_STUCK_LOW/HIGH` and `CONFIG_ERROR` faults with a count); nothing
  in the firmware drives a pad before the GPIO app, so the `emu_lab_*` pokes arrive with STARK-0702.
  `check_emu_image.py` allows exactly five substitutions (`MAX_SUBSTITUTIONS`), with a negative
  test for a sixth name and one for a sixth component.
* **Host tests.** `test_board_pins` (8), `test_fake_lab` (11), `test_lab_pins` (24: every number
  from -1 to 64 against every call with slot 0 empty and fitted, the offer in each module state and
  with a lease, acquire and busy, the arm, contention, every failure into hi-Z, the state probe at
  every step, withdrawal with an output high), `test_lab_service` (9: the same sweep at the
  production transport over the fake HAL, which stands for "the service" half of AC 1 that is
  target-only), `test_hal` (+2). `stark_board.c`, `lab_pins.c`, `lab_transport_hal.c` and
  `fake_lab.c` are at 100 % lines; ASan and UBSan clean. `test_board.c` changed: its map gained
  the two lab pins, and a test that put a second slot on pin 38 uses 3.
* **Emulator.** `v07-lab-boot` (production image): `lab: pins 38 39`, no withdrawn, contention or
  `gpio: conflict` line, heap above the gate. `storage/v07-pins` (test image): `lab: pins 38 39 40
  41 42`, then a module in slot 0 (`emu_mod_slot0 = 32`) logs `lab: pin 40`, `41` and `42 withdrawn
  (slot 0)` and `lab: pins 38 39`, and removing it logs the five again. Pre-existing scenarios pass
  unchanged.
* **`gpio-centralized` is unchanged, and was already failing.** `scripts/check.sh` reports
  `components/stark_module/stark_module_spi.c` (it includes `driver/spi_master.h`, STARK-0503) on the
  plan commit as well; this task adds no file to that list. Left alone: it is not this task's.
* **Evidence and cost.** In docs/measurements.md "V0.7 lab tools": boot heap, binary, static RAM
  and flash per component against the 1.5 kB and 3 kB budgets, and the IRAM finding for STARK-0703
  (the default IRAM is full; ISR code overflows into DIRAM, so an IRAM ISR costs heap, not an error).
* **Not here.** Anything physical, the GPIO app, PWM, edge capture, I²C, SPI and UART.

---

## STARK-0702 — The GPIO app: read, write, toggle, pulse, pull, PWM out

**Goal.** A Lab app that reads, drives, pulses and PWMs the offered pins safely, and leaves
every pin in hi-Z when it stops.

**Layers.** L2 `components/stark_lab/lab_pwm.c` (range and step rules, pure); L3 service
(`stark_lab_pwm_start/stop`, `stark_lab_pulse`); L1 `stark_hal` (`stark_hal_pwm_stop()`);
L3 transport (PWM and pulse calls); L5 `apps/app_gpio`; registry.

**Files.** `components/stark_lab/{lab_pwm.c,lab_pwm.h,stark_lab.c,include/stark_lab.h}`,
`components/stark_hal/{include/stark_hal.h,stark_hal_esp.c}`,
`test/host/support/stark_hal_host.c`, `components/stark_lab_transport/*` (+ the fake),
`apps/app_gpio/{CMakeLists.txt,app_gpio.c,gpio_views.c}`, `main/{app_registry.c,app_registry.h,CMakeLists.txt}`,
`test/host/{test_lab_pwm.c,test_lab_service.c,test_ui_gpio.c,port/ui_port_gpio.c}`,
`test/emu/v07-gpio-prod.toml`, `test/emu/storage/v07-gpio.toml`, updated walks in
pre-existing scenarios, `scripts/test_emu.py` (`emu_lab_ext_*`, `emu_lab_wire`, `emu_lab_fault`).

**Transport additions.**

```c
stark_err_t stark_lab_transport_pwm_start(int pin, uint32_t hz, uint8_t duty_pct); /* LEDC channel 2 */
stark_err_t stark_lab_transport_pwm_stop(int pin);                                /* pad back to hi-Z */
stark_err_t stark_lab_transport_pulse(int pin, bool level, uint32_t us);          /* 10 us .. 1 s */
```

`stark_hal_pwm_stop(channel)` stops LEDC with the idle level low, and the pad is then
released by `stark_hal_gpio_hiz()`; the existing buzzer and backlight channels are not
touched (a host test pins this). A pulse shorter than 1 ms is a busy wait in the worker
(bounded 1 ms); longer ones wait with the task delay and are ±1 tick; the pad ends at the
opposite level and then in the mode it had.

**Service additions.** `stark_lab_pwm_start(pin, hz, duty)` (`hz` 100 to 40 000, `duty` 0
to 100, else `STARK_ERR_INVALID_ARG`; `STARK_ERR_STATE` unless armed; one pin at a time,
`STARK_ERR_BUSY` for a second), `stark_lab_pwm_stop()`, `stark_lab_pulse(pin, level, us)`
(`us` from the fixed list, armed, then one pulse), `stark_lab_toggle(pin)` (armed).
`stark_lab_release()` stops PWM on that pin.

**App.** Lab category, title "GPIO". Home: a list of the offered pins with name and live
state (`IN H`, `IN L`, `OUT H`, `OUT L`, `PWM`, `Hi-Z`), refreshed on every
`STARK_SYS_MODULE`. OK opens a pin: Mode (Hi-Z, Input, Output, PWM, Pulse), Pull
(None, Up, Down; inputs), Level (outputs), Freq and Duty (PWM, LEFT/RIGHT, one decade
steps up/down on UP/DOWN), Width (pulse), then an action row. Before the **first drive of a
pin in a session** a modal confirm shows: the pin and its name, "reads: floating | high |
low" from `stark_lab_state()`, "Own hardware only. Connected hardware may be damaged.",
OK to continue; OK arms the pin, BACK cancels and nothing is touched. BACK from a pin
releases it (hi-Z); BACK at home and leaving the app release everything. With no pin
offered the app says `No pins offered`. A contention error shows an alert and the pin reads
`Hi-Z`.

**Launcher.** GPIO sorts first in Lab: Lab header 10, GPIO 11, IR 12, NFC 13, Sub-GHz 14,
Device header 15, Modules 16, Settings 17, Storage 18; the registry log line becomes
`n=14`. Pre-existing scenarios that walk past it gain one press and their `menu: sel=` expectations
move by one (`v04-nfc-absent`, `v02-settings-persist`, `storage/v02-eject`,
`storage/v02-log-file`, `storage/v05-hotplug`, `v0-boot`, `v01-hello`, and any other the
build shows); each changed line is a row index or that registry line and nothing else.

**Host tests.** PWM limits at every edge (99 and 100 Hz, 40 000 and 40 001 Hz, duty 0, 100,
101); one PWM at a time; stop frees the channel and leaves buzzer and backlight alone;
pulse widths; every drive refused before the arm; the app on the UI port: home with the
offered pins, a pin view per mode, the confirm dialog (BACK touches nothing, OK arms), hi-Z
on every exit path (BACK, leaving, hot-plug withdrawal with an output high, a contention
alert); goldens inspected.

**Emulator.** Production `v07-gpio-prod.toml`: open GPIO → exactly pins 38 and 39 listed;
38 as input with a pull-up reads `IN H` (the released-pad behaviour the emulator is verified
to have); leaving logs `lab: released all`. Test image `storage/v07-gpio.toml`: slot 0
empty, five pins; output on pin 38 after the confirm → `OUT H`, toggle → `OUT L`;
`emu_lab_ext_mode = 2` (a short to ground) → `lab: contention pin 38` and `Hi-Z`; pulse and
PWM logged; `emu_lab_wire = 38*64+39` and PWM 1 kHz at 25 % on 38 → pad 39 reads the
waveform (the fake's own check, logged as `lab: wire 38 -> 39`); `emu_mod_slot0 = 32` while
pin 40 is an output → withdrawn, hi-Z, row gone.

**AC.**
1. No output, PWM or pulse happens without a confirm and its arm; BACK on the confirm changes nothing (host, test image).
2. Every exit path leaves every pin hi-Z with no pull (host assertions on the fake, test image logs).
3. A contention is detected and ends in hi-Z with an error; a hot-plug withdraws a driven slot pin.
4. PWM is limited to 100 Hz to 40 kHz and 0 to 100 %, one pin at a time; the buzzer and backlight channels are untouched.
5. The production image offers exactly 38 and 39 and reads a pull-up as high.
6. Pre-existing scenario changes are row indices and the registry line only, each explained; app core pure files at 100 % lines.

**Security.** Output drive is the guarded action (SECURITY_SCOPE §4.6); no loops, no repeat,
no sweep. **Budget.** `app_gpio` static ≤ 2 kB, boot heap cost ≤ 1 kB, flash ≤ 7 kB.
**Physical HIL (V1).** PWM on a logic analyser; levels, pulses, pulls; drive strength and
the read-back on the board.

---

**As built.** Differences from the plan and the readings the spec left open, each the smallest
sound choice (ADR-0023's STARK-0702 addendum records them; the probes of STARK-0701 still hold, so
nothing below depends on LEDC reaching a pad or on a pull-down read in the production image):

* **Keys.** UP and DOWN move the selection in every menu, so "one decade steps on UP/DOWN" became
  LEFT/RIGHT on the value rows with the frequency moving by the leading digit of its decade (100 to
  900, 1 000 to 9 000, 10 000 to 40 000: 22 rungs). Duty steps by 1 %; the width goes through the six
  widths. The step rules are pure (`stark_lab_pwm_step_hz`, `_step_duty`, `stark_lab_pulse_step`,
  declared in `stark_lab.h` so the app needs no private header).
* **Pin view.** Rows by mode: Hi-Z (Probe), Input (Pull, Read), Output (Level, Drive, Toggle),
  PWM (Freq, Duty, Start or Stop), Pulse (Level, Width, Pulse), each ending in the pad row, which
  carries the pin's number and name and its live state. The home list always reads `Hi-Z`, because
  BACK from a pin releases it and the app holds nothing at home (`stark_lab_info()` says "not held");
  the live state is in the pin view. The title stays "GPIO" (the status bar repaints a title only on a
  push). A mode change releases the pad first; an input applies its pull at once (a read is not a
  drive); a setting never drives.
* **Service.** Added: `stark_lab_hiz()`, `stark_lab_info()` (mode, pull, output level, PWM values, arm,
  tracked by the pure core), `stark_lab_pulse_cancel()`; `stark_lab_pwm_start()` on the pin that
  has the PWM restarts it (live Freq and Duty), a second pin is `BUSY`; the stop keeps the arm; every
  other mode of the pin stops the PWM first. `lab_pins.c` stayed at 100 % lines. `lab_pwm.c` (second
  pure file, 100 % lines) holds the limits, the ladder, the pulse widths and `lab_pwm_plan()`, the
  LEDC arithmetic the host sweeps: every integer frequency from 100 to 40 000 Hz is reachable with a
  divider inside LEDC's range and a worst error of 997 ppm (at 39 960 Hz); the plan is also the
  production validity check.
* **Pulse.** Idle level first (read back, so a contention is found before anything is sent), the
  pulse, then the mode the pad had. A short to the idle level is not seen by firmware and is not
  claimed (V1). The wait is in the transport, in slices of at most 10 ms, cancelled by BACK, by the
  screen's `on_exit` and by `stark_lab_refresh()`, because the pulse holds the service's mutex for its
  width and the worker's join timeout is 1 s. It runs on the app worker; every key but BACK is swallowed
  while it runs.
* **PWM.** Not read back (a square wave has no one level): the confirmation is the guard. Duty 100 %
  is 1023 of 1024 ticks because `stark_hal_pwm_set_duty_pct()` is unchanged (the buzzer and
  backlight use it); the glitch is 0.1 % and inside the plan's accuracy. A pad routed to LEDC is
  tracked with the outputs, so the next `config_in` resets it.
* **HAL.** `stark_hal_delay_us()` (busy wait), `stark_hal_gpio_drive_weak()` and `stark_hal_pwm_stop()`;
  the host fake gained a delay counter and hook, injected failures (`hal_host_fail()`) and the PWM
  stop record. The buzzer and backlight channels are not touched: `test_lab_service` asserts the
  channel is 2 on every call and `test_hal` that the stop touches only its own.
* **Test image.** Pokes: `emu_lab_ext_pin`, `_mode`, `_hz`, `_duty`, `emu_lab_wire`
  (`from * 64 + to`), `emu_lab_fault`. A PWM start with a wire in place is followed by the model's own check:
  `lab: wire 38 -> 39 edges=4 high=25%`. The scenario is two files (`storage/v07-gpio`, `v07-gpio-pwm`)
  for the 20 s budget. Still five substitutions: the pokes live in the one fake component.
* **Launcher.** Registry `n=14`; GPIO is the first Lab row (11), IR 12, NFC 13, Sub-GHz 14, Modules 16,
  Settings 17, Storage 18. Pre-existing scenarios changed only by a row index (every
  `menu: sel=` line of Storage, Settings, Modules, IR, NFC, Sub-GHz), the registry line (`v0-boot`,
  `v01-hello`) and, in `v01-hello`, one more UP (GPIO is not gated, so the walk to Hello crosses it) with
  the OK moved from 950 to 1100 ms; comments that name a row follow. Each is listed in the commit message.
* **Evidence and cost.** In docs/measurements.md "V0.7 lab tools": boot heap, binary, static RAM, flash
  per component, the PWM arithmetic and the emulator runs.
* **Not here.** Frequency and duty measurement (STARK-0703), anything physical, I²C, SPI and UART.

---

## STARK-0703 — Frequency and duty measurement

**Goal.** The GPIO app measures the frequency and duty of a signal on an offered pin
without PCNT or MCPWM, within the stated range, and says so when it cannot.

**Layers.** L2 `components/stark_lab/lab_meas.c` (pure); L1 `stark_hal` (edge capture); L3
transport (`pad_edges`); L3 service (`stark_lab_measure`); L5 `app_gpio` (a Measure view).

**Files.** `components/stark_lab/{lab_meas.c,lab_meas.h,stark_lab.c,include/stark_lab.h}`,
`components/stark_hal/{include/stark_hal.h,stark_hal_esp.c}` (+ host fake),
`components/stark_lab_transport/*` (+ fake), `apps/app_gpio/*`,
`scripts/{gen_lab_vectors.py,test_gen_lab_vectors.py}`, `test/fake/fake_lab_vectors.h`,
`.github/workflows/ci.yml` (lint: `gen_lab_vectors.py --check`),
`test/host/{test_lab_meas.c,test_lab_service.c,test_ui_gpio.c}`,
`test/emu/storage/v07-measure.toml`, `test/emu/v07-measure-prod.toml` (only if the probe row
allows).

**Method (ADR-0023 §4).**

```c
/* ts: CPU cycle counts of every edge, in order; first_level: the level before the first edge. */
typedef struct {
    uint32_t hz_x100;      /* frequency, 0.01 Hz units; 0 when not measurable */
    uint16_t duty_x10;     /* duty, 0.1 % units */
    uint32_t period_ticks;
    lab_meas_status_t status; /* OK, TOO_FAST, TOO_SLOW, NO_SIGNAL (steady high/low), OVERFLOW, GLITCH */
} lab_meas_t;
lab_meas_t lab_meas_compute(const uint32_t *ts, size_t n, bool first_level, uint32_t tick_hz,
                            bool overflowed);
```

The service runs: a 20 ms pre-gate that only counts edges (an interrupt counter, no
storage) to estimate the rate; a capture window sized so the expected edges fit the ring
(10 ms to 4 s; 4 s when nothing arrives, then `NO_SIGNAL` with the steady level); then
`lab_meas_compute`. The frequency is `(rising − 1) / span of the first to the last rising
edge`; the duty is the sum of complete high intervals over the sum of the complete periods
they sit in; at least two rising edges and one full period are needed. Pulses shorter than
1 µs are a `GLITCH` (counted, shown); an estimate above 50 kHz is `TOO_FAST` and below 1 Hz
`TOO_SLOW`. The ring is 1024 `uint32_t` on the heap (4 kB), allocated by the app when the
Measure view opens and freed on exit; the hal interrupt is installed for the window only
and removed after it. The CPU cycle counter wraps in 17.9 s, so a window never exceeds 4 s
and deltas are taken modulo 2³².

**Transport/HAL additions.** `stark_hal_gpio_edges(pin, window_us, ts, cap, *n, *first,
*overflowed)` (any-edge interrupt in IRAM, ring fill, removal) and `stark_hal_tick_hz()`;
`stark_lab_transport_pad_edges()` wraps them for an offered, input-configured pin and
re-checks the class. The fake synthesises timestamps from the pad's external source or a
wire (frequency, duty, optional bounded jitter, optional glitches) at 240 MHz.

**Vectors.** `scripts/gen_lab_vectors.py` (independent Python): a catalogue of edge sets at
1, 2, 10, 100 Hz, 1, 10, 25, 50 kHz, duty 1, 10, 25, 50, 75, 99 %, seeded jitter up to ±2 µs,
glitches, a steady line, a ring overflow, a counter wrap, and the expected frequency and
duty computed with exact rational arithmetic, to `test/fake/fake_lab_vectors.h`; it is
checked in CI with `--check`.

**App.** The GPIO app gains Measure on the pin view for an input pin: a live line "1.000 kHz
duty 25.0 %" (or the status), re-measured when OK is pressed, with a note "50 kHz limit".

**Host tests.** Every vector within the ADR-0023 §4 tolerances; every status (`TOO_FAST`,
`TOO_SLOW`, `NO_SIGNAL` high and low, `OVERFLOW`, `GLITCH`, fewer than two edges, a
non-monotonic input); a counter wrap; 10 000 seeded random edge sets never return a value
outside its status; the service over the fake (window sizing, ring bounds, interrupt removed
after the window, pin released); the view on the UI port; ASan/UBSan clean.

**Emulator.** `storage/v07-measure.toml`: `emu_lab_wire` joins 38 to 39, PWM 1 kHz at 25 %
on 38, Measure on 39 → `lab: measure 1000.0 Hz duty 25.0 %` (fake edges; the tolerance of
the vector set applies); `emu_lab_ext_mode = 3` at 40 kHz, 50 % on 39 → `40000 Hz`; at
80 kHz → `too fast`; a steady level → `no signal (high)`. The production-image scenario
exists only if the §2 probe shows an emulated pad delivers interrupts, and then asserts only
`no signal` on an unconnected pad.

**AC.**
1. Frequency within ±0.5 % to 10 kHz and ±2 % to 50 kHz and duty within ±2 and ±5 points on every vector, with the vector jitter (host).
2. A signal outside 1 Hz to 50 kHz, a steady line, a glitch train and an overflow are reported as such, never as a number.
3. The ring is bounded (1024 entries), the interrupt is removed after every window, and the pin is released (host assertions on the fake).
4. The PWM wired to a measured pad reads back its own frequency and duty on the test image.
5. `gen_lab_vectors.py --check` passes in lint; the measurement core at 100 % lines.
6. No PCNT or MCPWM reference anywhere (`grep -rniE 'pcnt|mcpwm' components/ apps/ main/` is empty).

**Security.** Input only. **Budget.** The 4 kB ring is heap, held only while the view is
open; static ≤ 0.5 kB, boot heap cost ≤ 0.5 kB, flash ≤ 4 kB. **Physical HIL (V1).** ISR
latency and accuracy from 1 Hz to 50 kHz against a signal generator, and `LAB_UART_TX` PWM
into `LAB_UART_RX`.

---

**As built.** Differences from the plan and the readings the spec left open, each the smallest sound
choice (ADR-0023's STARK-0703 addendum records them; the probes of STARK-0701 still hold, so nothing
below depends on a pad that moves in the production image):

* **The arithmetic** is `lab_meas.c` (the third pure file, 100 % lines): `lab_meas_compute()` as specified,
  with two statuses more than the plan listed in effect (`INVALID` for a stamp that goes backwards, a
  zero clock or a ring longer than 1 024; `TOO_SLOW` also for fewer than two rising edges) and
  `steady_high` on `NO_SIGNAL`; `lab_meas_plan()` is the pre-gate rule (gate 20 ms, about 768 of the
  1 024 stamps, window 10 ms to 4 s, 4 s when nothing came, "too fast" above 50 kHz + 0.1 %). The range
  limits carry a guard (50 kHz + 0.1 %, 0.99 Hz) so a signal at the limit read with its own jitter is not
  refused. The result type is `stark_lab_meas_t` in `stark_lab.h` (`lab_meas_t` is an alias), with
  `stark_lab_meas_text()` and `stark_lab_meas_log_text()` for the two forms of the line.
* **Service, HAL, transport.** `stark_lab_measure(pin, ring, cap, out)` takes the caller's ring (the
  service allocates nothing), needs the pin held in mode IN and no arm, and returns the pad to its pull;
  `stark_lab_measure_cancel()` cuts it short (BACK, `on_exit`, the hot-plug refresh) with `STARK_ERR_STATE`;
  a transport failure ends in hi-Z and disarms. `stark_hal_gpio_edges()` has `*seen` (counted to
  cap + 1, or 4 096 for the ring-less gate) instead of the plan's `overflowed`; the handler switches its own
  interrupt off at that count so a far-too-fast signal cannot hold the CPU. **The handler is in IRAM**
  (84 B, flash operations cannot make a gap that reads as a slow signal; the IRAM was already full, so it
  costs heap, measured below); `gpio_ll.h` is included inside one documented diagnostic pragma because it
  does not compile under `-Wconversion -Werror`. `stark_lab_transport_pad_edges()`, `_edges_cancel()` and
  `_tick_hz()` re-check the class like every pad call; "input-configured" is the service's rule (mode IN),
  not the transport's. `STARK_LAB_EVT_MEASURE_DONE` (2) is published with each result.
* **The ring** is allocated by the app on its worker for one measurement and freed before the result is
  announced, not when the view opens: nothing is held between measurements.
* **App.** Measure is the fourth row of the Input view (Mode, Pull, Read, Measure, Pad); its value reads
  "50 kHz max" until a result, then `1.000 kHz duty 25.0 %` (or `250.00 Hz ...` below 1 kHz, `> 50 kHz, not
  measured`, `< 1 Hz`, `no signal (high)`, `overflow: too many edges`, `glitches (< 1 us)`, `invalid
  timestamps`); a new pull or mode clears it. OK on the row measures once on the worker; every key but BACK is
  swallowed while it waits and BACK cuts it short and leaves the pin. Logs: `gpioapp: pin 39 measuring`,
  `gpioapp: pin 39 measure <text>`, `gpioapp: pin 39 not measured: <err>`; service: `lab: measure 1000.0 Hz
  duty 25.0 %`, `too fast`, `too slow`, `no signal (high)`, `overflow`, `glitch`, `invalid`.
* **Pad model and vectors.** `fake_lab_pad_edges()` synthesises the stamps of an external source, a wire or the
  pad's own PWM at 240 MHz with optional seeded jitter, glitch pairs and a counter epoch; the HAL host fake
  returns what `hal_host_edges_set()` was given and shows the interrupt on only inside the call.
  `scripts/gen_lab_vectors.py` writes 79 edge sets to `test/fake/fake_lab_vectors.h` (49 held to the accuracy of
  ADR-0023 §4, 8 glitch-limited pairs the reference itself calls `GLITCH`), and `--check` is in the lint job.
* **AC 4 and the one-pin app.** The GPIO app holds one pin and BACK from a pin releases it, so a PWM on
  pin 38 cannot run while pin 39 is measured: a PWM wired to a measured pad is proven on the host (service
  over the pad model, six frequency and duty pairs), and the test image measures an external source on pad
  39 through the app. The V1 check that wires `LAB_UART_TX` PWM into `LAB_UART_RX` needs two live pins, which
  this app cannot give: STARK-0708 restates it (ADR-0023 0703 addendum 10).
* **Emulator.** `storage/v07-measure` (test image): 1 kHz / 25 % reads `lab: measure 1000.0 Hz duty 25.0 %`,
  40 kHz / 50 % `40000.0 Hz duty 50.0 %`, 80 kHz `too fast` (the gate alone, no capture), a steady high line
  `no signal (high)` after the 4 s window, and a fifth measurement cut short by BACK logs no result.
  `v07-measure-prod` (production image): pin 38 with a pull-up, the real interrupt service, the IRAM handler and
  the window wait run and the answer is `no signal (high)`; no pad is driven there, so no edge is ever stamped.
  No pre-existing scenario changed (the Input view gained a row below the ones they walk).
* **Evidence and cost.** In docs/measurements.md "V0.7 lab tools": boot heap, binary, static RAM and flash per
  component against the 0.5 kB and 4 kB budgets, the IRAM and the host and emulator runs.
* **Not here.** Anything physical (ISR latency, accuracy against a real signal), I²C, SPI and UART.

---

## STARK-0704 — I²C scanner: scan, hints, register read and write

**Goal.** An app scans the shared I²C bus, names likely devices from a small generic table,
reads and dumps registers, and writes them only after a confirmation and never to a module
ID EEPROM.

**Layers.** L2 `components/stark_lab/{lab_i2c.c,lab_i2c_hints.c}` (pure: the sweep state
machine over an injected probe, the write-refusal predicate, hex formatting, the hints
table); L3 transport (I²C group); L3 service; L5 `apps/app_i2c`; registry.

**Files.** `components/stark_lab/{lab_i2c.c,lab_i2c.h,lab_i2c_hints.c,stark_lab.c,include/stark_lab.h}`,
`components/stark_lab_transport/{include/stark_lab_transport.h,lab_transport_hal.c}` (+ the
fake), `test/fake/fake_lab.c` (the bus), `apps/app_i2c/*`, `main/{app_registry.c,app_registry.h}`,
`test/host/{test_lab_i2c.c,test_lab_service.c,test_ui_i2c.c,port/ui_port_i2c.c}`,
`test/emu/v07-i2c-prod.toml`, `test/emu/storage/v07-i2c.toml`, updated walks,
`scripts/{gen_lab_vectors.py,test_emu.py}` (`emu_lab_i2c_*`), `docs/VALIDATION.md` §2.

**Transport additions** (production: `i2c_master_probe()` and a temporary
`i2c_master_bus_add_device()` per transaction on `stark_board_i2c_bus()`, removed after it;
the bus's own lock keeps it from interleaving with the NFC and module tasks):

```c
stark_err_t stark_lab_transport_i2c_probe(uint8_t addr, uint32_t timeout_ms); /* OK ack, NOT_FOUND nack */
stark_err_t stark_lab_transport_i2c_xfer(uint8_t addr, uint32_t hz, const uint8_t *w, size_t wn,
                                         uint8_t *r, size_t rn, uint32_t timeout_ms);
```

**Service API.**

```c
typedef struct { uint8_t addr[112]; size_t n; stark_err_t status; } stark_lab_scan_t;
stark_err_t stark_lab_i2c_scan(stark_lab_scan_t *out);   /* the whole sweep, ≤ 112 x 5 ms; any task */
const char *stark_lab_i2c_hint(uint8_t addr);            /* "may be: …" or NULL */
stark_err_t stark_lab_i2c_read(uint8_t addr, uint16_t reg, bool reg16, uint8_t *buf, size_t n, uint32_t hz);
stark_err_t stark_lab_i2c_dump(uint8_t addr, uint8_t *buf256, uint32_t hz);       /* armed: STATE otherwise */
stark_err_t stark_lab_i2c_write(uint8_t addr, uint16_t reg, bool reg16, const uint8_t *v, size_t n,
                                uint32_t hz);                                    /* armed, one use */
stark_err_t stark_lab_i2c_arm(uint32_t fingerprint);     /* the app's OK on the dialog it showed */
```

**Rules (ADR-0023 §5).** Addresses outside 0x08 to 0x77 are `STARK_ERR_INVALID_ARG`. The
sweep is address-only (`probe`), one per address, a timeout or bus error counts as an error:
three in a row end the sweep with `STARK_ERR_IO` and the partial list (never a hang). A
write is refused with `STARK_ERR_NOT_SUPPORTED` when the address is a module ID EEPROM
(`stark_board_pins()->module[i].eeprom_addr`) or the PN532's 0x24 while
`stark_module_caps()` has `STARK_CAP_NFC`; this is checked in the service and not only by the
app. A write and a dump need an arm tied to the fingerprint of what the dialog showed
(address, register, bytes); the arm is consumed by the call, so one confirmation buys one
write; a different payload is `STARK_ERR_STATE`. Reads of 1 to 16 bytes need no arm and the
app says "a read can change a device's state". Writes are 1 to 8 bytes. Every write and dump
is logged: `lab: i2c write 0x68 reg 0x6b 01 ok`. Speed 100 or 400 kHz, default 100.

**Hints** (`lab_i2c_hints.c`, const data in flash, at most 48 entries, generic and public:
address and a "may be" phrase such as `0x23 "light sensor (BH1750-class)"`, `0x3c "small OLED
(SSD1306-class)"`, `0x48 "temperature / ADC (TMP102, ADS1115-class)"`, `0x50 "EEPROM (24Cxx)
or a module ID"`, `0x68 "RTC or IMU (DS3231, MPU6050-class)"`, `0x76 "pressure (BMP280-class)"`,
`0x24 "NFC reader (PN532)"`). The hint is a lookup by address only; nothing is probed to
confirm it, and the app prefixes it with "may be". No vendor database, no register maps.

**Fake bus** (`fake_lab.c`): five devices selected by `emu_lab_i2c_devs`: 0x23 (reads two
bytes), 0x3C (acks, reads zero), 0x48 (four 16-bit registers with defaults), 0x68 (a 256
register file: `WHO_AM_I` at 0x75 = 0x68, writable registers, a read-only register that
ignores writes), 0x76 (a register file with 0xD0 = 0x60); plus the module fakes' EEPROMs at
0x50 and 0x51 when a slot has a module (it asks the module fake, so one scan shows one
consistent bus) and 0x24 when the NFC test image has a reader. Faults: `NACK_ALL`, `TIMEOUT`
(one address, then all), `STUCK` (every call times out), `DROP_DEVICE` (a device vanishes
mid-sweep).

**App.** Lab category, title "I2C". Home: Scan, Speed (100 / 400 kHz). Scan shows the found
addresses with their hints, or `No devices` or `Bus error`. OK on a device: Read (register
editor, UP/DOWN change a nibble, LEFT/RIGHT move; length 1 to 16; 8- or 16-bit register),
Dump (a confirm, then 16 rows of 16), Write (register and up to 8 bytes with the same editor;
the confirm names address, register and bytes and says "Own hardware only"). Refusals show
an alert with the reason (`module eeprom`, `nfc reader`) and are logged.

**Launcher.** GPIO 11, I2C 12, IR 13, NFC 14, Sub-GHz 15, Device header 16, Modules 17,
Settings 18, Storage 19; registry `n=15`; the walks gain a press as in STARK-0702.

**Host tests.** The sweep over an injected probe: none, one, all 112, the edges 0x08 and
0x77, a timeout, three errors in a row, a device that vanishes mid-sweep; address range; the
refusal predicate for each module address and for 0x24 with and without `NFC`; arm and
fingerprint (consumed, wrong payload, stale); read and write lengths at each edge; hex
formatting; the hints table (sorted, unique, at most 48, every phrase "may be"-worded); the
service over the fake with each device's registers (`WHO_AM_I`, a write that reads back, a
write to a read-only register that does not); the app goldens (scan, empty, error, editor,
confirm, refusal); ASan/UBSan clean.

**Emulator.** Production `v07-i2c-prod.toml` (real driver; the facts of V0.5): scan → `lab:
i2c scan found` lists 0x50 and none of 0x10, 0x24, 0x51, 0x52 (the whole list is logged and
recorded in VALIDATION §2); Read of 0x50 register 0 length 8 → eight zero bytes; a write to
0x50 → `lab: i2c write refused: module eeprom`, no bus traffic. Test image
`storage/v07-i2c.toml`: all five devices → exactly `0x23 0x3c 0x48 0x68 0x76`; with
`emu_mod_slot0` set to a catalogue module that has an EEPROM, `0x50` joins them; read
`WHO_AM_I` → `0x68`; a confirmed write to 0x68 register 0x6b reads back; a write to 0x50
refused; `emu_lab_i2c_fault` bus faults end the sweep with `Bus error` and a recovery scan
works.

**AC.**
1. The scan finds exactly the fake devices at their addresses and nothing else; a bus fault ends it with an error and the partial list, never a hang (host, test image).
2. The production image finds 0x50 and reads zeros there through the real driver; 0x10, 0x24, 0x51, 0x52 are not found; the full list is recorded.
3. No write happens without a confirmation and its arm; one confirmation buys one write; a write to a module EEPROM address, or to the PN532 while NFC is confirmed, is refused by the service on the host, the test image and the production image.
4. Hints are lookups by address, at most 48, generic, with no probing and no data beyond address and phrase.
5. Pure files at 100 % lines; pre-existing scenario changes are row indices and the registry line only.

**Security.** SECURITY_SCOPE §2 (I²C scanning, register access); ADR-0021 §2 holds: a
descriptor is never written. **Budget.** `app_i2c` static ≤ 2 kB, `stark_lab` I²C ≤ 1 kB,
boot heap cost ≤ 2 kB, flash ≤ 10 kB (the hints ≤ 2 kB). **Physical HIL (V1).** Real
devices at their addresses, pull-ups, 100 and 400 kHz waveforms, the refusals on the
board, bus recovery after a device is pulled.

---

**As built.** Differences from the plan and the readings the spec left open, each the smallest sound
choice (ADR-0023's STARK-0704 addendum records them; the probes of STARK-0701 still hold, so the only
production-image facts used are that 0x50 answers and nothing else does, and that its EEPROM takes writes):

* **The rules** are `lab_i2c.c` (the fourth pure file, with `lab_i2c_hints.c`; 100 % lines): the sweep,
  read, dump and write over an injected bus, the refusal table, the fingerprint arm (32-bit FNV-1a, spent
  by whatever call takes it, stale after 30 s) and the hex text. The service API is the specified one plus
  `stark_lab_i2c_disarm()`, `stark_lab_i2c_refusal()` (so the app can say why before it asks), the two
  fingerprint helpers and `stark_lab_i2c_hex()` / `_hex_packed()`; `stark_lab_scan_t` gains `errors`. The sweep
  is a synchronous call, so `STARK_LAB_EVT_SCAN_DONE` is not added; the I²C group has its own mutex and no
  task is added.
* **Refusals go further than the plan's wording**, in the same table at the service and again at the
  transport: a module ID EEPROM takes a one-byte pointer and a read only (so a **16-bit register read of one
  is refused**, its second byte would be written), and the PN532 takes **nothing, reads included**, while NFC
  is confirmed. The scan is address-only and never refused.
* **Transport.** `lab_transport_i2c.c` (target-only: a probe is `i2c_master_probe()`, a transaction one device
  handle attached and removed again) and, for the host, `test/host/support/lab_transport_i2c_host.c`, both
  behind the guard in `stark_lab_transport.h` (`stark_lab_i2c_args_ok()`, `stark_lab_i2c_allowed()`); the test
  image's transport carries the I²C group too. Still five substitutions.
* **The fake bus** (`fake_lab.c`): five devices with the semantics specified in `fake_lab.h` (pointer then
  data, auto-increment, wrap, read-only id registers) and hooks for every other address, bound in the test
  image to the fake module transport (0x50, 0x51) and the fake PN532 (0x24), so one scan shows one bus.
  **Consequence:** the fake PN532 is on the bus from boot, so a scan on the test image lists `0x23 0x24 0x3c
  0x48 0x68 0x76`; the "exactly the five" list of the plan holds with the NFC fake switched off
  (`emu_nfc_fault = 1`, as `storage/v07-i2c` does) and on the host. Pokes: `emu_lab_i2c_devs` (`0x1F` at boot)
  and `emu_lab_i2c_fault` (1 NACK_ALL, 2 a timeout at 0x48, 3 STUCK, 4 DROP_DEVICE at 0x68).
* **App.** Home: Scan and Speed. The editors are rows (UP and DOWN move the selection in every menu):
  Reg (and Reg high for a 16-bit register), Register width, Nibble (which nibble LEFT and RIGHT change; a
  nibble wraps inside itself), Length for a read, Bytes and Byte 0 to 7 for a write, then the action; a read
  shows its bytes in rows of eight, a dump 16 rows of 32 hex digits, a device row the hint beside the
  address ("may be light sensor (BH1750)"). The register and nibble carry over between the Read and Write
  editors of one device. A read says it can change a device's state; a dump and a write ask a confirmation
  naming address, register and bytes ("Own hardware only"), and the app **makes the call even when it
  already knows the service will refuse** (unarmed), so every refusal is the service's own log line.
* **Hints.** 31 entries (1 124 B in flash), sorted, "may be ..." wording, at most 30 characters.
* **Vectors.** `scripts/gen_lab_vectors.py` also writes `test/fake/fake_lab_i2c_vectors.h`: 15 sweeps, 112
  refusal cases, 16 fingerprints and 110 hex cases, each result from an independent Python restatement; the
  existing `--check` in the lint job covers both files.
* **Emulator.** `v07-i2c-prod` (production image): the scan lists `0x50` and nothing else, a read of 0x50
  returns eight zeros through the real driver, a write to it is refused with no confirmation and no write
  logged, and a second read is still zero. `storage/v07-i2c` (test image, NFC fake off): the five devices,
  WHO_AM_I `0x68`, a cancelled then a confirmed write of register 0x6b that reads back, a second press that
  asks again. `storage/v07-i2c-bus`: a module and the PN532 on the same bus, reads and writes of both refused,
  a dump behind a confirmation, a stuck bus ending the sweep with `Bus error`, recovery.
* **AC 3 on the production image.** The module EEPROM refusal runs there (`v07-i2c-prod`); the PN532 one cannot:
  NFC is never confirmed in the production image (esp-emu has no PN532), so it is proven on the host and the
  test image, through the same code.
* **Pre-existing scenarios edited (row indices, the registry line, and one more press where a walk crosses
  the new row, as STARK-0702 did).** Registry `n=14` to `n=15` (`i2c` after `gpio`): `v0-boot`, `v01-hello`.
  Launcher rows (+1 from IR down): `v02-settings-persist`, `v04-nfc-absent` (and its forbid line), `soak/v06-soak`,
  `storage/{v02-eject, v02-log-file, v03-ir-app, v04-nfc-app, v05-hotplug, v06-capture, v06-decode,
  v06-replay, v06-scan}`; comments naming a row follow (`soak/v04-soak`, `storage/{v04-dump, v04-reads,
  v04-write-readback}`). One more press: UP in `v01-hello`, `v07-gpio-prod` and `v07-measure-prod` (their next
  OK moved 100 to 150 ms later), UP in `soak/v03-soak`, DOWN in `v02-no-card` and, twice, in `soak/v01-soak`.
* **Evidence and cost.** In docs/measurements.md "V0.7 lab tools": boot heap, binary, static RAM and flash
  per component against the budgets, the host and emulator runs.
* **Not here.** Anything physical, UART, SPI and the self-test.

---

## STARK-0705 — UART tools: monitor, send, loopback bridge, auto-baud, SD log

**Goal.** An app watches a serial line in hex and ASCII, sends bounded data, proves a round
trip with a loopback test, finds the baud of an incoming stream, and logs it to the card,
with every buffer bounded and every loss counted.

**Layers.** L2 `components/stark_lab/{lab_uart.c,lab_autobaud.c}` (pure: the ring, error
counters, format list, the loop pattern and check, auto-baud, hex/ASCII formatting); L3
transport (UART group); L3 service; L5 `apps/app_uart`; registry; `test_emu.py` harness.

**Files.** `components/stark_lab/{lab_uart.c,lab_uart.h,lab_autobaud.c,lab_autobaud.h,stark_lab.c,include/stark_lab.h}`,
`components/stark_lab_transport/*` (+ fake), `apps/app_uart/{CMakeLists.txt,app_uart.c,uart_views.c,uart_log.c}`,
`main/{app_registry.c,app_registry.h}`, `scripts/{gen_lab_vectors.py,test_emu.py}`,
`test/fake/{fake_lab.c,fake_lab_vectors.h}`,
`test/host/{test_lab_uart.c,test_lab_autobaud.c,test_lab_service.c,test_ui_uart.c,port/ui_port_uart.c}`,
`test/emu/storage/v07-uart.toml`, `test/emu/v07-uart-prod.toml` (if the probe passes),
`docs/VALIDATION.md` §2.

**Probe first.** Build a throwaway production image whose app opens UART1 and echoes, run
esp-emu 0.44.0 with `--uart1-tcp` and a socket peer, and record in VALIDATION §2 whether
bytes round-trip on the S3 model (upstream verified C3 and P4 only), with what latency, and
whether anything is lost at 115200. If it passes, `v07-uart-prod.toml` is added, with a
harness option `uart1_peer = "echo"` in `scripts/test_emu.py` (connect to the port the run
opened, echo every byte, fail the scenario if the peer cannot connect); if not, the row says
so and the test image carries the evidence alone. Either way the test image scenarios are
mandatory.

**Transport additions** (production: `uart_driver_install(UART_NUM_1, rx_buf, 0, 0, NULL,
0)`, so no event queue and no driver task; pins from `stark_board_pins()->lab_uart_*`):

```c
typedef struct { uint32_t framing, parity, overrun; } stark_lab_uart_err_t;
stark_err_t stark_lab_transport_uart_open(uint32_t baud, uint8_t fmt, size_t rx_buf);
int         stark_lab_transport_uart_read(uint8_t *buf, size_t max, uint32_t timeout_ms,
                                          stark_lab_uart_err_t *errs); /* bytes, 0 on timeout, <0 error */
int         stark_lab_transport_uart_write(const uint8_t *buf, size_t n, uint32_t timeout_ms);
stark_err_t stark_lab_transport_uart_set_baud(uint32_t baud);
void        stark_lab_transport_uart_close(void);                       /* driver removed, pins hi-Z */
```

**Service API.** `stark_lab_uart_open(baud_index, fmt)` (acquires pins 38 and 39 through
`stark_lab_acquire`, so the GPIO app and the UART tool exclude each other), `_poll(max)`
(reads into the 4 kB ring, counts errors and overrun), `_ring_read`, `_send(buf, n)` (1 to
32 bytes), `_loop_test(&result)` (sends the 64-byte pattern `00..3f` as two 32-byte writes,
reads for up to 2× the wire time plus 20 ms, compares), `_autobaud(&result)`,
`_close()`. A baud or format change reopens the driver and clears the ring.

**Rules (ADR-0023 §7).** Baud list: 1 200, 2 400, 4 800, 9 600, 19 200, 38 400, 57 600,
115 200, 230 400, 460 800, 921 600. Formats: 8N1, 8E1, 8O1, 8N2, 7E1. The ring holds 4 kB
and when it is full the oldest bytes are overwritten and an overrun is **counted and shown**
(`Lost 123`). Framing and parity errors are counted and shown. **Send** is 1 to 32 bytes
from the app's nibble editor, a canned list (`\r\n`, `AT\r\n`, `?\r\n`, Ctrl-C 0x03, Ctrl-D
0x04) or the file `uart/send.txt` (at most 1 kB, strict: hex or printable ASCII, else
rejected whole); one send per key press, never repeated. **The loopback bridge** reports
`bytes sent`, `bytes received`, `errors`, and the first mismatch offset; it needs the
operator to have wired TX to RX or attached an echoing peer, and says "No data back" rather
than failing silently when nothing arrives. **Auto-baud** captures edges on RX with
`stark_lab_transport_pad_edges()` for up to 2 s, takes the shortest pulse (ignoring pulses
under 1 µs), requires at least 16 edges, converts to a baud and snaps to the list within 3 %;
else `unknown`. The pad is released before the driver opens. **SD logging** appends the
received bytes to `logs/uart_NNNN.log` (the next free number) through a 2 kB buffer on the
app worker, `fsync` every 4 kB and on stop; at 1 MiB it stops, says `Log full`, and the
monitor continues; without a card it refuses with the reason. No log line carries received
bytes except through the log file; the console log gets counts only.

**Vectors.** `gen_lab_vectors.py` adds: byte streams at each baud and format with their
edge timestamps (for auto-baud, with jitter up to ±1 µs and runs of identical bits),
loop-test results for matches, one flipped bit, drops and an echo of a shifted stream, ring
overwrite sequences and their expected loss counts, and hex/ASCII formatting of every byte
value.

**Fake UART peer** (`fake_lab.c`, `emu_lab_uart`): silent; TX looped to RX; an echo peer at
`emu_lab_uart_baud` (a mismatch of more than 3 % with the app's baud, or a different format,
delivers framing or parity errors and garbage bytes); a stream scene (a repeating text line
and a binary scene). It also generates the matching edge timestamps for auto-baud from the
bytes it plays.

**App.** Lab category, title "UART". Home: Monitor, Send, Loopback test, Auto-baud, Log
(Start/Stop), Settings (Baud, Format). The monitor shows `115200 8N1  rx 1234  err 0  lost 0`
and the last bytes, hex (16 per row) or ASCII (48 per row), toggled with OK; UP/DOWN scroll the ring. BACK closes the
driver and releases the pins.

**Launcher.** GPIO 11, I2C 12, IR 13, NFC 14, Sub-GHz 15, UART 16, Device header 17,
Modules 18, Settings 19, Storage 20; registry `n=16`; the walks gain a press as before.

**Host tests.** Ring wrap and overwrite counts; every baud and format; the loop pattern with
a match, a flipped bit, drops, truncation and nothing; auto-baud over every vector, the
3 % snap boundary, too few edges, glitches, a constant line; file parse (valid, over 1 kB,
mixed, binary); log numbering, the 1 MiB stop, a card that goes mid-log; the service over the
fake including a mismatched peer, errors and the pins released on every exit; app goldens;
ASan/UBSan clean.

**Emulator.** Test image `storage/v07-uart.toml`: `emu_lab_uart = 1`, 115200 8N1 → `lab:
uart loop 64/64 ok`; at every baud in the list; `emu_lab_uart = 2` with `emu_lab_uart_baud`
9600 while the app is at 115200 → errors counted and shown, `lab: uart loop 64/64 mismatch
first 0`; the peer at 38 400 → Auto-baud logs `lab: autobaud 38400`; a stream scene logged to
`uart_0001.log` and the file's CRC-32 equals the scene's. Production `v07-uart-prod.toml`
only if the probe passes: the loop test through the host peer → `lab: uart loop 64/64 ok`.

**AC.**
1. The 64-byte pattern round-trips with zero errors at 115200 8N1 and at every other baud and format on the host and the test image; a mismatch is reported as errors and never as success.
2. Auto-baud names the baud of every vector within 3 % and says `unknown` otherwise.
3. Every buffer is bounded (ring 4 kB, log buffer 2 kB, send 32 B, file 1 kB, log 1 MiB) and every loss is counted and shown.
4. The pins are released and the driver removed on every exit path; the GPIO app and the UART tool never hold the pins together.
5. The VALIDATION §2 row records the `--uart1-tcp` probe on the S3 model; the production scenario exists exactly when the probe passed.
6. Pure files at 100 % lines; pre-existing scenario changes are row indices and the registry line only.

**Security.** SECURITY_SCOPE §2 (UART monitoring, auto-baud); 3.3 V only; the received data
is the user's own, written only to the user's card. **Budget.** `app_uart` static ≤ 2 kB,
`stark_lab` UART ≤ 1.5 kB, boot heap cost ≤ 3 kB, flash ≤ 12 kB; the 4 kB ring, the driver's
buffer and the 2 kB log buffer are heap, held only while the app is open. **Physical HIL
(V1).** TX wired to RX, a USB-serial adapter, the baud limits, auto-baud on a real stream,
level and series protection, a long log.

---

**As built.** Differences from the plan and the readings the spec left open, each the smallest sound
choice (ADR-0023's STARK-0705 addendum records them):

* **The probe came first and passed.** esp-emu 0.44.0's `--uart1-tcp` bridge round-trips bytes on the S3 model:
  the device's 64-byte pattern reached the host peer intact and 1 000, 3 000 and 20 000 bytes came back identical
  with none lost (docs/VALIDATION.md §2). It has no baud timing: the bytes arrive at once whatever the configured
  baud. So `v07-uart-prod` exists; its peer is the harness option `uart1_peer = "echo"` (`scripts/test_emu.py`,
  unit-tested in `scripts/test_emu_harness.py`). AC 5.
* **Layers.** The pure files are `lab_uart.c`, `lab_autobaud.c` and the session `lab_uart_svc.c` (100 % lines, with
  `uart_views.c` and `uart_log.c` of the app); `stark_lab.c` binds the session. The transport's UART group is the
  specified one plus a `tx` flag on `open` (a monitor never routes TX) and a 32-event queue (the only way the driver
  reports framing, parity and overrun errors); `lab_transport_uart.c` is target-only, the host builds
  `test/host/support/lab_transport_uart_host.c`, the test image's transport carries the group too: still five
  substitutions. New public calls: `stark_lab_uart_open` / `_tx_enable` / `_set_format` / `_poll` / `_ring_read` /
  `_stats` / `_clear` / `_send` / `_loop_test` / `_autobaud` / `_cancel` / `_close` and the pure text helpers.
* **TX is armed like any lab output.** The monitor drives nothing; Send and the loopback test ask the confirmation
  naming `LAB_UART_TX` once per view, and OK arms the pin and routes TX at the weakest drive strength. Leaving the
  view releases both pins and the driver (AC 4); the GPIO app cannot take a held pin (`STARK_ERR_BUSY`, tested at the
  service and through the app).
* **Loopback.** `lab: uart loop <received>/<sent> ok | mismatch first <n> | errors <n> | no data`; a slow or garbling
  peer is a mismatch, never a success. Auto-baud averages jitter over the pulses (the plan's shortest-pulse rule
  alone fails its own ±1 µs vectors above 19 200 baud) and is a status, never a number, when nothing fits.
* **Send file** is `apps/uart_send.txt` (the card has no subdirectories) with the strict grammar `hex:` pairs or
  printable ASCII. **The log** is `logs/uart_NNNN.log`, 2 kB buffer, synced every 4 kB by a close and an append reopen,
  1 MiB, with `uartapp: log closed <name> <n> bytes crc 0x...` (the CRC-32 of exactly what it accepted).
* **App** (Lab category, title "UART", launcher row 16, between Sub-GHz and the Device header). Home: Monitor, Send,
  Loopback test, Auto-baud, Log, Baud, Format. The monitor is a screen of its own (header, counters, 17 rows of 16
  bytes of hex or 48 characters of ASCII from the 4 kB ring, scrolling); the loopback test is a view with its Baud and
  Format rows; Send is the canned list, the file and a byte editor of rows.
* **Vectors.** `scripts/gen_lab_vectors.py` also writes `test/fake/fake_lab_uart_vectors.h`: 60 wire times, 14 ring
  sequences, 21 loopback judgements, 29 rows, 41 send files, 15 + 12 log names, 7 CRC-32s and 72 edge sets with the
  baud an independent Python estimator names; the fake peer's scenes carry the CRC-32 the log scenario expects.
* **Emulator.** Production `v07-uart-prod`: the monitor opens receive-only, the loopback view's pattern comes back
  64/64 through the real driver and a host peer at 115 200, 230 400 and 230 400 8E1. Test image `storage/v07-uart`
  (loop, an echo peer at 9 600 against 115 200 reported as a mismatch, auto-baud 38 400, monitor, send),
  `v07-uart-bauds` (every baud of the list), `v07-uart-formats` (every format) and `v07-uart-log` (the 1 300-byte scene
  logged with the CRC-32 the generator computes, a second file, then the GPIO app opens pin 38). The test-image pokes
  are `emu_lab_uart` (0 silent, 1 loop, 2 echo, 3 text scene, 4 binary scene), `emu_lab_uart_baud`, `emu_lab_uart_fmt`.
* **Pre-existing scenarios edited (row indices, the registry line and one more press where a walk crosses the new
  row, as STARK-0702 and 0704 did).** Registry `n=15` to `n=16` (`uart` after `i2c`): `v0-boot`, `v01-hello`. Launcher
  rows (+1 from the Device header down): `v04-nfc-absent` and `storage/v05-hotplug` (Modules 17 to 18),
  `v02-settings-persist` (Settings 18 to 19), `storage/{v02-eject, v02-log-file}` (Storage 19 to 20). One more press
  where a walk crosses the row, UP from About past it to IR, NFC, Sub-GHz, I2C, GPIO or Hello: `v01-hello`,
  `v04-nfc-absent`, `v07-gpio-prod`, `v07-i2c-prod`, `v07-measure-prod`, `soak/{v03-soak, v04-soak, v06-soak}`,
  `storage/{v03-capture-replay, v03-ir-app, v03-protocols, v03-replay, v04-dump, v04-nfc-app, v04-reads,
  v04-write-readback, v05-hotplug, v06-capture, v06-decode, v06-replay, v06-scan}`; DOWN past it to Modules:
  `v02-no-card` (once), `v04-nfc-absent`, `storage/v05-hotplug`, `soak/v04-soak`, `soak/v05-soak` (once each),
  `soak/v01-soak` (twice); UP from Modules to NFC: `storage/v05-hotplug` (once; when the reader is lost the selection falls to UART, not Modules, so its expectation reads `sel=16 "UART"` there), `soak/v05-soak`.
* **Evidence and cost.** In docs/measurements.md "V0.7 lab tools": boot heap, binary, static RAM and flash per component
  against the budgets, the host and emulator runs. The binary grows by 38.2 kB (the IDF UART driver is 14.1 kB of it, a
  cost the plan's 12 kB did not count) and passes the V0.7 ceiling of ADR-0023 §10, which the task flags and does not move.
* **Not here.** Anything physical, SPI and the self-test.

---

## STARK-0706 — SPI probe on a leased module slot

**Goal.** A probe sends one bounded, confirmed SPI transaction to a device on a module slot
that declares no function, shows what came back, and refuses every other slot, so it cannot
be used to bypass a driver's policy.

**Layers.** L2 `components/stark_lab/lab_spi.c` (pure: eligibility, request and fingerprint,
formatting); L3 transport (SPI group); L3 service; L5 `apps/app_spi`; the module catalogue.

**Files.** `components/stark_lab/{lab_spi.c,lab_spi.h,stark_lab.c,include/stark_lab.h}`,
`components/stark_lab_transport/*` (+ fake), `test/fake/{fake_lab.c,fake_module_catalog.h}`,
`scripts/gen_module_vectors.py` (entry 34), `docs/module-format.md` (the module id and its
`MOD_SPI`-only descriptor, `0x00000008`), `apps/app_spi/*`, `main/{app_registry.c,app_registry.h}`,
`test/host/{test_lab_spi.c,test_lab_service.c,test_module_desc.c,test_ui_spi.c,port/ui_port_spi.c}`,
`test/emu/storage/v07-spi.toml`, `scripts/test_emu.py` (`emu_lab_spi`).

**Transport addition** (production: `stark_module_spi_attach/xfer/detach` on the lease):

```c
stark_err_t stark_lab_transport_spi_xfer(const stark_module_lease_t *l, uint32_t hz, uint8_t mode,
                                         const uint8_t *tx, uint8_t *rx, size_t n);
```

**Service API.**

```c
typedef struct { uint8_t slot; bool eligible; char why[24]; char name[MODULE_NAME_MAX + 1]; } stark_lab_spi_slot_t;
size_t      stark_lab_spi_slots(stark_lab_spi_slot_t *out, size_t max);   /* both slots, with the reason */
stark_err_t stark_lab_spi_request(uint8_t slot, uint32_t hz, uint8_t mode,
                                  const uint8_t *tx, size_t n, stark_lab_spi_req_t *out);
stark_err_t stark_lab_spi_send(const stark_lab_spi_req_t *req, uint8_t *rx); /* consumes the request */
void        stark_lab_spi_cancel(void);
```

**Rules (ADR-0023 §6).** A slot is eligible only when `stark_module_list()` shows it `KNOWN`
and its `declared` bits contain `MOD_SPI` and **nothing else** except `MOD_IRQ`; a slot
declaring `SUBGHZ`, `NFC` or any unknown bit has `why = "owned by <name>"` and is refused;
`GENERIC`, `ABSENT` and `CONFLICT` slots are refused with their reason; slot 1 has no
`MOD_CS` and says so. The check is made again at `request` and at `send`. `send` claims the
slot with `stark_module_claim(slot, MOD_SPI, "spiprobe", &lease)`, attaches, transfers,
detaches and releases, so no lease outlives a transaction and a driver is never starved
(`STARK_ERR_BUSY` is "slot busy"). 1 to 32 bytes; clock from 100 kHz, 250 kHz, 500 kHz, 1 MHz,
2 MHz, 4 MHz; mode 0 to 3. The request holds a fingerprint of the slot, clock, mode and bytes
that the dialog shows; `send` is refused with `STARK_ERR_STATE` for a request that is
missing, already used, cancelled or whose lease generation changed; the request is consumed
before the bus is touched. One transaction per confirmation, no repeat, no stream, no
loop. Every transaction is logged: `lab: spi slot 0 1 MHz mode 0 tx 9f 00 00 00 rx ef 40 18
ff`. Presets in the app: JEDEC ID (`9f` + 3 bytes), Read status (`05` + 1), Dummy read (4 x
`00`).

**Fake SPI devices** (`emu_lab_spi`): 1 a JEDEC flash (`9f` returns `ef 40 18`, `05` returns
status 0, `03` + 3 address bytes streams a counting pattern); 2 an echo (MISO is the previous
MOSI byte); faults `SPI_ERROR` (the transfer fails) and `NO_ANSWER` (MISO all `ff`).

**App.** Lab category, title "SPI". Home: both slots with their reason (`SPI breakout`,
`owned by Sub-GHz`, `no module`, …); OK on an eligible slot opens Setup (Clock, Mode, the
byte editor of STARK-0704, the three presets), then Send, which shows the confirm and, on
OK, the transaction and its MISO bytes in hex and ASCII.

**Launcher.** GPIO 11, I2C 12, IR 13, NFC 14, SPI 15, Sub-GHz 16, UART 17, Device header
18, Modules 19, Settings 20, Storage 21; registry `n=17`; the walks gain a press as before.

**Host tests.** Eligibility for every combination of state and declared bits (`MOD_SPI`
alone and with `MOD_IRQ` eligible; with `SUBGHZ`, `NFC`, an unknown bit, none of them,
`GENERIC`, `ABSENT`, `CONFLICT` not); a slot that changes between request and send; request
consumption, cancel, reuse and a changed lease; length and clock bounds; that **no path
reaches a driver-owned slot** (a CC1101 module in slot 0 with the SPI probe sending
`ff`-`ff` writes: the fake CC1101 sees no transfer, `PATABLE` and `MARCSTATE` unchanged);
the claim released after success, failure and a stale lease; the module catalogue entry
and its descriptor; the app goldens; ASan/UBSan clean.

**Emulator.** `storage/v07-spi.toml`: `emu_mod_slot0 = 34` and `emu_lab_spi = 1`: slot 0
`SPI breakout`, JEDEC preset, confirm → `lab: spi slot 0 1 MHz mode 0 tx 9f 00 00 00 rx 00 ef 40
18`; cancel sends nothing; `emu_lab_spi = 2` echoes; `emu_mod_slot0 = 32` (the CC1101
module) → slot 0 `owned by Sub-GHz`, no send possible, `subghz:` detection unaffected;
`emu_mod_slot0 = 0` → `no module`.

**AC.**
1. A transaction happens only on an eligible slot, after a confirmation, once; the request is consumed before the bus is touched.
2. A slot whose module declares a function (Sub-GHz, NFC or any unknown bit) is refused at the request and at the send; the radio's chip sees no raw transfer (host with the fake CC1101).
3. No lease outlives a transaction; a failure releases it; `BUSY` is reported as a busy slot.
4. Length 1 to 32, six clocks, four modes are enforced; every transaction is logged with MOSI and MISO.
5. The catalogue entry and descriptor are documented and tested; pure files at 100 % lines; pre-existing scenario changes are row indices and the registry line only.

**Security.** The probe never reaches a transmit path (SECURITY_SCOPE §4.3 stays true).
**Budget.** `app_spi` static ≤ 1 kB, boot heap cost ≤ 1 kB, flash ≤ 6 kB. **Physical HIL
(V1).** A SPI breakout slot at 100 kHz to 4 MHz with the panel and SD sharing the bus (no
display corruption, logic-analyser capture), a real flash's JEDEC ID, the refusal on a
Sub-GHz module.

**As built (2026-11-24).**

* **The rule and where it is stated.** A slot is probed only when it reads `KNOWN` and its descriptor declares `MOD_SPI` and nothing else
  except `MOD_IRQ`: `stark_lab_spi_entry_ok()` in `stark_lab_transport.h`, one inline predicate. The service judges it at the
  request, at the send before the claim and again after it, the transport judges it a fourth time on the live table before it
  attaches anything, and `scripts/gen_lab_vectors.py` restates it independently (220 vectors) for the tests to compare against.
  The reason text is `lab_spi_judge()`'s: `no chip select` (slot 1, always), `no module`, `generic module`, `unsupported module`,
  `conflict`, `owned by Sub-GHz | NFC | IR | unknown`, `no SPI declared`. AC 1, AC 2.
* **Layers.** `lab_spi.c` is pure (100 % lines, with `spi_views.c`): the judgement, the request and its FNV-1a fingerprint (slot,
  clock, mode, bytes, the module's id, revision and declared bits), the single-use arm, the claim-use-release and the log text over
  an injected table, lease and bus. `stark_lab.c` binds it under a mutex of its own. The transport's SPI group is the specified
  `stark_lab_transport_spi_xfer(lease, hz, mode, tx, rx, n)` (`lab_transport_spi.c`, target-only; it calls `stark_module_spi_attach`,
  `_xfer` and `_detach` and no SPI driver, so `check_layers.py` and `check.sh` are unchanged; the host builds a shim, the test image's
  transport carries the group: still five substitutions). There is no call that names a pin, so only the lease's chip select can
  be asserted and the panel's and the card's devices on SPI2 are out of reach.
* **The arm is the request** (ADR-0023 0706 addendum 2): `stark_lab_spi_request()` validates, judges and records the fingerprint,
  `stark_lab_spi_send()` spends it before anything else, refuses a request that is missing, used, cancelled, older than 30 s, changed
  in any field or for another module (`STARK_ERR_STATE`) or whose slot stopped being eligible (`STARK_ERR_NOT_SUPPORTED`), then
  claims `MOD_SPI` as `spiprobe`, judges again, transfers and releases in every outcome. `BUSY` is `lab: spi slot 0 busy`. AC 1, AC 3.
* **Limits** (constants): 1 to 32 bytes, the six clocks 100 kHz to 4 MHz, modes 0 to 3, checked by the service and again by the
  transport; every transaction is logged with MOSI and MISO (`lab: spi slot 0 1 MHz mode 0 tx 9f 00 00 00 rx 00 ef 40 18`). AC 4.
* **App** (Lab category, title "SPI", launcher row 15 between NFC and Sub-GHz). Home: both slots with the module's name or the
  reason, redrawn on `STARK_SYS_MODULE`; OK acts on the table as it is then. A refused slot is an alert (`No probe`). Setup: Clock,
  Mode, the presets JEDEC ID, Read status and Dummy read (which move the selection to Send), Bytes, Nibble, the byte rows, Send, and
  after a send the answer as hex and ASCII rows of eight (the selection moves to the first). Send asks the confirmation naming slot,
  clock, mode and bytes ("Own hardware only"); BACK sends nothing, OK makes that one transaction, a second press asks again.
* **Catalogue entry 34** (`SPI breakout`, id `0x0B01`, `0x00000008`) is appended by `scripts/gen_module_vectors.py` and documented in
  `docs/module-format.md`; entries 1 to 33 keep their meaning, and entries 2 (`0x18`) and 3 (`0x08`) were already eligible. AC 5.
* **Fake devices and pokes.** `fake_lab.c` gains the SPI model: none (MISO idles low), a JEDEC flash (`9f` returns `ef 40 18`,
  `05` status 0, `03` plus an address a counting pattern, everything else ignored: no state), an echo, the faults `SPI_ERROR` and
  `SPI_NO_ANSWER` (appended to `fake_lab_fault_t`) and a binding for a chip it does not know. Test-image pokes: `emu_lab_spi` (0, 1, 2)
  and `emu_lab_fault` 4 and 5.
* **The radio sees nothing.** `test_lab_spi` puts the fake CC1101 behind slot 0 with the CC1101 module's descriptor: a PATABLE burst,
  an `STX` strobe and 32 bytes of `ff` are refused at the request, at a hand-made send and at the transport with a lease the radio's own
  driver could hold; its transfers, PATABLE writes, strobes and MARCSTATE do not move; the same harness on an eligible slot does reach
  the chip (the control). AC 2.
* **Emulator.** Production `v07-spi-prod`: slot 0 reads generic (esp-emu answers at 0x50) and slot 1 has no chip select, both refused
  with an alert, no claim, no transfer. Test image `storage/v07-spi` (20 s of virtual time at most): entry 34 and a flash: cancel sends
  nothing, OK one transaction `rx 00 ef 40 18`, a second press asks again, an echo `rx 00 9f 00 00`, then the CC1101 module (`owned by
  Sub-GHz`, an alert, the Sub-GHz detection and its capability unchanged, never claimed by the probe) and an empty slot (`no module`).
* **Pre-existing scenarios edited (row indices, the registry line and one more press where a walk crosses the new row, as STARK-0702,
  0704 and 0705 did).** Registry `n=16` to `n=17` (`spi` after `i2c`): `v0-boot`, `v01-hello`. Launcher rows (+1 from Sub-GHz down):
  `v07-uart-prod`, `storage/{v07-uart, v07-uart-log}` (UART 16 to 17), `v04-nfc-absent` and `storage/v05-hotplug` (Modules 18 to 19),
  `v02-settings-persist` (Settings 19 to 20), `storage/{v02-eject, v02-log-file}` (Storage 20 to 21), `soak/v06-soak` and
  `storage/{v06-capture, v06-decode, v06-replay, v06-scan}` (Sub-GHz 15 to 16). One more press where a walk crosses the row, UP from
  the Device header past it to NFC, IR, I2C, GPIO or Hello: `v01-hello`, `v04-nfc-absent`, `v07-gpio-prod`, `v07-i2c-prod`,
  `v07-measure-prod`, `soak/{v03-soak, v04-soak}`, `storage/v07-uart-log` (the walk from UART to GPIO), `storage/{v03-capture-replay, v03-ir-app, v03-protocols, v03-replay, v04-dump,
  v04-nfc-app, v04-reads, v04-write-readback}`; DOWN past it from IR or NFC to UART: `v02-no-card`, `v04-nfc-absent`, `soak/v04-soak`,
  `soak/v05-soak` (once each), `soak/v01-soak` (twice); and `storage/v05-hotplug` (UP once on the first walk and once from Modules to
  NFC, DOWN once; when the reader is lost the selection now falls to SPI, not UART, so its expectation reads `sel=15 "SPI"`),
  `soak/v05-soak` (UP once). Walks that end at Sub-GHz cross the row only on the way up from UART and need no press.
* **Not edited, against the plan's file list:** `test/host/test_lab_service.c` tests the production pad transport over the fake HAL;
  the SPI group is not over the HAL and its host tests are `test_lab_spi.c` (the transport's guard through the host shim), so
  that file is unchanged.
* **Evidence and cost.** In docs/measurements.md "V0.7 lab tools": boot heap, binary, static RAM and flash against the budgets
  (app static ≤ 1 kB, boot heap ≤ 1 kB, flash ≤ 6 kB), and the host and emulator runs.
* **Not here.** Anything physical (a signal on a pin, a real flash, the panel and the card staying intact), and the self-test.

---

## STARK-0707 — Self-test and report export

**Goal.** The Self-Test app runs every automated check, guides the operator through the
attested ones, labels each result for what it is, and writes a bounded report to the card.

**Layers.** L2 `components/stark_diag/{selftest_core.c,selftest_report.c}` (pure: the check
table runner, result table, report formatter over an injected clock and sink); L3
`stark_diag` (events, app-facing API); root `main/{selftest_checks.c,selftest_export.c}`
(the checks and the file write: the root may require anything, so `stark_diag` gains no
edge); L5 `apps/app_selftest`; registry.

**Files.** `components/stark_diag/{selftest_core.c,selftest_core.h,selftest_report.c,stark_diag.c,include/stark_diag.h}`,
`main/{selftest_checks.c,selftest_export.c,stark_main.c,app_registry.c,app_registry.h,CMakeLists.txt}`,
`apps/app_selftest/*`, `test/host/{test_selftest_core.c,test_selftest_report.c,test_selftest_checks.c,test_ui_selftest.c,port/ui_port_selftest.c}`,
`test/emu/v07-selftest-prod.toml`, `test/emu/storage/v07-selftest.toml`, ARCHITECTURE §6.9a.

**API** (`stark_diag.h`, additions):

```c
typedef enum { ST_NOT_RUN, ST_PASS, ST_FAIL, ST_SKIP, ST_ATTESTED } stark_selftest_result_t;
typedef struct { const char *name; bool attested; stark_selftest_result_t (*run)(char *evidence, size_t cap); } stark_selftest_check_t;
#define STARK_SYS_SELFTEST 9u   /* arg: STARK_SELFTEST_EVT_STEP, STARK_SELFTEST_EVT_DONE */
stark_err_t stark_selftest_register(const stark_selftest_check_t *table, size_t n);
stark_err_t stark_selftest_run(size_t index);         /* one check, on the caller (the app worker) */
void        stark_selftest_report(size_t index, stark_selftest_result_t r, const char *evidence);
size_t      stark_selftest_results(stark_selftest_row_t *out, size_t max);
```

**Checks** (`main/selftest_checks.c`, run in this order on the app worker, each with a
deadline and a one-line evidence string of at most 48 characters):

| # | Check | How | Kind | Result |
| --- | --- | --- | --- | --- |
| 1 | RAM | one block of min(32 kB, a quarter of the largest free block), never taking free heap below 128 kB; walking ones, 0x00, 0xFF, 0xAA, 0x55 and address-in-address; freed | automated | pass / fail |
| 2 | Flash | `esp_flash_get_size()` equals the image header's size; two read-only SHA-256 passes over the running image agree; nothing is erased or written | automated | pass / fail |
| 3 | Settings | `stark_settings` loads and a read-back of one value matches (no write) | automated | pass / fail |
| 4 | Storage | no card: skip (with the state); a card: a 4 kB write, read-back and delete in a temp file | automated | pass / fail / skip |
| 5 | Module bus | the module table agrees with address probes of 0x50 and 0x51 (a descriptor that says "present" must ACK) | automated | pass / fail |
| 6 | Events and stacks | event drops 0 and every task's stack free ≥ 256 B in the `stark_diag` snapshot | automated | pass / fail |
| 7 | Buttons | the app asks for each key in turn within 30 s; the input service's own key events are the observation | automated by events | pass / fail (names the missing keys) |
| 8 | Display | colour bars and a grey ramp; OK is "looks right", BACK is "not right" | attested | attested / fail |
| 9 | Buzzer | three tones; OK "heard", BACK "not heard" | attested | attested / fail |
| 10 | Status LED | "does the LED blink once a second?" | attested | attested / fail |

An attested result is never `pass`: the device cannot see or hear itself. The summary reads
`7 pass  3 attested  0 fail  0 skip`. Fault injection for the host: every check has an
injected-failure variant through the table, and the core's behaviour on a check that
overruns its deadline (`ST_FAIL`, `timeout`) and on one that crashes the contained app
(`app_fault`: the run ends, the table keeps what finished) is tested.

**Report** (`selftest_export.c`): `logs/report_NNNN.txt`, at most 16 kB, text, streamed
through a cursor formatter like STARK-0603's (no whole-file buffer): firmware version and
build id, board name, uptime, the `stark_diag` snapshot and task table, the module table,
the storage state, every self-test row with its result and evidence, and the tail of the log
ring (at most 4 kB), with control characters other than newline replaced by `.` and nothing
else collected (no settings values, no file contents). Without a card the report is shown and
logged (`selftest: export skipped (no card)`). The report stays on the device (SECURITY_SCOPE
§2); nothing is sent.

**App.** System category, title "Self-Test" (after Diagnostics). Home: Run all, one row per
check with its result, Export report. Run all executes the automated checks and then walks
the operator through buttons, display, buzzer and LED; BACK abandons the walk (the rest read
`not run`). The summary and each row are logged (`selftest: ram pass 32768 B`, `selftest:
display attested`).

**Launcher.** The System category gains a row at 3, so every later row shifts by one (end
state in the header: Tests header 4, … Storage 22); the registry line becomes `n=18`; every
pre-existing scenario that walks past the System rows gains a press or a changed index,
each explained.

**Host tests.** The core: ordering, deadlines, results, the summary arithmetic, a check
returning an unknown value, registration limits, a check that overruns; each check against
an injected failing and passing environment (a corrupted RAM word, a flash size mismatch, a
digest mismatch, NVS unreadable, a card that fails at each step of the write, a module that
declares and does not ACK, a drop count of 1, a stack of 128 B); the report: bounds (a log
tail of exactly 4 kB, 16 kB total), control-character replacement, every row present, a
sink that fails mid-way (no partial file kept), reading back what was written; the app
goldens; ASan/UBSan clean.

**Emulator.** Production `v07-selftest-prod.toml`: Run all → RAM, flash, settings, module
bus, events and stacks `pass`; storage `skip` (no card is modelled); the attested checks
walked with OK and the buttons check with injected keys → the summary `6 pass  3 attested
0 fail  1 skip` as logged; heap back to baseline. The flash check passing in the emulator shows the check's
logic, not the chip. Test image `storage/v07-selftest.toml`: storage `pass`; the report
written as `report_0001.txt` and read back (bounded, every row present); `emu_medium_present
= 0` mid-run → storage `fail`, no panic; `emu_mod_fault` → module bus `fail`; the other
faults are host-only.

**AC.**
1. Every automated check passes in a healthy environment and fails when its fault is injected (host: all; test image: storage and the module bus).
2. An operator-attested check is recorded `attested` and never `pass`; BACK on one records `fail`.
3. The report is at most 16 kB, contains no control characters, lists every row, is written whole or not at all, and is never sent anywhere.
4. The RAM check never takes free heap below 128 kB and frees its block; the flash check writes and erases nothing (host assertions on the injected flash).
5. The root menu heap after leaving the app is within 1 kB of before; drops 0; pre-existing scenario changes are row indices and the registry line only; pure files at 100 % lines.

**Security.** Local only (SECURITY_SCOPE §2); no credential or setting value is exported.
**Budget.** `app_selftest` + core static ≤ 2.5 kB, boot heap cost ≤ 2.5 kB, flash ≤ 8 kB; the
RAM-check block is transient. **Physical HIL (V1).** The whole self-test on the breadboard
with each attested check really observed; flash and RAM on silicon; the report from a real
card.

**As built (2026-11-24).** Differences from the plan and the readings the spec left open are ADR-0023's 0707 addendum; the short
version, with the files that carry each point:

* **Layers and files.** `components/stark_diag/{selftest_core.c, selftest_report.c}` are the pure runner and the pure cursor
  formatter; `selftest_svc.c` (not in the plan's list) is the one instance behind the `stark_selftest_*()` calls with the log lines
  and the events, host-compilable so the UI port runs it unchanged (`stark_diag.c` only hands it the clock and a mutex);
  `include/selftest_report.h` is public because the root writes the report. The checks and the export are the root's and **pure over
  one table of calls** (`main/selftest_env.h`, `selftest_checks.c`, `selftest_export.c`, `selftest_sha256.c`), with the target binding
  in `main/selftest_target.c` (not in the plan's list: the plan's `selftest_checks.c` could not be both host-tested and bound to the
  services). `apps/app_selftest/{app_selftest.c, selftest_views.c, selftestapp.h}`; the launcher row and registry line; ARCHITECTURE
  §6.9a. Additions to existing components: `stark_settings_source()` (a store that could not be opened must fail the settings check)
  and `stark_log_ring_tail()` / `log_ring_tail()` (the report's log tail, without consuming the ring the storage service drains).
* **The runner (AC 1, AC 2).** Ten checks in the plan's order; a check with `run == NULL` (Buttons, Display, Buzzer, Status LED) is
  recorded by the app through `stark_selftest_report()`. A 10 s deadline judged on return, an unknown value `fail`, `app_fault` for a
  run that never returned, evidence at most 48 characters without control characters, clearing a row silent. **Attested is never
  `pass`:** the walk's yes is `attested`, its no is `fail` and ends the walk, and `test_selftest_views`, `test_ui_selftest` and the
  emulator scenarios assert it from every side.
* **Checks (AC 1, AC 4).** RAM (a block of at most 32 kB, a quarter of the largest free block and never taking free heap under 128 kB,
  13 patterns including address-in-address, freed in every outcome; the heap floor is swept in `test_selftest_checks` and the
  emulator's `min=` free heap reads 200 196 B on the production image and 183 324 B on the test image), Flash (chip size against
  the bootloader header's size nibble, then two read-only SHA-256 passes over the running image, whose length is found by walking the
  image header; the model has no write or erase to call and `scripts/check.sh` `selftest-flash-readonly` refuses one in the source),
  Settings (read twice, in range, store not RAM-only), Storage (skip, fail or pass by the card's state; a 4 kB atomic file written,
  read back and removed), Module bus (the table against address probes both ways, one retry for a stale table, a bus fault not
  retried), Events and stacks (drops 0, every task at least 256 B free; 12 tasks, least 568 B on both images).
* **The walk (AC 2).** Buttons observes the six keys on their press in any order and fails after 30 s naming the missing ones;
  Display shows the bars and the ramp; Buzzer plays three tones (UP again); Status LED asks. OK is yes, BACK is no and ends the walk;
  an answer needs its press to have arrived in its step, so the release of the key that finished Buttons cannot answer Display.
* **The report (AC 3).** `logs/report_NNNN.txt` through the formatter into an atomic file, at most 16 384 bytes with a truncation
  marker and a log tail of at most 4 096, every control character a `.` in every field, read back and compared (length and CRC-32) before
  the app says it is saved, a file never left behind, nothing sent anywhere. Without a card: `No card`, `selftest: export skipped (no card)`.
* **Emulator (AC 1, AC 4, AC 5).** Production `v07-selftest-prod`: `6 pass  3 attested  0 fail  1 skip` as logged, heap before and
  after equal (Δ 0 B). Test image `storage/v07-selftest`: `7 pass  3 attested  0 fail  0 skip`, `report_0001.txt` and `report_0002.txt`
  written and read back (1 447 B each, a count), heap Δ 96 B; and `storage/v07-selftest-faults` (a second file, so each stays far under
  20 s): the card pulled mid-session is `storage fail removed` (a mounted card that went away is a fault, an absent one a skip), every
  module probe timing out is `module bus fail probe 0x50 failed: Timeout`, the other four still pass, BACK on the display question ends
  the walk. **A card failing in the middle of the 4 kB write cannot be timed by a poke** (the storage service notices a pulled card within
  150 ms, a check lasts a few milliseconds), so every step of that failure is host-only, as are the corrupted RAM word, the flash size and
  digest mismatches, NVS unreadable, a drop and a thin stack; the plan listed `emu_medium_present = 0` mid-run as `fail`.
* **Pre-existing scenarios edited (row indices, the registry line, and one more press where a walk crosses the new row, as STARK-0706
  did).** Registry `n=17` to `n=18` (`selftest` after `diagnostics`): `v0-boot`, `v01-hello`. Launcher rows (+1 from App Test down):
  `v01-hello`, `v02-settings-persist`, `v04-nfc-absent`, `v07-gpio-prod`, `v07-i2c-prod`, `v07-measure-prod`, `v07-spi-prod`,
  `v07-uart-prod`, `soak/v06-soak`, `storage/{v02-eject, v02-log-file, v03-ir-app, v04-nfc-app, v05-hotplug, v06-capture, v06-decode,
  v06-replay, v06-scan, v07-gpio, v07-gpio-pwm, v07-i2c, v07-i2c-bus, v07-measure, v07-uart, v07-uart-log}` and the walks below. One more DOWN press
  where a walk from About crosses Self-Test on its way to App Test or beyond (every later press and `end_ms` moved by the spacing):
  `v0-input-matrix`, `v01-app-lifecycle`, `v01-dialog`, `v01-displaytest`, `v01-navigation`, `v03-ir-loopback`, `v03-ir-noloop`,
  `storage/{v07-gpio, v07-gpio-pwm, v07-i2c, v07-i2c-bus, v07-measure}`; and in the soaks, `soak/v01-soak` (the walk from Diagnostics to App Test, twice:
  one more DOWN each, no later press moved) and `soak/v03-soak` (UP from App Test to Storage crosses the row on the way up: one more UP). `v02-no-card` walks every app, so it now opens Self-Test too (DOWN, OK,
  BACK and `app: start selftest` / `app: stop selftest`, 1.1 s added). `storage/v05-spi-traffic`: its second DOWN now lands on Self-Test,
  so the expectation reads `sel=3 "Self-Test"` where it read `sel=4 "App Test"`.
* **Evidence and cost.** In docs/measurements.md "V0.7 lab tools": boot heap 1.34 kB against the 2.5 kB budget (V0.7 total 8.8 kB of
  16 kB), static RAM about 1.3 kB against 2.5 kB, and **flash 15.2 kB against the 8 kB budget (flagged, 7.2 kB over)**: the checks'
  messages, the image walk, the SHA-256 and the report formatter are the bulk. The V0.7 binary ceiling was passed at STARK-0705 and
  STARK-0708 restates it.
* **Not here.** A person seeing, hearing and watching (the attested checks), the flash and RAM checks on silicon, a report from a real
  card (ROADMAP V1 exit 13), and the V0.7 exit work (STARK-0708).

---

## STARK-0708 — V0.7 exit: soak, measurements, V1 lab-tools checklist, LVGL scoring

**Goal.** The software halves are proven end to end and measured; the physical halves are
written down as blank V1 checks; ADR-0005's V0.7 trigger is scored.

**Files.** `test/emu/soak/v07-soak.toml` (test image, 60 s: pins and a hot-plug
withdrawal, output, toggle, contention and pulse, PWM wired to a measured pad, an I²C scan,
read, confirmed write and refusal, UART loop, auto-baud and a log, an SPI probe, the
self-test with an export; drops 0, heap Δ ≤ 1 kB), `.github/workflows/ci.yml` (soak step),
`docs/bringup/v1-labtools.md`, `docs/VALIDATION.md` §3.10, `docs/measurements.md`,
`ROADMAP.md` (status), `README.md`, `TESTING.md` (the two V0.7 rows now say what is built:
the I²C scan scenario finds 0x50 on the production image; the UART scenario depends on the
STARK-0705 probe), `WOKWI.md` (the `sim/diagram.i2c.json` row is removed: it will not be
created), `ARCHITECTURE.md` §6.9 (V0.7 rows), `DECISIONS.md` (ADR-0005 addendum with the
scoring, ADR-0023 addendum with the readings the tasks recorded).

**Soak.** Two passes of about 30 s in one scenario, like V0.4 to V0.6, each running the full
sequence above through the production services and apps over the fake. The `expect` list is
the whole sequence in order, twice; `forbid` pins every refusal and failure line that must
not appear unprompted (`lab: contention` only after the injected short, `lab: i2c write
refused` only for the EEPROM, `lab: spi` refusals only for the Sub-GHz module), and
`forbid_after` pins that nothing drives a pin after its release. Gates are those of the
earlier soaks: `drops=0` and first versus last root `stark_diag` heap within 1 kB.

**Bring-up checklist** (`docs/bringup/v1-labtools.md`, blank, lab- and own-equipment-only):
each check has how, a pass criterion, and an empty result and evidence column. Groups:
pins (the offered set on the board; every reserved pin refused; 38 and 39; slot pins with
and without a module; hot-plug withdrawal; weakest drive into a known load; pulls;
hi-Z on exit; contention detection with a deliberate short through a resistor); PWM and
pulse on a logic analyser (100 Hz, 1 kHz, 40 kHz, duty steps, pulse widths and jitter);
measurement (1 Hz to 50 kHz against a generator, ISR latency, the wired loop, the
50 kHz limit, a noisy edge); I²C (real devices at their addresses, 100 and 400 kHz
waveforms and pull-ups, a pulled device mid-sweep, bus recovery, the refused EEPROM and
PN532 writes, hints against real parts); SPI (a breakout slot at each clock with the panel
and SD running, a real flash's ID, the refusal on a Sub-GHz module, display integrity);
UART (loopback at 115200 and at the baud limits, a USB-serial adapter, each format, auto-baud
on a real stream, 3.3 V level and series protection, a long SD log, a pulled card); self-test
(each check on silicon, each attested check really observed, the report from a real card).
About 32 checks, numbered like `docs/bringup/v1-subghz.md`.

**LVGL scoring** (ADR-0005 addendum): each trigger scored against the built apps with the
evidence (the UART monitor is scrollable text; whether any app needed animation, a chart or
an on-screen keyboard); fewer than two true keeps the in-house UI and says what would change
the answer; two or more raises a new ADR instead of deciding here.

**Measurements** (`docs/measurements.md` "V0.7"): production boot heap (from 240 732 B;
gate ≥ 200 kB, ceiling −16 kB), test image boot heap, binary (from 483 216 B, ceiling +52
kB), per-component flash and static RAM, the stack peak of the app worker over the soak (the
fill-pattern method of STARK-0606; the UART and measurement views are its deepest), transient
buffers, host coverage of every pure file, test counts, the soak's wall time, the
before/after of the earlier soaks (gates unchanged), and blank V1 rows.

**AC.**
1. Every exit criterion's software half has its evidence named in measurements.
2. `docs/bringup/v1-labtools.md` lists every physical half as a blank check.
3. Production boot heap ≥ 200 kB and within the 16 kB ceiling of V0.6's 240 732 B; heap, binary, static RAM, flash and stack peaks recorded with deltas.
4. The soak passes in CI; the earlier soaks still pass unchanged.
5. ADR-0005 carries the LVGL scoring; ROADMAP V0.7 says "complete (software / lab-protocol-verified)" with V1 exit 13 pointing at the checklist.

**Security.** None new. **Physical HIL.** The whole of `docs/bringup/v1-labtools.md`.

**As built (2026-11-24).** Differences from the plan and the choices the spec left open are ADR-0023's 0708 addendum and ADR-0005's
addendum; the short version, with the files that carry each point:

* **No firmware changed.** `idf.py build` of this tree is byte-identical in size to STARK-0707's (572 016 B); the task adds
  `test/emu/soak/v07-soak.toml`, `scripts/emu_shards.py` and `scripts/test_emu_shards.py`, the CI workflow, the V1 checklist and the
  documents. No scenario, golden or source file of an earlier task changed, **except** the pre-existing files listed at the end.
* **The soak is two passes of about 60 s, not 30 s** (122.5 s of emulated time, wall cap 3 600 s): the five tools in the order
  Self-Test (Run all, the walk, an export), GPIO (a confirmed drive, a contention against an injected short, PWM with a wire from pad
  38 to 39, a pulse, an external source measured on pad 39, pin 40 withdrawn by a module appearing), I²C (the scan, a confirmed
  write to 0x68, a refused write to the module EEPROM at 0x50), SPI (one confirmed transaction on the breakout, then the refusal
  once the slot belongs to the Sub-GHz module) and UART (the loopback, then a logged monitor). The PN532 is switched off so NFC is
  dimmed and skipped by every launcher walk (each walk's press count was read from real `menu: sel=` lines and the `expect` list pins
  the rows reached: Self-Test 3, GPIO 12, I2C 13, SPI 16, UART 18). The launcher forgets its selection when the module table changes, and a view's home list goes back to its
  first row after a view closes: both are why the keys count from the top (the existing scenarios do the same). Plan against actual
  is in the addendum, point 6.
* **The gates are those of the earlier soaks:** `drops=0` on every `stark_diag` line, first against last root heap within 1 kB, the
  last line taken at the launcher (121 s in), `heap_min` 200 000. `forbid` pins every refusal and failure that must not appear
  unprompted: a contention on any pin but 38, a refused I²C read, a write refusal other than the module EEPROM's, a SPI refusal other
  than the Sub-GHz module's, `lab init failed`, a failed log or export, every self-test failure, `panic`; `forbid_between` pins that
  nothing is armed, driven, written or sent before its confirmation, that pin 40 is not driven after its withdrawal, and that nothing
  reaches the SPI slot once it belongs to the Sub-GHz module (anchored on the first occurrence, so pass 1; pass 2 is pinned line by
  line by `expect`). Results: both passes complete, root heap 217 580 → 217 484 B (Δ 96 B), `drops=0` on all 13 lines, stack peaks
  and the other figures in docs/measurements.md "V0.7 exit". A first exploratory run found that a UART peer left talking also
  drove pad 39 in the next pass's measurement (34.86 kHz): the soak now silences the peer after the UART section.
* **CI.** `.github/workflows/ci.yml`: `emu-storage-image` builds the test image once and uploads it, `esp-emulator-storage-shard` is a
  matrix of four over `scripts/emu_shards.py`'s deterministic partition (longest first by emulated time plus 20 s of boot, ties to
  the lowest shard; every scenario in exactly one shard, checked in CI and by `test_emu_shards.py`), `esp-emulator-storage` is the
  required check that waits for them all, and the soaks are a matrix (`esp-emulator-soak-run`) behind `esp-emulator-soak`. The step
  name that said "three allowed substitutions" already said "five" (STARK-0701).
* **Restated budget (ADR-0023, 0708 addendum):** plan +52 kB, actual +88 800 B, new ceiling +90 kB (≤ 573 216 B); the boot-heap gate
  (200 kB) and budget (16 kB) unchanged and reported: 231 952 B, 8 780 B spent.
* **LVGL (ADR-0005 addendum):** one trigger of four, the in-house UI stays.
* **V1.** `docs/bringup/v1-labtools.md`: 36 blank checks. The plan's PWM-into-RX loop is restated as independent references on each
  side (check 17); the DevKitC GPIO 38 LED caveat, 3.3 V only and series protection, and the lab header as a V1 hardware requirement
  are in it.
* **Pre-existing files edited, and why:** `.github/workflows/ci.yml` (the jobs above); `scripts/test_emu.py`: **not edited** (the shard
  list is passed to `test_emu.sh` as arguments); `ROADMAP.md`, `README.md`, `TESTING.md`, `WOKWI.md`, `ARCHITECTURE.md` (§6.9 row),
  `docs/VALIDATION.md`, `docs/measurements.md`, `DECISIONS.md` (the two addenda and the ADR-0023 status line), `TASKS.md` (this note).
  No scenario was edited by this task.
* **Not here.** Anything physical: every row of `docs/bringup/v1-labtools.md` is blank, and the V0.7 exit criteria are claimed only
  as software / lab-protocol verified.

---

# V1 prototype — preparation without hardware

**Scope source:** [ROADMAP.md](ROADMAP.md) "V1 prototype". V0 to V0.7 are complete in
software; the V1 prototype needs the breadboard, its parts and the instruments of
`docs/bringup/*.md`. The tasks in this section are the work that needs **no hardware**:
tooling and documents that make the physical bring-up cheaper to start. None of them
claims a V1 exit criterion. Task numbers continue at STARK-0801.

## STARK-0801 — `fmt.sh` skips `.venv/` and runs on macOS bash 3.2

**Goal.** The formatter check works on the maintainer's machine as documented: a
repository-root `.venv/` (the host tests' CMake and gcovr) is not formatted, and the script
runs under the bash 3.2 that macOS ships.

**Files.** `scripts/fmt.sh`, `scripts/test_fmt.py` (new), `docs/DEVELOPMENT.md` §7,
`TASKS.md` (this entry).

**Deps.** none.

**Notes.** Found while setting up a new macOS machine (2026-11-26): with `.venv/` at the root,
`scripts/fmt.sh --check` reported the bundled Python headers as unformatted, and
`mapfile -d` (bash 4.4) does not exist in macOS's `/bin/bash` 3.2. CI was green because
its checkout has no `.venv/` and ubuntu-24.04 has bash 5.

**AC.**
1. `scripts/fmt.sh` excludes `*/.venv/*` beside the existing build, managed-component and
   `.git` exclusions; nothing else is excluded or added.
2. The source list is gathered without `mapfile`, so the script runs under bash 3.2;
   file names with spaces stay one argument.
3. `scripts/test_fmt.py` (run by `check.sh`'s `script-unit-tests`) proves, with a stub
   formatter in a throwaway tree, that exactly our sources reach clang-format in both modes,
   that `--check` fails when the formatter reports a diff, and that a path with spaces is
   one file; the tests fail against the previous `fmt.sh`.
4. `scripts/fmt.sh --check` with clang-format 18 is clean on the tree with a populated
   `.venv/`; `scripts/check.sh` passes.
5. `docs/DEVELOPMENT.md` §7 documents the `.venv` host-tool setup and running clang-format
   18 from an `ubuntu:24.04` container.

**Security.** None. **Physical HIL.** None.

---

## STARK-0802 — V1 prototype parts and instruments list, prototype circuit values

**Goal.** One list of everything the V1 breadboard and its five bring-up procedures need,
so parts can be bought and instruments borrowed before the first check, and the three
circuit values the procedures measure against but no document chose are decided.

**Files.** `docs/bringup/v1-parts.md` (new), `DECISIONS.md` (ADR-0024), `HARDWARE.md` §3
(pointer), `ROADMAP.md` "V1 prototype" (pointer), `TASKS.md` (this entry).

**Deps.** none.

**AC.**
1. Every part and instrument named in HARDWARE §3 and in `docs/bringup/v1-ir.md`,
   `v1-nfc.md`, `v1-modules.md`, `v1-subghz.md` and `v1-labtools.md` appears in the list
   with a quantity, a rule and the procedure that needs it.
2. The list chooses the IR driver and receiver-filter values (v1-ir check 3), the card
   breakout's MISO rule (V1 exit 8, v1-modules check 14), the I²C pull-ups (v1-modules check
   5, v1-labtools check 21) and the ID EEPROM straps and programming voltage; ADR-0024 records
   each with the alternatives rejected.
3. Nothing in the list puts more than 3.3 V on a GPIO or bus; the one 5 V node (the IR LED)
   is named.
4. No procedure, firmware source, test or limit changes; no V1 exit criterion is claimed.
5. HARDWARE §3 and ROADMAP "V1 prototype" point to the list.

**Security.** None (SECURITY_SCOPE §1, §2: own parts only). **Physical HIL.** None: the list
is read, not executed.

---

## STARK-0803 — 24C02 images for an external programmer

**Goal.** The ID EEPROMs of the V1 procedures can be programmed from the same descriptors the
firmware's parser is tested on, without hand-copying bytes.

**Files.** `scripts/gen_module_vectors.py` (`--list`, `--emit`), `scripts/test_gen_module_vectors.py`,
`docs/module-format.md` ("Programming a chip"), `docs/bringup/v1-parts.md` §3.4,
`docs/bringup/v1-modules.md` (setup row), `TASKS.md` (this entry).

**Deps.** STARK-0802.

**AC.**
1. `--emit DIR [LABEL ...]` writes every catalogue entry, or the labels given, as
   `DIR/NN_label.bin`: 256 bytes, the descriptor at offset 0, 0xFF after it; `NN` is the
   1-based catalogue index. `--list` prints index, label and expected result.
2. A test reads the images back from the committed `test/fake/fake_module_catalog.h` text and
   proves every emitted file starts with exactly those 32 bytes; a second decodes the bring-up
   modules (CC1101, SPI breakout, NFC carrier) with `struct` and `binascii`'s CRC, independently
   of the encoder; the blank and bad-CRC chips are what MOD check 3 needs.
3. An unknown label writes nothing and exits 2; a label without `--emit` is a usage error.
4. `--check` and the generated header are unchanged; no firmware source changes (the firmware
   still has no encoder and cannot write a chip).
5. The procedure documents name the command.

**Security.** None: a descriptor is metadata, not a credential (docs/module-format.md).
**Physical HIL.** Programming and reading a real chip is v1-modules check 1.

---

## STARK-0804 — V1 core bring-up procedure (exits 2–8)

**Goal.** The platform's own physical gates (ROADMAP V1 exits 2–8: boot time, first pixel,
refresh, FPS, key latency, overruns, the records, the pin map, and the V0.2 storage gates)
have a numbered procedure like the radio and lab ones, instead of TESTING §5's abbreviated
list.

**Files.** `docs/bringup/v1-core.md` (new), `TESTING.md` §5 (pointer), `ROADMAP.md` "V1
prototype" (pointer), `docs/bringup/v1-parts.md` (link), `TASKS.md` (this entry).

**Deps.** STARK-0802.

**AC.**
1. Every gate in ROADMAP V1 exits 2–8 and every item of TESTING §5's abbreviated checklist and
   V0.2 storage paragraph is a numbered check with how, a pass criterion, and blank result and
   evidence columns.
2. Each check names the log line or instrument it reads; every quoted log line exists in the
   firmware as written (checked against the sources).
3. The setup names the breadboard build setting the default would get wrong
   (`STARK_DISPLAY_SPI_HZ` defaults to the PCB's 40 MHz) and the panel settings to record.
4. No firmware, test, limit or gate changes; no V1 exit is claimed.

**Security.** None. **Physical HIL.** The whole of `docs/bringup/v1-core.md`.

---

## STARK-0805 — Replay emulator scenarios on the breadboard and check the log

**Goal.** The production-image esp-emulator scenarios already state, line by line, what the
firmware must print for each V0–V0.7 functional flow. Make them usable on silicon for ROADMAP
V1 exit 1: the same key sequence as operator steps, and the real console capture checked by
the same rules, so a hardware re-verification is a pass/fail against the committed
expectations rather than a reading by eye.

**Files.** `scripts/check_hw_log.py` (new), `scripts/test_check_hw_log.py` (new),
`scripts/testdata/emu-v0-boot-and-menu.log` (new fixture), `scripts/test_emu.py` (`check_log`
accepts no GDB log), `TESTING.md` §5, `docs/bringup/v1-parts.md` §3.4, `TASKS.md` (this entry).

**Deps.** STARK-0803 (the `zeroes` image for the 0x50 chip).

**AC.**
1. `check_hw_log.py --list` classifies every committed scenario as replayable on hardware or
   not, naming why not (storage test image, RMT loopback, UART1 peer, pokes, a control-channel
   command other than a reset).
2. `--steps` turns a replayable scenario into numbered operator steps: presses, long holds,
   chords (overlapping presses), resets between phases, waits, an erase-flash step when the
   scenario expects the default settings, and a final wait for a `diag:` line.
3. Checking a log uses `test_emu.check_log` itself (order, regexes, forbids, heap gates,
   drops=0), skipping only the GDB schedule check and the harness's `--- phase N ---`
   markers, and tolerates `idf.py monitor` output (CRLF, ANSI colours).
4. Every replayable production scenario passes on CI's real emulator console logs (main
   6b492f5); one of them is committed as a fixture and a test; failing variants fail.
5. The setup the scenarios assume on silicon ("bench E": no card, no PN532, no radio, nothing
   on the IR pins, the `zeroes` image at 0x50, nothing at 0x51) is written down.
6. No firmware, scenario, limit or gate changes; the emulator harness behaves as before.

**Security.** None. **Physical HIL.** Running it is part of V1 exit 1; nothing is claimed.

---

## STARK-0806 — V1 functional re-verification procedure (exit 1)

**Goal.** ROADMAP V1 exit 1 ("every V0–V0.7 functional exit criterion re-verified on hardware
where applicable") is the only V1 exit without a procedure. Write it: the replayable
production scenarios as numbered rows on bench E, the two visual checks the emulator cannot
make, and a table tracing every V0–V0.7 criterion to its hardware evidence or to why it has
none.

**Files.** `docs/bringup/v1-functional.md` (new), `ROADMAP.md` "V1 prototype", `TESTING.md`
§5, `docs/bringup/v1-parts.md` (pointers), `TASKS.md` (this entry).

**Deps.** STARK-0805.

**AC.**
1. Bench E is specified item by item, each with the emulator behaviour it reproduces.
2. Every scenario `check_hw_log.py --list` reports as replayable is a numbered row with blank
   result and evidence, and no other scenario is.
3. Every V0–V0.7 exit criterion in ROADMAP appears once in the traceability table, mapped to
   replay rows, checks in the other bring-up procedures (by number, matching their titles), or
   a stated reason it has no hardware half.
4. Every quoted log line exists in the firmware; no firmware, scenario, limit or gate changes;
   no V1 exit is claimed.

**Security.** None. **Physical HIL.** The whole of `docs/bringup/v1-functional.md`.

---

## STARK-0807 — Bring-up figures from console captures

**Goal.** V1 exit 6 records measured figures next to the simulated ones. Several of them
(`boot: ui_ready`, full refresh, root heap, FPS, drops, overruns) are printed by the firmware
itself, and v1-core.md asks for worst and median over ten resets. Compute them from the
captures by script instead of by hand, from the same lines the emulator gates read.

**Files.** `scripts/bringup_figures.py` (new), `scripts/test_bringup_figures.py` (new),
`docs/bringup/v1-core.md` check 34, `docs/measurements.md` "Hardware", `TASKS.md` (this entry).

**Deps.** STARK-0805 (fixture).

**AC.**
1. One or more captures, several boots each, `idf.py monitor` formatting allowed, give per-boot
   and overall figures: `boot: ui_ready` and full refresh worst and median, lowest root heap,
   `diag:` fps range, drops, overruns added during a boot, heap first to last `diag:` line,
   lowest `min=`, Display Test fps.
2. Gated figures (ui_ready ≤ 600 ms, refresh ≤ 60 ms, root heap ≥ 200 kB, drops 0, overruns 0)
   carry a verdict and set the exit status; FPS and recorded figures carry none; a missing
   figure is "—", never a pass.
3. Figures that need a logic analyser (first pixel, key-to-pixel, ui_ready from the EN edge)
   are listed as such and never taken from the log.
4. `--compare` adds the same figures from esp-emulator logs; tested on the committed firmware
   fixture and synthetic captures; checked against CI's emulator logs.
5. No firmware, limit or gate changes; no V1 exit is claimed.

**Security.** None. **Physical HIL.** Its input is v1-core.md's captures; nothing is claimed.

## STARK-0808 — Activate `clang-tidy` over the pure cores (resolve the debt register item)

**Goal.** Turn on the static-analysis gate TESTING §3 promised but left "not yet active". Run
`clang-tidy` (bugprone/cert/readability subset) over the host-compilable pure cores in the lint
job, fix the tree's findings, and hold new code to the bar. ADR-0026 records the scope and the
suppression rule.

**Files.** `.clang-tidy` (new), `scripts/tidy.sh` (new), `.github/workflows/ci.yml` (lint step),
`DECISIONS.md` (ADR-0026), `TESTING.md` §3 and the CI pipeline diagram, `TASKS.md` (debt register
+ this entry), `.gitignore` (`build-tidy/`), and the source fixes the first clean run requires.

**Deps.** None. **Tests.** The lint-job run is the gate; `scripts/check.sh` stays green.

**AC.**
1. `scripts/tidy.sh` derives the file list and flags from the host build's `compile_commands.json`
   (the pure cores only; `--list` shows cores vs ports) and runs `clang-tidy` with `.clang-tidy`.
2. `.clang-tidy` enables `bugprone-*`, `cert-*`, `readability-*` minus the families that encode
   house style or the LP64/ILP32 mismatch, each disabled with its reason; `WarningsAsErrors: '*'`.
3. Findings are fixed, or suppressed as `/* NOLINTNEXTLINE(<check>): <reason> */` — never a bare
   `NOLINT`. The tree is clean: `scripts/tidy.sh` exits 0.
4. The lint job installs and runs it; a finding fails CI. The debt register entry is marked resolved.
5. No firmware behaviour change — the fixes are `(void)` on ignored returns, reasoned suppressions,
   two removed redundant declarations, and parameter-name / `sizeof` tidies; build + emulator green.

**As built.** `.clang-tidy` + `scripts/tidy.sh` (one `compile_commands.json` entry per source,
`-n 1` so each file is checked once); lint installs `clang-tidy` and runs `tidy.sh`. Tree findings
fixed: 42 `(void)snprintf`, `NOLINTNEXTLINE` with reasons on NDEF/UART `memcpy` and the POSIX
feature macro, two redundant `stark_storage_request_*` declarations removed, an `irapp_describe` /
`subghz_svc_tx` / `stark_app_init` parameter-name alignment, an `app_manager` pointer-array
`sizeof` cast, and a few readability tidies. TESTING §3 and the pipeline diagram updated; debt
register entry resolved. No behaviour change.

**Security.** None. **Physical HIL.** None.

---

# Platform — HAL seam & capability matrix (ADR-0025)

**Scope source:** [ROADMAP.md](ROADMAP.md) "Platform — HAL seam & capability matrix" and
[ADR-0025](DECISIONS.md). One firmware whose features follow the board and architecture; this
track draws and proves the boundary with **ESP32-S3 as the only port** and ports nothing new.
The tasks here need **no hardware** — they are inventory, a single-source capability matrix with
its checker, and a written note on a future second port. The feature families (Wi-Fi/BLE analysis,
125 kHz RFID + 1-Wire, USB-HID) are V2 milestones opened when reached, each behind a transport seam
and emulator-verified like the V0.3–0.7 radios. Task numbers continue at STARK-0901.

## STARK-0901 — Port-seam and capability inventory

**Goal.** Before generalising the seam, know exactly where it is. List every component that calls
ESP-IDF directly (the ports), every pure core that must not (ARCHITECTURE §2), every `stark_board`
capability flag and every ADR-0009 module capability bit, and which app each gates. This is the
input to the matrix and the boundary a second port would sit behind.

**Files.** `docs/PLATFORM.md` (new: the seam inventory and the capability matrix as it stands),
pointers from `ARCHITECTURE.md` §6.2 (the "small port layer" note → ADR-0025 and PLATFORM.md),
`TASKS.md` (this entry).

**Deps.** None (reads the tree as built).

**AC.**
1. `docs/PLATFORM.md` lists the port components (direct ESP-IDF users) and the pure cores, and the
   layering check (`scripts/check_layers.py`) is cited as what already enforces the split.
2. Every board capability flag and module capability bit is tabled with the app(s) it gates.
3. The (board × feature → present/absent) matrix is rendered for the one board that exists.
4. No code changes; no behaviour change.

**As built.** `docs/PLATFORM.md`: the port files (ESP-IDF users) grouped by concern with the
grep that lists them, the pure cores defined by the host build, both guards cited
(`check_layers.py`, the host build); the capability surface (board pin presence + the six
`stark_caps.h` bits); and the matrix of all 18 apps (only `ir`/`nfc`/`subghz` gated) against the
bare DevKitC-1 board. `ARCHITECTURE.md` §6.2 points to it. No code changed.

**Security.** None (documentation). **Physical HIL.** None.

## STARK-0902 — Capability matrix in one place, with a checker

**Goal.** Make the capability matrix a single source the launcher and the tests read, and prove the
no-per-feature / no-per-target rule (ROADMAP platform exits 2 and 3) the way `check_pins.py` proves
the pin map — by script, not by eye.

**Files.** the single-source matrix (header or committed table) under `components/stark_board` or
`main/`, `scripts/check_caps.py` (new), `scripts/test_check_caps.py` (new), `docs/PLATFORM.md`
(the matrix section points at the source), `TASKS.md` (this entry).

**Deps.** STARK-0901.

**AC.**
1. The matrix lives in one committed place; the launcher's gating (`stark_app_set_caps`, ADR-0009)
   and the tests derive from it, not from duplicated literals.
2. `scripts/check_caps.py` fails if a capability named in the matrix has no bit/flag, if an app's
   `caps_required` names an unknown capability, or if `grep -ri '#ifdef.*\(WIFI\|STM32\|RP2350\|LINUX\)'`
   over `components/ apps/ main/` is non-empty; it runs in the lint job.
3. `scripts/test_check_caps.py` covers the pass and each failure; `python3 -m unittest` green.
4. No firmware behaviour change (the matrix equals today's flags/bits); host tests green.

**As built.** The single source stays the code itself — `stark_caps.h` defines the bits once,
each app declares its need once in `.caps_required`; no second matrix literal is introduced.
`scripts/check_caps.py` (new, CI lint step) derives the matrix and enforces: distinct single
bits, `STARK_CAPS_KNOWN` equals the defined bits, every `caps_required` token is a defined bit,
and no `#if[def]` on WIFI/STM32/RP2350/LINUX under components/apps/main. `--list` prints the
app → capabilities view. `scripts/test_check_caps.py` (new, 9 tests) covers the pass and each
failure; it runs in the existing script-unit-tests lint step. `docs/PLATFORM.md` cites it. No
firmware behaviour change.

**Security.** None. **Physical HIL.** None.

## STARK-0903 — Second-port open questions (no port)

**Goal.** Record what a second architecture (STM32, RP2350, or a Linux SoC) would actually add,
so the seam is designed against real questions, without porting anything (ROADMAP platform exit 4).

**Files.** `docs/PLATFORM.md` ("A second port" section), `DECISIONS.md` only if a sub-decision is
forced (a new ADR, per hygiene rule 5), `TASKS.md` (this entry).

**AC.**
1. For each candidate (STM32 / RP2350 / Linux), the note states what of the HAL seam it would
   satisfy natively, what it would lack (e.g. integrated radio), and the open question it raises —
   referencing ADR-0001's original rejection reasons.
2. It states plainly that no port is implemented and that multi-architecture work is a milestone of
   its own, gated on the seam being clean (STARK-0901/0902).
3. No code changes.

**As built.** `docs/PLATFORM.md` §4: what a port must provide, then STM32-H7 / RP2350 / Linux-SoC
each with what it satisfies natively, what it lacks (ADR-0001's reasons re-read through ADR-0025),
and the open question it raises (the emulator gate for STM32; "radios as modules" for RP2350; the
two-processor real-time question for Linux). States plainly no port is started and that each is its
own milestone, gated on STARK-0901/0902, with its own ADR when a structural choice is forced. No
ADR was needed here (analysis, not a decision). No code changed.

**Security.** None. **Physical HIL.** None.

---

# Wi-Fi/BLE analysis (V2, receive-first) — ADR-0025, ADR-0027

**Scope source:** [ROADMAP.md](ROADMAP.md) "V2 — Wi-Fi / BLE analysis (receive-first)", [ADR-0027](DECISIONS.md),
[docs/SECURITY_SCOPE.md](docs/SECURITY_SCOPE.md) §2 (the Wi-Fi/BLE row) and §3 (the exclusions). The
first V2 feature family: the ESP32-S3's **onboard** radios as a receive-only analysis instrument.
The seam is ADR-0027's — a transport component per radio that is the only `esp_wifi` / BLE-controller
caller, in promiscuous/observer **receive** mode with **no transmit primitive in the type**, and pure
host-tested dissectors behind it. The offensive half (deauth, jamming, flooding, beacon spam,
evil-portal, any injection) is absent by construction, not disabled (SECURITY_SCOPE §3). Built and
**emulator-verified without physical hardware** (a fake transport injecting spec-derived frames), like
the V0.3–0.7 radios; on-air validation is a later HIL step. The pure dissector tasks (1001–1003) need
no radio stack at all. Task numbers start at STARK-1001.

## STARK-1001 — 802.11 frame dissection core (pure, host-tested)

**Goal.** Parse a captured IEEE 802.11 MAC frame from a byte buffer into a classified struct: frame
control (protocol version, type, subtype, to/from-DS), the address fields present for that type, and,
for a beacon / probe-response, the tagged parameters we analyse — SSID (tag 0), DS channel (tag 3),
supported rates (tags 1/50). Bytes in, struct out; no I/O, no ESP-IDF.

**Layers.** L2 only: `components/stark_wifi` pure core. No port, no service, no app in this task; the
host test build is the only caller (as `subghz_decode`/`ndef` were introduced).

**Files.** `components/stark_wifi/{CMakeLists.txt,dot11_frame.c,include/dot11_frame.h}`,
`test/host/{test_dot11_frame.c,CMakeLists.txt}`, `scripts/check_layers.py` only if the new component
needs listing, `docs/PLATFORM.md` (the Wi-Fi/BLE core named under the pure cores), `TASKS.md` (this entry).

**Deps.** None.

**AC.**
1. `dot11_parse(const uint8_t *buf, size_t len, struct dot11_frame *out)` returns `STARK_ERR_OK`
   for a well-formed frame and classifies type/subtype and the present addresses; a truncated or
   malformed buffer returns `STARK_ERR_INVALID_ARG` and never reads out of bounds.
2. Beacon/probe tagged-parameter walk extracts SSID, DS channel and supported rates, stops at the
   buffer end, and tolerates an unknown or zero-length tag without overrun.
3. **No credential material is stored:** the parser classifies and counts; it exposes no field that
   carries another network's key/EAPOL/passphrase bytes (SECURITY_SCOPE §2).
4. Spec-derived vectors (beacon, probe request/response, data, a truncated frame) pass host tests;
   `scripts/check_layers.py` green (no ESP-IDF include); `scripts/test_host.sh` green.

**As built.** `components/stark_wifi/{dot11_frame.c,include/dot11_frame.h,CMakeLists.txt}` (new,
L2 pure, `REQUIRES stark_err` only). `dot11_parse` fills frame-control (version/type/subtype,
to/from-DS, retry, protected), the addresses present for the type (mgmt/data: addr1–3 + sequence;
control: addr1, and addr2 for PS-Poll/RTS/CF-End variants), and for a beacon/probe-response/
probe-request the tagged section via `dot11_find_ie` (SSID, DS channel, supported rates). Bytes in,
views out; no allocation, no body parsing, no credential field. Malformed/truncated input returns
`STARK_ERR_INVALID_ARG` and never over-reads. Host suite `test/host/test_dot11_frame.c` (new, wired
in `test/host/CMakeLists.txt`): beacon, probe-req, data, ACK/RTS, a deauth classified-not-parsed,
the IE-walker bounds, every-byte truncation (ASan), and the malformed paths — 97/97 host tests green.
`scripts/check_layers.py` classes `stark_wifi` L2 (added to its map + ARCHITECTURE §10);
`docs/PLATFORM.md` names it under the pure cores. No service, transport or app yet (STARK-1004+).

**Security.** None (pure parser; receive-only, no I/O). **Physical HIL.** None.

## STARK-1002 — BLE advertising PDU dissection core (pure, host-tested)

**Goal.** Parse a BLE advertising-channel PDU from a byte buffer: the PDU header (type, TxAdd/RxAdd),
AdvA, and the AD structures (length/type/value) we analyse — Flags (0x01), complete/shortened local
name (0x08/0x09), 16-bit service UUIDs (0x02/0x03), manufacturer-specific data (0xFF). Bytes in,
struct out; no I/O, no ESP-IDF.

**Layers.** L2 only: `components/stark_ble` pure core. Host test build is the only caller.

**Files.** `components/stark_ble/{CMakeLists.txt,ble_adv.c,include/ble_adv.h}`,
`test/host/{test_ble_adv.c,CMakeLists.txt}`, `docs/PLATFORM.md` (named under the pure cores),
`TASKS.md` (this entry).

**Deps.** None (parallel to STARK-1001).

**AC.**
1. `ble_adv_parse(const uint8_t *buf, size_t len, struct ble_adv *out)` classifies the PDU type and
   walks the AD structures, stopping at the declared length and at the buffer end, with no overrun on
   a malformed length byte.
2. Local name, flags, service UUIDs and manufacturer data are extracted; an AD structure with an
   unknown type is skipped by its length, not by guesswork.
3. No credential/identity material beyond the advertised, public fields is stored (SECURITY_SCOPE §2).
4. Spec-derived vectors (ADV_IND with a name, a service-UUID advert, manufacturer data, a malformed
   length) pass host tests; `check_layers.py` green; `test_host.sh` green.

**As built.** `components/stark_ble/{ble_adv.c,include/ble_adv.h,CMakeLists.txt}` (new, L2 pure,
`REQUIRES stark_err` only). `ble_adv_parse` reads the PDU header (type, TxAdd/RxAdd, ChSel,
length), validates the payload length against the buffer, and fills the addresses for the type
(AdvA for the advertising PDUs; AdvA + TargetA for ADV_DIRECT_IND). For the AdvData-bearing types
(ADV_IND/ADV_NONCONN_IND/SCAN_RSP/ADV_SCAN_IND) it walks the AD structures via `ble_adv_find_ad`
and surfaces Flags, local name (complete/shortened), 16-bit service UUIDs (complete/incomplete) and
manufacturer-specific data — all views, no allocation, only public advertised fields. Malformed or
truncated input returns `STARK_ERR_INVALID_ARG` and never over-reads. Host suite
`test/host/test_ble_adv.c` (new, wired in `test/host/CMakeLists.txt`): ADV_IND, ADV_DIRECT_IND,
SCAN_RSP, the AD-walker bounds (past-end and zero-length), every-byte truncation (ASan) and the
malformed paths — host tests green. `scripts/check_layers.py` classes `stark_ble` L2 (added to its
map + ARCHITECTURE §10); `docs/PLATFORM.md` names it under the pure cores. No transport, service or
app yet (STARK-1005+).

**Security.** None (pure parser). **Physical HIL.** None.

## STARK-1003 — channel/RSSI survey aggregation and capture record (pure, host-tested)

**Goal.** Aggregate dissected frames into a per-channel survey (frame count, min/max/last RSSI,
distinct BSSIDs seen) and a bounded capture record (a fixed-size ring of summaries, never raw
credential bytes) with a documented on-card log line format. Pure; the transport feeds it later.

**Layers.** L2: `components/stark_wifi/survey.c` (+ header). Host test build is the only caller.

**Files.** `components/stark_wifi/{survey.c,include/survey.h,CMakeLists.txt}`,
`test/host/{test_wifi_survey.c,CMakeLists.txt}`, `docs/PLATFORM.md`, `TASKS.md` (this entry).

**Deps.** STARK-1001 (consumes `struct dot11_frame`).

**AC.**
1. `survey_add(struct survey *s, const struct dot11_frame *f, int8_t rssi)` updates the frame's
   channel bucket; counts and RSSI min/max/last are correct over a vector sequence; an out-of-range
   channel is rejected, not written.
2. The capture ring is fixed-size, overwrites oldest-first, stores only summary fields (never
   key/EAPOL payload), and the documented log-line format round-trips through a host formatter test.
3. No allocation after init; bounds hold under a long vector run (host test).
4. `test_host.sh` green; `check_layers.py` green.

**As built.** `components/stark_wifi/{survey.c,include/survey.h}` (added to the existing L2 pure
`stark_wifi` component). `survey_add` folds a `dot11_frame_t` at an RSSI into a per-channel bucket
(2.4 GHz channels 1–14: frame count, RSSI min/max/last), resolving the channel from the frame's DS
parameter or, lacking one, the current radio channel (`survey_set_channel`); an unresolvable channel
returns `STARK_ERR_INVALID_ARG` and writes nothing. Distinct BSSIDs (addr3) are tracked in a bounded
32-entry table. `wifi_capture_t` is a fixed 64-entry ring that overwrites oldest-first and stores
only summaries (channel/type/subtype/RSSI/BSSID/seq — never a body or credential bytes).
`capture_format` writes the documented log line `ch=<n> t=<t>/<s> rssi=<dbm> bssid=<mac> seq=<n>`;
its round-trip is proven by a parser kept in the test (the firmware only writes capture lines, never
reads them). No allocation after init. Host suite `test/host/test_wifi_survey.c` (new, wired in
`test/host/CMakeLists.txt`): channel stats, current-channel fallback, the bounded BSSID table, the
ring overwrite, and the format/parse round-trip incl. extremes — 99/99 host tests green. No
transport, service or app yet (STARK-1004+).

**Security.** None. **Physical HIL.** None.

## STARK-1004 — Wi-Fi analysis step (wifi_svc), pure core (host-tested)

**Goal.** The pure, host-testable heart of the Wi-Fi service: fold one received frame (bytes + RSSI +
channel) into the survey and the capture ring. Composes the 1001 dissector and the 1003 survey so the
target service (STARK-1005) is a thin pump with no decisions of its own. No ESP-IDF, no I/O.

**Layers.** L2 only: `components/stark_wifi/wifi_svc.c` (added to the existing pure `stark_wifi`
component). The host test build is the only caller; the transport and the service task arrive at
STARK-1005.

**Files.** `components/stark_wifi/{wifi_svc.c,include/wifi_svc.h,CMakeLists.txt}`,
`test/host/{test_wifi_svc.c,CMakeLists.txt}`, `docs/PLATFORM.md`, `TASKS.md` (this entry).

**Deps.** STARK-1001, STARK-1003.

**AC.**
1. `wifi_svc_on_frame(s, buf, len, rssi, channel)` dissects the frame and folds it into the survey
   (preferring a beacon's DS channel, else the radio channel) and the capture ring; a malformed frame
   or a channel outside 1..14 is dropped without touching the aggregates and returns `STARK_ERR_INVALID_ARG`.
2. No frame body is retained — only the capture summary fields (SECURITY_SCOPE §2).
3. Spec-derived vectors (a beacon counted, a data frame on the radio channel, the reject paths) pass
   host tests; `scripts/check_layers.py` green (no ESP-IDF include); `scripts/test_host.sh` green.

**As built.** `components/stark_wifi/{wifi_svc.c,include/wifi_svc.h}` (added to the pure L2
`stark_wifi` component). `wifi_svc_t` holds a `wifi_survey_t` + `wifi_capture_t`; `wifi_svc_on_frame`
runs `dot11_parse` → `survey_set_channel`/`survey_add` → `capture_push`, dropping a malformed frame or
an out-of-range channel with `STARK_ERR_INVALID_ARG` and recording only the summary (no body). Host
suite `test/host/test_wifi_svc.c` (new, wired in `test/host/CMakeLists.txt`): a beacon counted on its
DS channel, a data frame bucketed on the radio channel, and the reject paths — 100/100 host tests
green. `stark_wifi` stays L2 pure (no new ESP-IDF). No capability bit, transport, service or app yet
(STARK-1005+).

**Security.** None (pure composition of host-tested cores). **Physical HIL.** None.

## STARK-1005 — Wi-Fi radio: esp_wifi promiscuous transport + the lazy service (ADR-0028)

**Goal.** `components/stark_wifi_transport` is the only code that calls `esp_wifi`: open, set channel,
promiscuous RX, take frames, close. **No transmit/inject function in the API** (ADR-0027 §3).
`components/stark_wifi/stark_wifi.c` is the service that, on `stark_wifi_start()`, opens the transport
and pumps received frames into `wifi_svc` (STARK-1004), and on `stark_wifi_stop()` closes it. The
radio comes up **lazily, never at boot** (ADR-0028): `stark_wifi_init()` starts a dormant task, so the
unmodelled RF path never runs in the emulator and the production scenes boot unchanged. No capability
bit, no gate and no emulator scan scene here — those land with the app that triggers the radio
(STARK-1007).

**Layers.** L1 `components/stark_wifi_transport` (production: `esp_wifi` promiscuous); the service
`stark_wifi.c` makes `stark_wifi` an L3 component (its pure cores unchanged). No `module_bridge` or
`stark_caps.h` change (ADR-0028 §2).

**Files.** `components/stark_wifi_transport/{include/stark_wifi_transport.h,wifi_transport.c,CMakeLists.txt}`,
`components/stark_wifi/{stark_wifi.c,include/stark_wifi.h,CMakeLists.txt}`,
`main/{stark_main.c,CMakeLists.txt,Kconfig.projbuild}`,
`test/emu/storage_image/components/stark_wifi_transport/*`, `test/fake/fake_wifi*`,
`scripts/{check_emu_image.py,check_layers.py}`, `docs/PLATFORM.md`, `ARCHITECTURE.md` (§6, §7, §10),
`DECISIONS.md` (ADR-0028), `TASKS.md` (this entry).

**Deps.** STARK-1004, ADR-0028.

**AC.**
1. The transport API is open/set-channel/rx/close only; `grep -rn` finds no transmit, inject, deauth
   or beacon symbol anywhere in the tree.
2. The radio is never opened at boot; `stark_wifi_init()` leaves it down. Every production emulator
   scene boots unchanged (same `module: caps` mask, no new RF activity, no hang) — verified locally
   and in CI.
3. The service pumps `stark_wifi_transport_rx` into `wifi_svc` while started; the storage image
   substitutes the transport with a fake so a later app scene can drive it. Captures go to `logs/…`,
   never the console; no credential material stored.
4. `test_host.sh`, `test_emu.sh`, `idf.py build` (zero warnings), `check_layers.py`, `check_caps.py`
   all green.

**Security.** Receive-only onboard radio; no transmit path exists (ADR-0027 §3). **Physical HIL.**
Deferred — on-air receive is a later HIL step; this task is compile- and production-emulator-verified
(ADR-0028 §3).

## STARK-1006 — BLE radio: NimBLE observer transport + the lazy service (ADR-0029)

**Goal.** `components/stark_ble_transport` is the only NimBLE caller: a passive **observer** scan that
delivers advertising reports, no advertising/connect/transmit. `components/stark_ble/stark_ble.c` is
the service that, on `stark_ble_start()`, opens the transport and folds reports into a bounded device
list (`ble_svc`, new pure core, using the STARK-1002 AD walker). The controller comes up **lazily,
never at boot** (ADR-0028): `stark_ble_init()` starts a dormant task. NimBLE is chosen over Bluedroid
and built observer-role only (ADR-0029). No capability bit, no gate and no emulator scan scene here —
those land with the app (STARK-1007).

**Layers.** L1 `components/stark_ble_transport` (production: NimBLE observer); the service
`stark_ble.c` makes `stark_ble` an L3 component (its pure cores unchanged). No `module_bridge` or
`stark_caps.h` change (ADR-0028 §2).

**Files.** `sdkconfig.defaults` (the NimBLE observer options, ADR-0029),
`components/stark_ble_transport/{include/stark_ble_transport.h,ble_transport.c,CMakeLists.txt}`,
`components/stark_ble/{ble_svc.c,include/{ble_svc.h,stark_ble.h},stark_ble.c,CMakeLists.txt,Kconfig.stark}`,
`main/{stark_main.c,CMakeLists.txt,Kconfig.projbuild}`, `test/host/{test_ble_svc.c,CMakeLists.txt}`,
`scripts/check_layers.py`, `docs/PLATFORM.md`, `ARCHITECTURE.md` (§10), `DECISIONS.md` (ADR-0029),
`TASKS.md` (this entry).

**Deps.** STARK-1002, ADR-0028, ADR-0029.

**AC.**
1. The transport API is open/rx/close only; `grep -rn` finds no BLE advertise, connect or transmit
   symbol anywhere in the tree. `ble_svc` folds a report (addr + AD payload) into a bounded device
   list with the local name, host-tested.
2. The controller is never opened at boot; `stark_ble_init()` leaves it down. Every production
   emulator scene boots unchanged (no new BT activity, no hang, the 200 000 heap floor holds — NimBLE
   enabled-but-not-started costs ~1 KB, ADR-0029).
3. Only public advertised fields are stored (SECURITY_SCOPE §2).
4. `test_host.sh`, `test_emu.sh`, `idf.py build` (zero warnings), `check_layers.py`, `check_caps.py`
   all green.

**Security.** Receive-only observer; no advertise/transmit path exists (ADR-0027 §3). **Physical HIL.**
Deferred — on-air receive is a later HIL step; this task is compile- and production-emulator-verified.

**As built.** `sdkconfig.defaults` enables NimBLE observer-role (ADR-0029).
`components/stark_ble_transport/{ble_transport.c,include/stark_ble_transport.h}` (new, L1): the only
NimBLE caller — `open` inits the controller/host and starts a passive `ble_gap_disc`, a GAP callback
enqueues reports, `rx` (returns a bool: a report, vs false on timeout) drains the queue, `close`
cancels and tears down. No advertise/connect/transmit symbol exists (the one GAP call is passive
discovery). NimBLE's `os_mbuf.h` trips our `-Wconversion`; suppressed only across the vendor includes
with a documented `#pragma`, as `stark_flags.cmake` drops `-Wundef` for ESP-IDF headers. `ble_svc.c`
(new, pure) folds a report into a bounded 32-device list, names read via the STARK-1002 AD walker.
`stark_ble.c` (new, L3) is the dormant lazy service (`init`/`start`/`stop`/`ready`/`devices_copy`),
mirroring `stark_wifi`. `stark_ble` becomes L3; `main` inits it dormant at boot. Verified local:
`test_host.sh` 101/101, `check_layers.py` 47, `check_caps.py` consistent, `fmt --check` clean,
`build.sh --docker` 0 warnings, `test_emu.sh` **27/27 production scenes, min heap 217 572** (the
200 000 floor holds). No capability bit or scan scene (STARK-1007).

## STARK-1007 — the Wi-Fi/BLE analysis app

**Goal.** One app that runs both onboard radios as a receive-only survey: Wi-Fi state, access
points and frames, BLE state and devices, refreshed live; and the memory budget that makes both
radios fit. Receive-first: the app has no transmit control because the transports expose none.

**Revised (2026-12-04) by the decisions taken while building it.** (1) **No capability gate**
(ADR-0030): the radios are onboard and unconditional on the ESP32-S3; a gate confirmed on start
could never pass. No `STARK_CAP_WIFI`/`STARK_CAP_BLE` bit is introduced. (2) **Memory** (ADR-0031,
owner-directed): linking both radio stacks costs ≈ 71.5 kB of internal RAM, mostly IRAM code;
the 200 000-byte internal floor is kept by enabling the octal PSRAM narrowly and moving radio code
and the radio family's data out of internal RAM. (3) **Emulator evidence** (ADR-0032): esp-emu runs
neither radio, so a separate radio test image with exactly two substitutions carries the in-app
scenes; the storage image's five are unchanged. (4) **Scope moved to STARK-1008:** the frame/advert
detail view and capture-to-card — they need the card and the radio fakes in one image, which no
image contract provides today, and they are not on the memory-critical path.

**Layers.** L5 `apps/app_wifi` (the app), consuming the 1001–1004 cores through the 1005/1006
services. `stark_diag` gains `stark_diag_log_memory()` (L3). No new port code.

**Files.** `apps/app_wifi/*` (+ `linker.lf`), `components/stark_{wifi,ble}/linker.lf` + CMake,
`components/stark_ble_transport/*` (init-once NimBLE, ADR-0029), `components/stark_diag/*`,
`main/{app_registry.*,stark_main.c}`, `sdkconfig.defaults`, `test/emu/radio_image/*`,
`test/emu/radio/*.toml`, `test/emu/soak/v10-soak.toml`, menu-order scenes,
`scripts/{build.sh,test_emu.sh,test_emu.py,check_emu_image.py}` + their tests,
`.github/workflows/ci.yml`, `DECISIONS.md` (ADR-0030…0032), `docs/{PLATFORM,VALIDATION,DEVELOPMENT}.md`,
`TESTING.md`, `HARDWARE.md`, `WOKWI.md`, `ARCHITECTURE.md`, this entry.

**Deps.** STARK-1005, STARK-1006.

**AC.**
1. The app is in the launcher (`app: registry n=19`, Lab), ungated (ADR-0030); entering it starts
   both radios lazily, leaving it stops both; a radio that does not come up is shown `off` while the
   other keeps scanning. `check_caps.py` passes.
2. Production image with both real radio libraries linked: boot internal free heap and its
   all-time minimum ≥ 200 000 B in every production scene (`heap_min`; `mem_min` on
   `diag: mem boot`), measured with heap-capability APIs; PSRAM never counted.
3. Radio test image (fake transports): the survey and device counts render from streamed
   frames/adverts; open failures, cancellation mid-scan and repeated entry/exit behave; every
   open is paired with a close; internal RAM ≥ 200 000 at open, start, scan, stop and close; free
   internal heap after each stop stable within 512 B; the v10 soak passes. Labelled as that
   image's evidence only.
4. `check_emu_image.py` enforces each image's own contract (storage five, radio two); an
   unapproved difference fails CI.
5. No transmit/offensive control anywhere (SECURITY_SCOPE §3); no simulator conditional
   (ADR-0010); no watchdog disabled.
6. `test_host.sh`, `idf.py build` (zero warnings) for all three images, every emulator scene and
   soak, all checks green.

**Physical HIL — UNVERIFIED, deferred to V1** (ADR-0031 §7, docs/VALIDATION.md §3.11): real Wi-Fi
and BLE scanning; esp_wifi's and the controller's actual internal allocations at radio start;
internal free and minimum heap ≥ 200 000 B during simultaneous scanning; PSRAM task-stack safety
under flash erase/write while scanning; antenna/RF performance; coexistence and timing; radio
power. None of these is claimed by the fake-transport scenes.

**Security.** Receive-only throughout.

---

## STARK-1008 — Wi-Fi/BLE detail view and capture to card

**Goal.** The frame/advert detail view (the dissected fields of the latest frame or advert per
AP/device) and capture-to-card: a confirmed capture writes the survey record (STARK-1003
`capture_format`) to `logs/wifi_NNNN.txt` (aggregate and header fields only, SECURITY_SCOPE §2).

**Layers.** L5 `apps/app_wifi` views over the existing cores and services; `stark_storage` for the
file. No new port code. The file's lines come from pure cores: `wifi_log` (new, `stark_wifi`) and
`ble_svc_line()` (`stark_ble`); `capture_latest()` (survey) feeds the detail view and
`stark_wifi_capture_copy()` (L3) hands the app the capture ring.

**Planning point — decided (2026-12-04, ADR-0033).** The radio image's contract gains the storage
medium substitute by name (three substitutions; the medium built from the storage image's own source;
`emufat` as its only extra partition), so the capture runs end to end in the emulator; the
formatting is host-tested as well. Format: [docs/wifi-format.md](docs/wifi-format.md).

**As built.** Home gains "Save to card"; OK on "APs"/"Devices" opens a numbered list (the menu logs
its labels, so rows carry no identifier) with RSSI, and OK on a row shows the BSSID/address and the
dissected header fields in an alert. The save asks first, runs on the app worker, writes
atomically, reads back and compares length and FNV-1a hash. Console lines carry counts and header
numbers only (SECURITY_SCOPE §2).

**Files.** `apps/app_wifi/{app_wifi.c,wifi_files.c,wifiapp.h,CMakeLists.txt,linker.lf}`,
`components/stark_wifi/{wifi_log.c,include/wifi_log.h,survey.c,include/survey.h,stark_wifi.c,
include/stark_wifi.h,CMakeLists.txt}`, `components/stark_ble/{ble_svc.c,include/ble_svc.h}`,
`test/host/{test_wifi_log.c,test_wifi_survey.c,test_ble_svc.c,CMakeLists.txt}`,
`test/emu/radio_image/{CMakeLists.txt,partitions.csv,seed/}`, `test/emu/radio/v10-radio-{detail,
capture,nocard}.toml`, `scripts/{check_emu_image.py,test_check_emu_image.py,test_emu.py,
test_emu_harness.py}`, `.github/workflows/ci.yml` (comments), `DECISIONS.md` (ADR-0033),
`docs/{wifi-format,SECURITY_SCOPE,VALIDATION,DEVELOPMENT,PLATFORM,measurements}.md`, `TESTING.md`,
`ARCHITECTURE.md`, `ROADMAP.md`, this entry.

**AC.**
1. The detail view renders the dissected fields from the radio-image stream scene.
2. A capture writes `logs/wifi_NNNN.txt`, read back and matching; with no card it is refused with
   a clear state, never a crash.
3. Internal RAM ≥ 200 000 at every `diag: mem` point in the new scenes; no transmit control.
4. All gates of STARK-1007 stay green.

**Deps.** STARK-1007. **Physical HIL.** As STARK-1007, plus a real card.

---

## STARK-1009 — V2 Wi-Fi/BLE exit: soak, receive-only gate, V1 radio checklist

**Goal.** The family's software halves are proven end to end and measured; exit 4 becomes a gate
that runs on every change; the on-air half is written down as blank V1 checks (the STARK-0708
pattern).

**Files.** `test/emu/soak/v10-exit-soak.toml` (radio image), `.github/workflows/ci.yml` (its soak
matrix entry), `scripts/check_radio_rx.py`, `scripts/test_check_radio_rx.py`, `scripts/check.sh`
(`radio-receive-only`), `docs/bringup/v1-radio.md`, `docs/measurements.md` ("V2 Wi-Fi/BLE exit
criteria"), `docs/VALIDATION.md` §3.11, `TESTING.md`, `ROADMAP.md` (status; V1 exit 14),
`README.md`, this entry. **No firmware change.**

**Soak.** Four passes of the whole user path with both fakes streaming: open, the AP list and AP 2's
detail, the device list and device 1's detail, a confirmed save, leave. Gates as STARK-1007's soak
(`drops=0`, root heap Δ ≤ 1 kB, `mem_min` at every point, stop-heap spread ≤ 512 B) plus every save
read back and matching and no identifier on the console.

**Receive-only gate.** A script over `components/`, `apps/`, `main/` (comments and strings
removed): every radio API call on an explicit receive-only list and inside its transport; no
transmit, inject, advertise, connect, station/AP-mode, deauth/beacon-sending or jamming identifier;
passive BLE discovery; `WIFI_MODE_NULL` only. The dissector's frame-subtype constants
(`DOT11_MGMT_DEAUTH`) classify received frames and are not findings.

**AC.**
1. Every V2 Wi-Fi/BLE exit criterion's software half has its evidence named in measurements.
2. `docs/bringup/v1-radio.md` lists every physical half as a blank check; ROADMAP V1 exit 14 points at it.
3. The exit soak passes in CI; the earlier soaks and scenes still pass unchanged.
4. `scripts/check_radio_rx.py` passes on the tree and fails on each forbidden pattern (unit tests).
5. ROADMAP V2 Wi-Fi/BLE says "complete (software / emulator-verified)".

**Deps.** STARK-1008. **Physical HIL.** The whole of `docs/bringup/v1-radio.md`.

**As built (2026-12-04).** As planned. The soak's later passes match the detail lines by shape: after
the radio restarts, the list order follows which fake AP or advertiser is heard first (pass 1 pins
the exact fields, as `radio/v10-radio-detail`). Measured: `wifi_0042` … `wifi_0045`, 3 791 B each,
all read back matching; root heap 237 588 → 237 492 B; lowest int_min 229 180 (radio test image);
stop-heap spread 0 B. The guard's first draft flagged the dissector's `DOT11_MGMT_DEAUTH` and
`DOT11_MGMT_DISASSOC`; the rule was narrowed to identifiers that pair a sending verb with those
frames.

---

# 125 kHz RFID and 1-Wire (V2, read-only) — ADR-0025, ADR-0034

**Scope source:** [ROADMAP.md](ROADMAP.md) "V2 — 125 kHz RFID and 1-Wire (read-only)", [ADR-0034](DECISIONS.md),
[docs/SECURITY_SCOPE.md](docs/SECURITY_SCOPE.md) §2 (the RFID/1-Wire row) and §3 (no cloning, no
emulation, no key recovery). This is the second V2 feature family. An **LF lab module** on slot 0
carries the hardware:
* the 125 kHz carrier on `MOD_IRQ0`;
* the demodulated envelope on `MOD_IRQ1`, read through RMT;
* the 1-Wire line on `MOD_CS`.

Behind it sit pure, host-tested decoders for EM4100, HID 26-bit, the 1-Wire ROM search and the
DS18B20. The family is read-only by construction: the transport has no tag-emulation, tag-write or
1-Wire memory-write function. It is built and **emulator-verified without physical hardware**, using
a fake transport that replays spec-derived edge timings and a modelled 1-Wire bus on its own test
image. The physical half is a later HIL step. The pure tasks (1101–1103) need no hardware. Task
numbers start at STARK-1101.

## STARK-1100 — open the 125 kHz RFID and 1-Wire milestone (ADR-0034)

**Goal.** Choose the second V2 family and design its seam before any code: the ADR, the ROADMAP
milestone and this task breakdown. No code.

**Files.** `DECISIONS.md` (ADR-0034), `ROADMAP.md` (the milestone), `TASKS.md` (this section).

**AC.** 1. ADR-0034 names the family order, the module and its pins, the two bits, the read-only seam,
the pure cores and the emulator plan. 2. ROADMAP carries the milestone with exit criteria and
guardrails. 3. TASKS lists STARK-1101 … 1108 with goals, files, ACs and dependencies.

**As built (2026-12-04).** As planned. No code.

## STARK-1101 — LF demodulation and EM4100 decode core (pure, host-tested)

**Goal.** Turn a list of RMT edge durations (µs, alternating levels) from the envelope comparator
into bits, and those bits into an EM4100/EM4102 ID:
* detect the data rate: RF/64 = 512 µs per bit, RF/32 = 256 µs;
* Manchester-decode, with resynchronisation on a long pulse;
* find the 9-bit header of ones;
* check the 10 row parities, the 4 column parities and the stop bit;
* report the 8-bit version/customer byte and the 32-bit ID.

The result is the same at either phase of the demodulated signal (inverted or not).

**Layers.** L2 only: new `components/stark_lf` (`lf_demod.c`, `em4100.c`), `REQUIRES stark_err`.

**Files.** `components/stark_lf/{CMakeLists.txt,lf_demod.c,em4100.c,include/lf_demod.h,include/em4100.h}`,
`test/host/{test_lf_demod.c,test_em4100.c,CMakeLists.txt}`, `scripts/gen_lf_vectors.py` → `test/fake/fake_lf_vectors.h` (the
independent reference: encodes IDs into edge lists with jitter; `--check` in the CI lint job), `scripts/check_layers.py` (L2),
`ARCHITECTURE.md` §10, `docs/PLATFORM.md`, this entry.

**AC.**
1. The decoder handles every reference vector: 50 IDs at RF/64 and RF/32, either polarity, ±10 %
   jitter, a leading partial frame, and two frames back to back. Each yields the ID, the rate and the
   number of frames that agree.
2. A single flipped bit fails the row or column parity and is reported as such; a truncated list, a
   wrong stop bit, or noise only gives `STARK_ERR_NOT_FOUND` with the reason, with no read past the
   end (ASan); NULL arguments give `STARK_ERR_INVALID_ARG`.
3. The ID is returned as a struct. No formatter prints it; the ID is printed only by the app's screen.
4. `check_layers.py` and `test_host.sh` are green; clang-tidy reports nothing.

**Deps.** None. **Security.** None (pure decoder). **Physical HIL.** None.

**As built (2026-12-05).** `components/stark_lf` (L2, all-pure, `REQUIRES stark_err`):
`lf_demod.c` classifies each pulse as one or two half-bits (quarter-bit windows), splits the
capture into runs of valid alternating pulses, picks each run's half-bit phase by the fewer invalid
pairs and passes bits (and breaks) to a callback; `em4100.c` scans them with a 64-bit window
(no buffer), checks header, row and column parity and the stop bit, and tries RF/64 then RF/32 at
both polarities. Failures are ordered by how far a frame got (no header < stop < row < column), and
the furthest is reported. Vectors: 50 built tags (RF/64 and RF/32, both polarities, ±10 % jitter, a
partial first frame, 2-3 repeats), two exact frames, four single frames with one fault, a truncated
frame and noise; the generator's reference (pulses rounded to half bits, string search) agrees on
all 57. `test_em4100.c`: 9 tests, including every single-bit flip of a frame and every prefix of a
capture. The planned `test/vectors/` directory was `scripts/` + `test/fake/`, as the earlier
generators are (corrected above). AC 2's "INVALID_ARG for no tag" became `NOT_FOUND` plus a
reason: no tag in range is not a bad argument. Production image unchanged in size (0x13e720 B):
nothing links the decoder yet.

## STARK-1102 — FSK demodulation and HID 26-bit decode (pure, host-tested)

**Goal.**
* Demodulate FSK2a (RF/8 and RF/10 field cycles, read as pulse widths at RF/50 per bit) from the
  same edge-duration input.
* Find the HID preamble.
* Manchester-decode the 44-bit payload.
* Decode an H10301 26-bit credential: the facility code, the card number, and the leading-even and
  trailing-odd parities.
* Report any other length as "HID, n bits" with no field split.

**Files.** `components/stark_lf/{fsk_demod.c,hid_prox.c,include/fsk_demod.h,include/hid_prox.h}`,
`test/host/{test_fsk_demod.c,test_hid_prox.c}`, `scripts/gen_lf_vectors.py` (FSK), this entry.

**AC.**
1. Reference vectors (30 credentials, ±8 % jitter, either start phase) decode exactly.
2. A parity error, a missing preamble or a truncated list each give a reported failure, never a
   wrong ID.
3. An EM4100 list gives "not FSK", and an FSK list given to `em4100` gives "not Manchester": the two
   cores never claim each other's tags.
4. Host and lint checks pass, as in 1101.

**Deps.** STARK-1101 (the shared edge-list type). **Security / HIL.** None.

**As built (2026-12-05).** `components/stark_lf/hid_prox.c`: pairs pulses into full periods
(48-72 us fc/8, 72-100 us fc/10, anything else a break), turns each run of one class into
`round(run / 400 us)` raw bits, and scans them with a 96-bit window for the preamble and 44
Manchester pairs; `hid_format()` reads the length from the sentinel under bit 37 and splits H10301
with both parities. Vectors (35, appended to `scripts/gen_lf_vectors.py`): 30 credentials at ±8 %
jitter starting part-way into a frame on either half-cycle, and parity, no-preamble, truncated,
broken-pair and 30-bit cases; the generator's reference (edge times rebuilt, 400 us cells voted on
a 10 us grid of offsets) agrees on all. `test_hid_prox.c`: 7 tests, including every EM4100 vector
refused as "not fsk" and every HID vector refused by `em4100_decode` as "no header". The FSK2a
bit mapping (fc/8 = 0, fc/10 = 1) and the 44-bit layout are the convention to be confirmed on a
real card at bring-up (STARK-1108's checklist). Production image unchanged in size.

## STARK-1103 — 1-Wire protocol core: CRC-8, ROM search, DS18B20 (pure, host-tested)

**Goal.**
* The Maxim/Dallas CRC-8 (polynomial x⁸+x⁵+x⁴+1).
* The 64-bit ROM code parse: family, 48-bit serial and CRC.
* The Search ROM algorithm of Maxim application note 187, as a step function over an abstract
  "read bit, read complement, write direction" bus, so the host test runs it against a modelled bus
  of 1 to 8 devices.
* The DS18B20 scratchpad decode: temperature at 9–12 bits, the resolution, and the CRC.
* A **command table** that allows only 0x33, 0xF0, 0x55, 0xCC, 0x44 and 0xBE. Any other command
  byte (the writes 0x4E, 0x48, 0x0F, …) is refused by the core.

**Layers.** L2: new `components/stark_onewire` (`ow_crc.c`, `ow_search.c`, `ds18b20.c`, `ow_cmd.c`).

**Files.** That component, `test/host/{test_ow_crc.c,test_ow_search.c,test_ds18b20.c}`,
`scripts/gen_onewire_vectors.py` → `test/fake/fake_onewire_vectors.h`, `scripts/check_layers.py`, `ARCHITECTURE.md` §10,
`docs/PLATFORM.md`, this entry.

**AC.**
1. The CRC-8 matches the application-note examples and the reference. The ROM search finds every
   device on modelled buses of 1, 2, 3 and 8 devices, including codes that differ only in their last
   bit, and stops on a bus with no presence or with a line stuck low.
2. DS18B20 vectors decode from −55 °C to +125 °C at each resolution, and a bad CRC is reported.
3. The command table refuses every byte outside the six, which is tested exhaustively over 0–255.
4. Host and lint checks pass.

**Deps.** None. **Security.** The command table is the read-only rule's first half (ADR-0034 §4).
**Physical HIL.** None.

**As built (2026-12-05).** One source, `components/stark_onewire/onewire.c` (L2, all-pure), in
place of the four planned files; the bus is three callbacks (`ow_bus_t`). The only byte writer is
static: commands go through `ow_command()` (the six-entry table, `STARK_ERR_NOT_SUPPORTED` and
nothing on the wire otherwise) and `ow_match_rom()` (0x55 and the address). A code with family 0
is invalid even with a matching CRC, so a line held low (all zeros) is an error, not a device; the
DS18B20 decode also checks the configuration register's fixed bits for the same reason, and returns
the temperature in sixteenths of a degree (exact), masking the undefined low bits per resolution.
The modelled bus is `test/fake/fake_onewire.{c,h}` (wired-AND search, Match/Skip ROM, Convert T,
Read Scratchpad, a command log), which STARK-1104's fake transport will drive. Vectors:
`scripts/gen_onewire_vectors.py` (CRC by plain polynomial long division, checked against the
application-note example; search order by sorting) — 10 codes on five buses (1, 2, 3 and 8
devices, and two codes one serial bit apart: two codes cannot differ only in their CRC byte's
last bit and both be valid, so AC 1's "last bit" is the serial's last), 32 scratchpads from -55 C to
+125 C at every resolution. `test_onewire.c`: 9 tests, the command table over all 256 bytes.

## STARK-1104 — LF lab module: descriptor, capability bits, transport seam, fake, LF test image

**Goal.**
* The module's descriptor (`0x0C01`, caps `LF125 | ONEWIRE | MOD_IRQ`) in the catalog, and
  `STARK_CAP_LF125` (bit 8) and `STARK_CAP_ONEWIRE` (bit 9) with the driver that confirms them.
* `components/stark_lf_transport`, the only code calling LEDC, RMT and the 1-Wire GPIO for this
  module. It provides:
  - the carrier on and off at 125 kHz;
  - an RMT receive of edge durations on `MOD_IRQ1`;
  - the 1-Wire reset/presence, read-bit and command-byte primitives on `MOD_CS`, with open-drain
    output and short critical sections only around each slot.
* The test-only fake, which replays edge lists and a modelled bus.
* A new **LF test image** with three substitutions (`stark_module_transport`, `stark_lf_transport`,
  `stark_storage_medium`) and its own allowlist in `check_emu_image.py`.

**Planning point.** The image's contract is a new ADR, written here and shaped like ADR-0032. The
CI job is shaped like the radio image's.

**Files.** `components/stark_lf_transport/…`, `components/stark_module/…` (the claim of `MOD_CS` as
GPIO when the module declares no `MOD_SPI`), `components/stark_caps/include/stark_caps.h`,
`test/fake/fake_module_catalog.h`, `test/emu/lf_image/…`, `scripts/{check_emu_image.py,
test_check_emu_image.py,test_emu.py,test_emu_harness.py}`, `.github/workflows/ci.yml`, `DECISIONS.md`
(the image ADR), `HARDWARE.md` (slot 0 with the LF module), `docs/{VALIDATION,DEVELOPMENT,PLATFORM}.md`,
`TESTING.md`, this entry.

**AC.**
1. On the production image with no module, the bits are unset and nothing drives pins 40–42.
2. On the LF image, the module is detected, both bits are confirmed, and the pins are withdrawn from
   the lab tools while the module is present and returned when it leaves.
3. The transport header has no emulate, write or modulate function, and its 1-Wire command path
   accepts only the STARK-1103 table.
4. `check_emu_image --image lf` passes and fails on a fourth substitution. Every earlier image and
   gate stays green, and the production boot heap stays ≥ 200 000.

**Deps.** STARK-1101, 1103. **Physical HIL.** As ADR-0034 §6.

**As built (2026-12-05).** The planning point is ADR-0035, which also settles two findings:
* **The descriptor.** It declares `0x318` (with `MOD_SPI`), because a lease carries `MOD_CS`
  only for a module that declares it. `module_desc_caps_supported()` requires both wiring bits
  for `LF125`/`ONEWIRE`, as for a radio, and both bits are exclusive.
* **One owner.** `stark_lf` owns the module for both halves (a slot has one owner). The owner
  decision is pure and host-tested (`lf_mod.c`, `test_lf_mod.c`). `stark_lf.c` binds it, and
  `main/module_bridge.c` calls `stark_lf_refresh()` on every `STARK_SYS_MODULE`, on the UI task,
  with no task of its own.

The transport may not touch pins itself (`check.sh gpio-centralized`), so `stark_hal` gains two
generic primitives:
* `stark_hal_pwm_square()`: a 50 % square wave at the widest resolution the clock allows, because
  10 bits cannot reach 125 kHz; LEDC channel 3.
* `stark_hal_od_config()` / `stark_hal_od_slot()`: an open-drain line and one timed slot with
  interrupts off. The 1-Wire reset, read and write slots are built from it.

The transport's bit-level 1-Wire write is the bus timing; which bytes go on the wire is the
`stark_onewire` command table's decision, and STARK-1107's guard keeps every other caller out
(AC 3's "accepts only the table" is enforced there, not in the transport type).

The fake transport replays `fake_lf_vectors.h` and drives `test/fake/fake_onewire.c`, with six
scenes on `emu_lf_scene`. Catalogue entry 35 is `lf_module`.

Measured:
* Production boot `diag: mem boot int=211172 int_min=211100` (−192 B against STARK-1103's
  211 364; gate ≥ 200 000), with nothing allocated at boot; the image is 0x13ecb0 (+1 424 B).
* The LF image boots with int_min 209 204.
* Scenes 3/3; `check_emu_image --image lf` OK. The radio and storage images were rebuilt, their
  checks pass, and `v0-boot`, four storage module and lab scenes, and `v10-radio-capture` pass.

## STARK-1105 — LF and 1-Wire services (L3)

**Goal.**
* `stark_lf` service: a read session that turns the carrier on, collects edge lists for up to 2 s,
  runs both decoders and posts `STARK_SYS_LF_TAG` with type, bits and agreement, then turns the
  carrier off. The carrier is never on outside a session.
* The 1-Wire half in the same service (ADR-0035 §2: one owner per slot): search, read ROM, and
  DS18B20 convert and read through `stark_onewire`. Results go out as events.

Both services are lazy, like the Wi-Fi/BLE services (ADR-0028), with nothing started at boot.

**AC.**
1. Emulator scenes on the LF image:
   * an EM4100 read;
   * a HID read;
   * no tag (a timeout, carrier off);
   * a 1-Wire bus of a DS18B20 and a DS1990A, both found with their CRCs valid and a temperature
     read;
   * an empty bus;
   * the module pulled mid-session.
2. Memory points at every stage meet the 200 000 floor on that image.

**Deps.** STARK-1102, 1104.

**As built (2026-12-05).** The read and the scan are pure (`lf_session.c`, host-tested over the
generated captures and the modelled bus, `test_lf_session.c`, 11 tests). `stark_lf.c` binds them as
two blocking calls for an app worker, `stark_lf_read()` and `stark_lf_ow_scan()`:
* There is no task and no event. The result goes back to the caller, so `STARK_SYS_LF_TAG` is not
  needed. Nothing is started before a read, and the carrier is on only inside one.
* A session lock keeps one session at a time. A module change that arrives during a session is run
  when the session ends.
* The read decodes every 512 new edges and stops at two agreeing frames. Its scratch is 8 192
  edges (32 KB) in PSRAM (`linker.lf`), because a HID frame is about 1 200 edges.
* The scan reads every DS18B20 or DS1822: Match ROM, Convert T, 750 ms, Match ROM, Read
  Scratchpad. It refuses a line held low.

**AC 1's emulator scenes moved to STARK-1106.** Without the app nothing on the image can ask for
a read, so those scenes run there through the app on the LF image. The service's behaviour behind
them is covered here on the host.

**AC 2 is unchanged:** `mem_min` on every point of those scenes.
 — the RFID / 1-Wire app

**Goal.** A launcher row "RFID/1-Wire", gated on either bit and dimmed without the module. It has:
* "Read 125 kHz": a live read, the tag type and the ID on the screen;
* "1-Wire": the device list with family names, and the DS18B20 temperature;
* "Save to card": a confirmed `logs/lf_NNNN.txt`, read back and hashed as in STARK-1008.

The console carries the type, bit counts and a hash, never an ID or a ROM code.

**AC.**
1. Scenes cover each view.
2. Saves are read back and matching; with no card the save is refused.
3. No identifier appears on the console; the scene forbids the ID strings.
4. `mem_min` holds everywhere, and every earlier gate stays green.

**Deps.** STARK-1105.

**As built (2026-12-05).**
* **Screens.** `apps/app_lf` (title "RFID/1-Wire", category Lab, gated on `STARK_CAP_LF125`). Home
  is "Read tag", "Tag", "1-Wire scan", "Devices" and "Save to card".
* **Worker.** Reads, scans and saves run one at a time on the app worker (`lf_work.c`).
* **The card file.** It comes from the pure `lf_log.c` (`test_lf_log.c`, 6 tests). The format is
  docs/lf-format.md. The file is written atomically and read back with length and FNV-1a hash
  compared.
* **The console** carries the tag kind, bit and frame counts, device counts and families, never an
  ID or a ROM code. The scenes forbid the vectors' IDs.
* **Launcher.** The new launcher row sorts between NFC and SPI. On every image without the module
  it is dimmed and skipped by the walks, so no key schedule changed. The later rows' logged index
  moved by one, and the registry line now lists 20 apps: 23 scenario files updated mechanically,
  and nothing else in them.
* **Scenes on the LF image.** These include STARK-1105's AC 1:
  * `v11-lf-read`: EM4100, HID and an empty field.
  * `v11-lf-onewire`: a DS18B20 and a DS1990A, the list and both details, and a line held low.
  * `v11-lf-save`: `lf_0001`, `lf_0002`, then refused without a card.
  * `v11-lf-pulled`: the module pulled mid-read, handled when the read ends.
* **The medium's mount transient** at boot puts the LF image's all-time minimum at about
  198 800 B. The free heap stays at about 207 200 B. The floor stays at 200 000. ADR-0035's
  addendum records the scoped harness key that gates `int` everywhere and `int_min` at boot, and
  that fails on any new low after the mount.

## STARK-1107 — read-only gate for the LF/1-Wire family

**Goal.** A `scripts/check_lf_ro.py`, like `check_radio_rx.py`:
* the LEDC, RMT and 1-Wire calls are allowlisted and stay inside `stark_lf_transport`;
* no identifier names emulation, cloning or a tag write (`t5577`, `em4305_write`, `emulate`,
  `clone`, and the 1-Wire write commands outside the refused table);
* the transport header declares no send or modulate function.

The check runs in `check.sh` with unit tests.

**Deps.** STARK-1104.

**As built (2026-12-05).** `scripts/check_lf_ro.py` (in `check.sh` as `lf-read-only`, 15 unit tests in
`scripts/test_check_lf_ro.py`). It checks:
* The forbidden-identifier rule (emulate, clone, spoof, T5577, EM4305, tag writes and replays)
  applies to the family's code: `stark_lf`, `stark_lf_transport`, `stark_onewire` and `app_lf`. The
  NFC app's NDEF write to our own tags is a separate scope row (ADR-0020); the first run flagged
  it, so the rule was narrowed to the family.
* Every `stark_lf_transport_*` call outside the transport is in `stark_lf.c`.
* The transport's bit writer is called once, from the `ow_bus_t` write adapter. This is the
  enforcement STARK-1104's AC 3 deferred here.
* The carrier (`stark_hal_pwm_square`) is called only in the transport.
* The transport header names no send, modulate or write function but that writer.
* `stark_onewire`'s `write_byte` is static, and `ow_command_allowed()` admits exactly the six
  commands, resolved through their `#define`s.

## STARK-1108 — V2 RFID/1-Wire exit: soak, measurements, V1 LF checklist

**Goal.** The STARK-0708/STARK-1009 pattern:
* a soak on the LF image covering repeated reads of both tag kinds, the 1-Wire search and
  temperatures, saves and a module hot-plug;
* the measurements;
* `docs/bringup/v1-lf.md` with blank checks (coil and carrier on a scope, read range per tag kind,
  comparator threshold, 1-Wire timing on a logic analyser, an iButton contact, the DS18B20 against a
  reference thermometer, current, pin sharing);
* ROADMAP V1 exit 15 and the milestone's status.

**Deps.** STARK-1106, 1107.

**As built (2026-12-05).**
* **The soak.** `test/emu/soak/v11-soak.toml` (LF image, CI soak matrix `v11`), three passes
  with a hot-plug, passes. It is short rather than long: every pass already runs every stage, and
  the gates are the earlier soaks'. One finding while building it: when a launcher row dims, the
  selection moves to the next enabled row (SPI), so the third pass steps back up one row.
* **The checklist.** `docs/bringup/v1-lf.md` has 25 blank checks; ROADMAP V1 exit 15 points at
  it.
* **The record.** Measurements carry "V2 RFID/1-Wire exit criteria", and ROADMAP and README
  carry the status. No firmware change.

---

# USB-HID on our own, consenting machines (V2) — ADR-0025, ADR-0036

**Scope source:** [ROADMAP.md](ROADMAP.md) "V2 — USB-HID on our own, consenting machines",
[ADR-0036](DECISIONS.md), and [docs/SECURITY_SCOPE.md](docs/SECURITY_SCOPE.md):
* §2, the USB-HID row;
* §3, no covert operation and no bundled payloads;
* §4 guardrail 8.

This is the third V2 feature family: a boot-protocol keyboard on the native USB port. It types the
user's own `stark-hid v1` scripts from the card, under fixed limits, only after a confirmation and
visibly. The parser, the key map, the runner and the policy are pure and host-tested. The USB stack
sits behind one transport seam, with a test-only fake host on a test image of its own. Enumeration
on real hosts is a later HIL step. The pure tasks (1201–1203) need no hardware.

## STARK-1200 — open the USB-HID milestone (ADR-0036)

**Goal.** Design the third V2 family's seam and policy before any code: the ADR, the scope guardrail,
the ROADMAP milestone and this task breakdown. No code.

**Files.** `DECISIONS.md` (ADR-0036), `docs/SECURITY_SCOPE.md` (§4 guardrail 8), `ROADMAP.md` (the
milestone), `TASKS.md` (this section).

**AC.**
1. ADR-0036 names:
   * the pins against the console and the stack and its licences;
   * the single keyboard interface and its honest descriptors;
   * the arming lifecycle and the fixed limits;
   * the script format and the logging rule;
   * the emulator plan and the guard.
2. SECURITY_SCOPE §4 states the output policy as guardrail 8.
3. ROADMAP carries the milestone with exit criteria and guardrails.
4. TASKS lists STARK-1201 … 1208 with goals, files, ACs and dependencies.

**As built (2026-12-05).** As planned. No code.

## STARK-1201 — HID key map and report builder (pure, host-tested)

**Goal.** `components/stark_hid` (pure, L1):
* **The key map.** `hid_keymap` maps printable ASCII (0x20–0x7E) through a US layout to a usage
  (keyboard page 0x07) plus a shift flag. A key-name table covers `ENTER`, `TAB`, `ESC`,
  `BACKSPACE`, `SPACE`, arrows, `F1`–`F12`, `HOME`/`END`/`PGUP`/`PGDN`/`DELETE`/`INSERT`, and the
  modifiers `CTRL`/`SHIFT`/`ALT`/`GUI` (left-hand usages).
* **The report builder.** `hid_report` builds the 8-byte boot-keyboard report (modifier byte, a
  reserved byte, six key slots) for a press, and the all-zero release.

**Files.**
* `components/stark_hid/{CMakeLists.txt,hid_keymap.c,hid_report.c,include/hid_keymap.h,include/hid_report.h}`
* `scripts/gen_hid_vectors.py`, an independent Python reference from the HID Usage Tables, with
  `--check` run in CI lint, which generates `test/fake/fake_hid_vectors.h`.
* `test/host/test_hid_keymap.c` and `test/host/CMakeLists.txt`.

**AC.**
1. All 95 printable characters map to the reference's usage and shift, and every control byte or
   byte ≥ 0x7F is refused.
2. Every key name and modifier maps to its usage, case-insensitively. An unknown name is refused.
3. Reports are byte-exact against the reference for a plain key, a shifted key and a combination of
   up to four modifiers plus a key. The release report is eight zero bytes.
4. No ESP-IDF header. Host tests and clang-tidy are clean.

**Deps.** STARK-1200.

**As built (2026-12-05).**
* `components/stark_hid` (L2, pure): `hid_keymap.c` and `hid_report.c`.
* **How the two sides differ.** The firmware looks up by character: letters and digits are computed
  from their usage ranges, and punctuation is a table of (character, usage, shift).
  `scripts/gen_hid_vectors.py` builds the map the other way round, from the Usage Tables' rows
  (usage, unshifted legend, shifted legend). It checks that every printable character comes from
  exactly one key.
* **Key names.** A single letter or digit names its key without Shift, so `KEY CTRL+C` works.
  Names are matched by length, not by a NUL, so the parser can pass a slice of a line.
* **Tests.** `test_hid_keymap.c` has 7 tests. The vectors' `--check` runs in CI lint.
* No firmware caller yet; the build links nothing new.

## STARK-1202 — `stark-hid v1` script parser and the output policy (pure, host-tested)

**Goal.**
* **The parser.** `hid_script` parses ADR-0036 §5's format into a bounded step list (text run, key
  combination, delay). The header comes first, comments and blank lines are skipped, and every
  error carries its line number and a reason.
* **The policy.** `hid_policy` holds the fixed limits of ADR-0036 §4 as constants and checks a parsed
  script against them before it may be armed: size, lines, keystrokes, one delay and the whole run.
  It estimates the run's duration from the 10 ms report period.

**Files.**
* `components/stark_hid/{hid_script.c,hid_policy.c,include/hid_script.h,include/hid_policy.h}`
* `test/host/test_hid_script.c`
* The generator from STARK-1201 extended with script vectors.

**AC.**
1. Valid scripts parse to the reference's step list, keystroke count and duration estimate.
2. Every error kind is refused with its line:
   * a missing or wrong header;
   * an unknown command;
   * a non-ASCII or control byte in `TEXT`;
   * a bad combination or a bad delay;
   * a line over 255 bytes.
3. Every limit is accepted at its value and refused one past it, with a named reason.
4. There is no loop, repeat or include construct. The parser has no such keyword, and a test pins
   that each one is "unknown command".
5. Pure, with host tests and clang-tidy clean.

**Deps.** STARK-1201.

**As built (2026-12-05).**
* **Code.** `hid_script.c` and `hid_policy.c` in `components/stark_hid`. The parser scans bytes,
  and the reference in `scripts/gen_hid_vectors.py` is an independent regular-expression parser
  that writes 46 script vectors.
* **Decisions the plan left open:**
  * Commands are upper case and start in column 0, and key names are case-insensitive.
  * `TEXT` keeps the rest of the line, inner and trailing spaces included. A tab in it is a byte
    error; type a tab with `TAB`.
  * `ENTER`/`TAB` refuse any argument, even a trailing space.
  * A `DELAY` is 1–65 535 in decimal with no sign or leading zero. Policy caps it at 10 000.
  * Line 1 must be the header exactly, and a CR before each LF is ignored.
  * A file over 65 535 bytes is "too big" for the parser's 16-bit offsets. Policy refuses it as
    "size" anyway.
  * The estimate is two report periods per keystroke (press and release) plus the delays.
  * If the caller's step array overflows, steps are still counted but the script is refused as
    "lines". That can only happen past 256 lines.
* **Tests.** `test_hid_script.c` has 9 tests.

## STARK-1203 — the HID runner (pure, host-tested)

**Goal.** `hid_run` is a step machine that turns a checked step list into press and release reports
on a report sink. The pacing is one report per period, from an injected clock. It reports progress
(line, keystrokes sent), and its abort sends a release report before it stops.

**Files.**
* `components/stark_hid/{hid_run.c,include/hid_run.h}`
* `test/host/test_hid_run.c`, with a fake sink and a fake clock.

**AC.**
1. A run's reports equal the reference sequence for the vectors.
2. Reports are never closer than 10 ms on the clock, and delays are honoured.
3. An abort at any step boundary or mid-text yields one release report as the last report. The
   same holds for a sink failure (the host gone).
4. A run never starts without the policy's acceptance. Calling the runner with an unchecked script
   is refused.
5. Pure, with host tests and clang-tidy clean.

**Deps.** STARK-1202.

**As built (2026-12-05).**
* **Code.** `hid_run.c` in `components/stark_hid`: `hid_run_start`, `_poll`, `_wait_ms`, `_abort`.
  Each poll does at most one thing: a press, a release, or the start of a delay.
* **Decisions the plan left open:**
  * An abort is paced too: its release goes at once if a report is due, or at the next due poll,
    within one period. An abort during a `DELAY` cuts the delay short.
  * A final `DELAY` is waited out before "done".
  * After a sink failure the run attempts one release, then stops.
* **Tests.** The reference adds the timed report sequences for four scripts. `test_hid_run.c` has
  9 tests.

## STARK-1204 — USB transport seam, the real stack, the fake host and the USB test image

**Goal.**
* **The seam.** `components/stark_usb_transport`: install and uninstall the stack, a
  mounted/suspended state, send one report, and a callback for the host's state. The real side uses
  `espressif/esp_tinyusb` with ADR-0036 §2's descriptors and one HID keyboard interface.
* **The fake host.** It enumerates after a delay, decodes received reports through its own US table,
  and can unplug or suspend on a poke. It logs `emu-usb:` lines carrying a count and a hash, never
  the text.
* **The test image.** `test/emu/usb_image` with its own contract in `check_emu_image.py --image
  usb`: `stark_usb_transport` plus `stark_storage_medium`, by name. Its ADR (ADR-0037) records the
  contract and how the medium's mount transient is handled.
* **Build and CI.** The build option, the CI jobs and the first scenes.

**Files.**
* `components/stark_usb_transport/**`
* `test/emu/usb_image/**`
* `scripts/check_emu_image.py`, `scripts/test_check_emu_image.py`, `scripts/test_emu.py`,
  `scripts/test_emu.sh`, `scripts/build.sh`
* `.github/workflows/ci.yml`
* `dependencies.lock`
* PLATFORM.md (the stack, its version and licences), `DECISIONS.md` (ADR-0037)

**AC.**
1. The production image links the real stack. Nothing installs it at boot, and boot keeps
   `int` and `int_min` ≥ 200 000.
2. The USB image is built in CI, and `check_emu_image --image usb` holds.
3. A scene installs the fake, sees the host mount and unmount, and uninstalls.
4. Whether esp-emu tolerates the real install on the production image is measured and recorded. A
   failure is an in-app status, never a crash.

**Deps.** STARK-1203.

**As built (2026-12-05).**
* **The seam.** `components/stark_usb_transport` has install, uninstall, installed, host and
  send. The host state is polled rather than called back, so the fake needs no task or timer.
* **The real side.** `espressif/esp_tinyusb` `==3.0.1` (Apache-2.0, with TinyUSB, MIT, inside), with
  our own descriptors:
  - VID 0x303A, PID 0x4004 (the stack's HID-only PID);
  - "STARK ONE" for the manufacturer and product, and no serial number;
  - one boot-keyboard interface, 8-byte reports at a 10 ms interval.

  The host's LED output report is accepted and ignored.
* **The image.** The fake host and `test/emu/usb_image` follow ADR-0037. Its contract is
  `stark_usb_transport` and `stark_storage_medium`. The fake declares the same stack pin, so the
  component sets and sdkconfig match production.
* **Plan correction, which ADR-0036 §3 forces.** Nothing may install the stack at boot, and the
  service and app do not exist yet, so this task has no caller for the transport. That changes
  three ACs:
  * **AC 1**, production linking the stack with the boot floor kept, moves to STARK-1205. The
    service is the first caller; until then the linker drops the transport.
  * **AC 3**, a scene seeing the host mount and unmount, moves to STARK-1206's scenes.
  * **AC 4**, the real install in the emulator, moves to STARK-1206, which can arm on the
    production image.

  Here, `v12-usb-boot` shows the USB image boots with no `emu-usb:` line at all.
* **Measured.** USB image boot: `int_min` 210 072 and `heap` 210 180, against the 200 000 floor.
  All five builds have 0 warnings, and `check_emu_image` passes for all four images.

## STARK-1205 — the HID service (L3)

**Goal.** `stark_hid` binds the pure cores to the seam as the stack's one owner. It is an arming
state machine: idle, armed (stack installed, waiting for a host), ready (mounted), running, then
done/aborted and disarmed.
* Exactly one run per confirmation.
* Any key, an unplug or a suspend aborts.
* The status LED is on while running.
* Log lines carry counts, durations, the script hash and the outcome (`hid: run done keys=N ms=M`,
  `hid: run aborted line=N (<why>)`, `hid: run refused: <reason>`).

**Files.** `components/stark_hid/{stark_hid.c,include/stark_hid.h}` (the L3 part) and the host tests
for the state machine over a fake transport.

**AC.**
1. Host tests cover every transition, and refuse a run that was not confirmed, a second run on one
   confirmation, and a run when the host is not mounted.
   * *Moved here from STARK-1204:* the production image links the real stack through this
     service, and `diag: mem boot` keeps `int` and `int_min` ≥ 200 000. *(Moved again, to
     STARK-1206: see the As built.)*
2. An abort from each source ends with a release report and the stack uninstalled.
3. No log line contains script text. A test feeds a script with a marker and greps the captured log.

**Deps.** STARK-1204.

**As built (2026-12-05).**
* **The pure part.** `hid_session.c` is the state machine over an injected port (install,
  uninstall, host, send, busy LED). `hid_log.c` builds the console lines from counts, durations,
  the hash and a reason only. `hid_keymap_char()` is the reverse key map. `hid_stream_add/_hash`
  compute the stream a host decodes, by the fake host's rule (ADR-0037 §3), so a scene can compare
  the two hashes.
* **The L3 binding.** `stark_hid.c` provides load, arm, disarm, state, confirm, progress and run.
  `stark_hid_run()` blocks on the app worker and ticks every 1 ms. The script copy and step list
  (7 KB) are in PSRAM (`linker.lf`). `stark_board_led_busy()` holds the status LED on for the
  whole run.
* **Decisions:**
  * A script is loaded only while idle and armed only once the policy accepted it.
  * A confirmation needs a mounted host and is dropped if the host goes.
  * `start` consumes the confirmation.
  * Every end of a run uninstalls the stack.
  * Disarming while running gives the release its period first.
* **Plan correction.** The service has no caller until the app either, so the linker drops it;
  the AC moved here from STARK-1204 moves on to STARK-1206. An uncommitted experiment kept the
  whole path linked behind a never-true flag and measured production's boot:
  * `int_min` 208 368 (−1 584 B against 209 952), heap 208 476;
  * TinyUSB's `_usbd_dev` and `_hidd_itf`, and the service's session and lock, are internal;
    `s_script` and `s_steps` are in PSRAM (0x3c14…).
* **Tests.** `test_hid_session.c` has 11 tests. Host tests 112/112.

## STARK-1206 — the HID app: scripts, confirm, run, record

**Goal.** `apps/app_hid`, with no capability gate (ADR-0036 §3):
* **The list.** Scripts from `/stark/scripts/` on the card.
* **The detail.** Lines, keystrokes, estimate, layout, or the refusal reason.
* **Arm.** Shows the host state.
* **The confirmation.** It names the script and states "Only on a computer you own".
* **The running screen.** Progress and "any key aborts".
* **The result.** It can be recorded as `logs/hid_NNNN.txt` (`docs/hid-format.md`: name, size,
  FNV-1a, counts, outcome; no content), written and read back.

**Files.**
* `apps/app_hid/**`
* `main/app_registry.{c,h}`
* `docs/hid-format.md`
* The launcher scenes' `sel=` and registry lines.
* `test/emu/usb/*.toml`, the USB image's seed scripts (ours, harmless text).

**AC.**
1. Scenes on the USB image cover:
   * a run whose fake-host hash equals the script's;
   * an abort by a key mid-run;
   * an unplug mid-run;
   * a script refused for each limit kind;
   * no card;
   * the record saved and read back.
2. Nothing types before the confirmation, and arming alone sends no report: the fake host counts
   0.
   * *Moved here from STARK-1204/1205:*
     * the production image links the stack through the app, and `diag: mem boot` keeps `int`
       and `int_min` ≥ 200 000;
     * the fake host is seen mounting and unmounting;
     * arming on the production image in esp-emu is recorded, and a failure shows as an in-app
       status, never a crash.
3. No typed text appears on the console. The scenes forbid the seed scripts' markers.
4. Memory points meet the floor on the USB image, following the rule of the ADR-0035 addendum for
   the medium transient.

**Deps.** STARK-1205.

**As built (2026-12-05).**
* **The app.** `apps/app_hid` ("HID Keyboard"). Its rows are Script, Details, Arm, Run and Save
  record, and its jobs run one at a time on the worker (`hid_work.c`). A full-screen "Typing"
  view shows the line and keys while it types; any key press aborts, and so does the app
  stopping. The confirmation is `stark_ui_dialog_confirm`.
* **The scripts directory.** It is a fifth storage directory, `/stark/scripts` (`STARK_DIR_SCRIPTS`).
  The storage model has no subdirectories, so ADR-0036's `scripts/hid/` became `/stark/scripts/`.
* **The record.** The pure `hid_record.c` writes `logs/hid_NNNN.txt` (`docs/hid-format.md`).
  `test_hid_record.c` has 5 tests.
* **The launcher.** The app has a category of its own, "USB", registered after Hello (ADR-0036
  addendum). The later rows' logged numbers move up by two, and five scenes that walk down past
  Hello take one more press. The registry line now lists 21 apps.
* **The seed.** The USB image's seed holds eight scripts of our own: `hello`, `long`, and one per
  refusal (`big`, `delay`, `dur`, `keys`, `lines`, `loop`). Their marker `ZQX` is forbidden on
  the console in every scene.
* **Findings.**
  * A suspend that happens inside a send was reported as an unplug. The session now asks the host
    when a send fails with no reason pending, and `test_hid_session` has a test for it.
  * An `esp_timer` in the app (36 B of heap) made the USB image's `int_min` move after the
    medium's mount. The tick is now a static FreeRTOS timer.
  * Every image now links the stack, the service and the app. The storage test image, the
    fullest, booted at 199 412 B, below the floor. Its tables went to PSRAM: the script list, the
    list's rows and labels, and the 4 KB file copy. The duplicated name table was removed. That
    image now boots at 201 000 B, the thinnest margin of the five. What stays internal:
    * TinyUSB's state, 1 255 B (its endpoint buffers must be DMA-capable);
    * the service, 266 B;
    * the app's screens and flags.
  * Eleven scenes walk the launcher past the new row, and each needed one more press:
    * five that walk down past Hello;
    * `v01-hello`;
    * `v02-no-card`, which walks the whole menu; one press short, it opened WiFi/BLE, whose
      controller then starved the idle task;
    * `v07-i2c-bus`;
    * walks in `v01-soak`, `v03-soak` and `v07-soak`.

    All eleven were found by running every image's full scene set and every soak.
* **Measured.** The production boot is `int_min` 207 540, against 209 952 before the app (−2 412 B,
  the floor kept), and 205 832 in the app. The storage image boots at 201 000. On the USB image,
  `int` is ≥ 209 236 at every point, and `int_min` stays the medium's transient (203 112).
* **The ACs moved here from STARK-1204/1205.**
  * Production links the stack and keeps the floor, as measured above.
  * The fake host mounts and unmounts in every USB scene.
  * The real install cannot be reached in esp-emu, because production there has no card and so
    no script to arm with (`v12-hid-prod`). It is a V1 HIL check.

## STARK-1207 — the HID policy gate (`check_hid_policy.py`)

**Goal.** A check in `check.sh` with unit tests, like `check_radio_rx.py` and `check_lf_ro.py`
(ADR-0036 §8). It fails when:
* a TinyUSB or `esp_tinyusb` call appears outside `stark_usb_transport`;
* the transport is called outside `stark_hid`'s owner;
* the descriptors declare an interface other than HID keyboard, or a VID other than 0x303A;
* the install is reachable from `app_main`, a boot initialiser or an event handler other than the
  app's arm path;
* the policy constants differ from ADR-0036 §4;
* a repeat or loop keyword enters the parser.

**Files.** `scripts/check_hid_policy.py`, `scripts/test_check_hid_policy.py`, `scripts/check.sh`.

**AC.**
1. The real tree passes.
2. One unit test per rule shows that a planted violation fails.
3. The check runs in CI.

**Deps.** STARK-1206.

**As built (2026-12-05).**
* **The check.** `scripts/check_hid_policy.py` runs in `check.sh` as `hid-policy`, with 17 unit tests
  in `scripts/test_check_hid_policy.py`. Comments and string literals are removed before any rule
  is matched.
* **The rules:**
  * the stack's identifiers and headers (`tud_*`, `tusb_*`, `tinyusb_*`, `tusb.h`, `tinyusb.h`,
    `class/...`) appear only in `stark_usb_transport`;
  * its API is called only from `stark_hid.c`;
  * `stark_hid_arm()` is called only from `apps/app_hid`;
  * `main/` calls no `stark_hid_*` function at all;
  * the transport declares exactly one HID interface, with the keyboard protocol and report
    descriptor, and no other class or HID report type;
  * `idVendor` is `STARK_USB_VID`, which is 0x303A, and `iSerialNumber` is 0;
  * `sdkconfig.defaults` sets `CONFIG_TINYUSB_HID_COUNT=1` and enables no other class;
  * `hid_policy.h` holds exactly the ADR-0036 §4 values;
  * the parser's command words are exactly TEXT, KEY, DELAY, ENTER and TAB.
* The first run over the real tree found nothing.

## STARK-1208 — V2 USB-HID exit: soak, measurements, V1 HID checklist

**Goal.** The STARK-1009/1108 pattern:
* a soak on the USB image covering repeated runs, aborts, unplugs and records;
* the measurements;
* `docs/bringup/v1-hid.md` with blank checks:
  - enumeration on our own Linux, macOS and Windows machines;
  - no typing at boot or on a plug;
  - typing accuracy at the 10 ms period;
  - abort latency and the keys-up report on a USB analyser or the host's event viewer;
  - the armed state's memory on silicon;
  - the console and flashing unaffected;
  - current;
* ROADMAP V1 exit 16 and the milestone's status.

**Deps.** STARK-1206, 1207.

**As built (2026-12-05).**
* **The soak.** `test/emu/soak/v12-soak.toml` runs on the USB image as CI soak matrix entry `v12`.
  Its three passes each open the app, type hello.txt and save the record, end long.txt early (an
  abort key in passes 1 and 2, an unplug in pass 3) and leave. It passed first time:
  * root heap Δ 96 B;
  * `int` ≥ 209 236 at 28 points;
  * `hid-stop` spread 0 B;
  * `hid_0001` … `hid_0003` written and read back.
* **The checklist.** `docs/bringup/v1-hid.md` has 22 blank checks, and ROADMAP V1 exit 16 points
  at it.
* **The record.** Measurements carry "V2 USB-HID exit criteria". ROADMAP and README carry the
  status. No firmware change.

---

# Power management, part 1 (V2) — ADR-0038

**Scope source:** [ROADMAP.md](ROADMAP.md) "V2 — power management, part 1" and
[ADR-0038](DECISIONS.md).
* **This part:** an idle policy for the backlight, with one setting, a UI key filter so a dark
  screen never acts on a key, and a hold while visible work runs.
* **Evaluated:** automatic light sleep, on emulator evidence.
* **Deferred:** the battery, to the V1 parts.

## STARK-1300 — open the power-management milestone (ADR-0038)

**Goal.** Decide this part's scope and design before any code: the ADR, the ROADMAP milestone and
this task breakdown. No code.

**Files.** `DECISIONS.md` (ADR-0038), `ROADMAP.md`, `TASKS.md`.

**AC.**
1. ADR-0038 names:
   * the idle states and levels;
   * the one setting and its default, chosen against the scenes' longest key gap;
   * the waking-key rule;
   * the hold;
   * the light-sleep evaluation and its two outcomes;
   * the battery deferral.
2. ROADMAP carries the milestone with exit criteria and guardrails.
3. TASKS lists STARK-1301 … 1305.

**As built (2026-12-05).** As planned. No code.

## STARK-1301 — the idle policy (pure, host-tested)

**Goal.** `components/stark_power` with `power_idle.c` (L2, pure), a state machine over an injected
clock:
* `power_idle_key(now)` returns whether the key is consumed (true only from OFF);
* `power_idle_tick(now)`;
* `power_idle_hold()` / `power_idle_release()`;
* `power_idle_set_timeout(minutes)`;
* `power_idle_level(brightness)`, the backlight percentage now.

**Files.** `components/stark_power/{CMakeLists.txt,power_idle.c,include/power_idle.h}`,
`test/host/test_power_idle.c`, `scripts/check_layers.py`.

**AC.**
1. Host tests cover:
   * ACTIVE → DIM at half the timeout → OFF at the timeout, each to the millisecond;
   * a key from each state (consumed only from OFF);
   * a hold from each state (it wakes, and nothing dims while held);
   * a release restarting the idle time;
   * the setting "Off" (never dims);
   * a timeout change in each state;
   * the clock's wrap.
2. DIM is 20 %, or the brightness setting if that is lower.
3. Pure, with host tests and clang-tidy clean.

**Deps.** STARK-1300.

**As built (2026-12-05).** `components/stark_power/power_idle.c` (L2, pure) as planned. A key
resets the idle time from every state. The idle time is unsigned arithmetic, so it holds across
the clock's wrap. An extra release is harmless. `test_power_idle.c` has 8 tests, and host tests
pass 114/114. No firmware caller yet.

## STARK-1302 — the power service, the setting and the key filter

**Goal.** `stark_power.c` (L3) binds the policy to the backlight and the clock:
* a 1 s tick;
* the `power:` log lines;
* `stark_power_key()`, which the UI's new key filter calls before dispatch (`stark_ui_set_key_filter`,
  installed by the composition root);
* `stark_settings` gains `STARK_SET_SCREEN_OFF` (0 Off, 1, 2 (default), 5, 10 min), shown in the
  Settings app and applied by `settings_apply.c`.

**Files.**
* `components/stark_power/**`;
* `components/stark_ui/{ui_stack.c,include/stark_ui.h}`;
* `components/stark_settings/**`;
* `main/{stark_main.c,settings_apply.c}`;
* `apps/app_settings/**`;
* the scenes whose `settings: loaded` line or Settings rows change;
* `test/emu/v13-power-*.toml`.

**AC.**
1. Production scenes show:
   * the screen dimming at 60 s and turning off at 120 s;
   * a key from OFF consumed (the launcher does not move) and a key from DIM delivered;
   * "Screen off" set to 1 min, persisted across a reboot;
   * Off never dimming.
2. Every earlier scene and soak passes with the default.
3. `diag: mem boot` ≥ 200 000.

**Deps.** STARK-1301.

**As built (2026-12-05).**
* **The service.** `components/stark_power/stark_power.c` becomes L3, with sideways edges to
  `stark_event`, `stark_display`, `stark_input` and `stark_settings`.
* **The UI hooks.** `stark_ui_set_hooks(key_filter, frame)` is set by `main`. The filter sees
  every key event before the chords and the screens. The frame hook runs once per UI frame and
  advances the policy.
* **The waking key.** A key on a dark screen starts swallowing: every event of that key is
  consumed until its RELEASE, so neither its SHORT nor its LONG reaches anything.
* **The setting.** `STARK_SET_SCREEN_OFF` ("scroff": Off, 1, 2, 5, 10 min; default 2). It is a
  row in the Settings app, before "Restore defaults", and `settings_apply.c` sends it and the
  brightness to `stark_power_settings_changed()`.
* **Logging.** The `settings: loaded` line is unchanged. The new setting is logged as
  `power: screen off after <n> min` (or `never`).
* **The scenes.** `test/emu/power/v13-power-idle`, `-dim` and `-setting` run in a CI job of their
  own, `esp-emulator-power`. They idle for minutes of emulated time, at about 1/7 of real speed,
  so each has `wall_limit_s = 2400`.
* **Tests changed.**
  * `test_ui_settings`: a new golden hash for the five-row screen (rendered and inspected), the
    Screen off row stepped, `committed n=3`.
  * The self-test's evidence: "5 settings valid".
  * `v02-settings-persist` and `v02-soak`: Restore defaults is now row 5.
* **Measured.** Production boot `int_min` 207 508 with the service linked (−32 B).
* **A finding in storage.** The storage image's `v02-soak` and `v05-soak` failed `heap_delta_max`
  (4 004 B) on every run. Cause:
  * the log's first flush to the card comes one flush period (10 s) after the mount;
  * the card's first write takes a wear-levelling sector buffer for a moment;
  * the power service's few milliseconds at boot moved that write onto the diagnostics'
    periodic heap sample, which is on the same 10 s period, so the sample recorded the moment's
    low.

  The storage task now flushes at once on a mount. The lines reach the card sooner, the soaks'
  heap Δ is 0, and no gate changed.

## STARK-1303 — visible work holds the screen on

**Goal.** While an app's worker runs, the power service holds the policy, and it releases the hold
when the worker returns. The composition root wires the two, either through an event from the app
manager or by polling its worker state.

**Files.** `components/stark_app/**` (a worker-state event or query), `main/**`, the scenes.

**AC.**
1. Scenes show a worker longer than the dim time with the screen staying ACTIVE: a HID run on the
   USB image, and a storage write test.
2. The hold is released when the worker ends, and the idle time restarts.
3. An app stopped mid-job releases its hold.

**Deps.** STARK-1302.

**As built (2026-12-06).**
* **The worker announces itself.** `app_worker.c` publishes `STARK_SYS_APP_WORKER` (system id 12):
  arg 1 when a worker starts, arg 0 when it returns or is deleted at a join timeout. An atomic flag
  makes it exactly one end per start. The start is announced before the task is created, so a
  worker that returns at once still ends its hold.
* **The bridge.** `main/power_bridge.c` turns the event into `stark_power_hold()` and
  `stark_power_release()`, so `stark_app` never calls `stark_power`. If the bus drops an end, the
  hold stays in: the screen stays on, the safe way round.
* **The evidence.** `test/emu/usb/v13-power-hold.toml` runs our own seed `slow.txt` (two letters
  70 s apart) with no key pressed:
  * no `power: dim` during the run, and its hold released when it ends;
  * a second run stopped by the app closing (BACK held) releases its hold too.
* **Behaviour notes.** Every job's worker (list, load, arm, save) holds, so the logs gain
  `power: hold`/`release` lines. The app stopping ends a run as the abort key does (`(key)`). The
  USB seed now has 9 scripts, so `v12-hid-run` reads `list n=9`.
* **The storage write test.** Planned as evidence, it was not used: it lasts seconds, and the key
  that starts it already restarts the idle time.
* **A finding.** The full regression failed `v11-lf-read`. `lfapp: read start` was logged after the
  worker was created, and the worker, on the other core, logged `emu-lf: carrier on` first. The race
  was always there; the worker's start event moved the timing enough to lose it. The LF and HID
  apps now log `<job> start` before they start the worker.

## STARK-1304 — automatic light sleep, evaluated

**Goal.** Enable `CONFIG_PM_ENABLE`, DFS (80–240 MHz) and FreeRTOS tickless idle with automatic light
sleep. Give every timing-sensitive owner a PM lock while it works:
* input sampling;
* RMT (IR, LF);
* LEDC (the buzzer, the backlight, the carrier);
* the radios;
* USB while armed;
* SPI during a transfer.

Then run every emulator scene and soak.

**AC.**
1. Exactly one outcome:
   * **Enabled:** every scene and soak passes, the floor holds, and the scenes' timing gates
     (key repeat, IR, LF, Sub-GHz) are unchanged.
   * **Left off:** an ADR-0038 addendum records which gate broke and how, and the PM configuration
     is not committed.
2. Either way, measurements record the result.

**Deps.** STARK-1303.

**As built (2026-12-06).** Outcome: **left off**, recorded in the ADR-0038 addendum. No
configuration was committed.
* **Production boot `int_min`:**
  * 207 508 B before;
  * 189 700 B with ESP-IDF's S3 sleep defaults (CPU power-down and cache-tag retention buffers),
    17 808 B lower;
  * 203 332 B with those two off, 4 176 B lower (the sleep code in IRAM).
* **The storage test image:** 201 000 B before, 196 792 B with light sleep, which is below the
  floor. The floor is not lowered, so light sleep stays off.
* **Not reached:** the timing gates, because the memory gate failed first.
* **Also found:** ESP-IDF's default GPIO isolation in sleep (`CONFIG_PM_SLP_DISABLE_GPIO`) would
  float the outputs. Any later attempt must hold the backlight, the chip selects and the LED.
* **Revisit at V1,** with the PCB's RAM budget and current measurements.
* **A tooling note.** The production build keeps a generated `sdkconfig` at the repository root
  (git-ignored). A change to `sdkconfig.defaults` that turns an option off reaches the build only
  after that file is deleted.

## STARK-1305 — power part 1 exit: soak, measurements, V1 power checklist

**Goal.**
* **The soak.** A soak of idle, dim, off and wake cycles with holds in between.
* **The measurements.**
* **The checklist.** `docs/bringup/v1-power.md` with blank checks:
  * backlight current at 100 %, 20 % and 0;
  * idle and sleep current;
  * wake latency from OFF;
  * no key acting on a dark screen;
  * the hold during a HID run, a scan and a save on hardware.
* **ROADMAP.** V1 exit 17 and the milestone's status.

**Deps.** STARK-1304.

**As built (2026-12-06).**
* **The soak.** `test/emu/soak/v13-soak.toml` runs on production as CI soak matrix entry `v13`. It
  sets "Screen off" to 1 min, then runs three passes. Each pass holds App Test's worker demo for
  40 s with no key, leaves the app, idles 62 s through the dim and the off, and wakes the screen
  with an OK. Root heap Δ 0 B.
* **A defect it found.** A key that woke a dark screen had its PRESS and RELEASE consumed, but the
  SHORT the input service emits after the release went through, so the OK opened App Test. A dark
  screen acted on a key. `v13-power-idle` used DOWN, which acts on PRESS, so it missed this.
  * **The fix.** The swallow moves into the pure core, as `power_idle_filter()`. It consumes every
    event of the waking press until its SHORT, or until its RELEASE after a LONG.
  * **The test.** `test_power_idle` covers a short, a long and a repeating press, another key
    during the swallow, and the dim case.
* **The checklist.** `docs/bringup/v1-power.md` has 14 blank checks: an OK over a dialog, a held
  key, wake latency, backlight current at each level, and the idle current over an hour.
* **The record.** ROADMAP gains V1 exit 17 and the milestone's status. Measurements carry "V2
  power part 1 exit criteria", and README carries the status.

---

# Host tools for the card's files (V2) — ADR-0039

**Scope source:** [ROADMAP.md](ROADMAP.md) "V2 — host tools for the card's files" and
[ADR-0039](DECISIONS.md). `tools/starkcard` is a stdlib-only, read-only Python package. It reads,
checks and exports the card's files, and it is held to the firmware by files the firmware's own
writers produce.

## STARK-1400 — open the host-tools milestone (ADR-0039)

**Goal.** Design the milestone before any code: the ADR, the ROADMAP milestone and this task
breakdown. No code.

**AC.**
1. ADR-0039 names the package, the commands, the read-only rule, the grammar rule and the fixture
   check.
2. ROADMAP carries the milestone.
3. TASKS lists STARK-1401 … 1404.

**As built (2026-12-06).** As planned. No code.

## STARK-1401 — the package and the log formats

**Goal.** `tools/starkcard/` with the CLI (`check`, `show`, `export --json`), recognition by the
header line, and parsers for the logs and scripts:
* the LF read (docs/lf-format.md);
* the Wi-Fi/BLE survey (docs/wifi-format.md);
* the HID run record and the HID scripts (docs/hid-format.md, the policy limits included).

**Files.** `tools/starkcard/**`, `scripts/test_starkcard.py`.

**AC.**
1. Each format's documented example parses to the expected fields.
2. Each invalid form is refused with its line: a wrong header, a missing or unknown line, a bad
   number, a missing `-- end --`, and over-long lines. For HID scripts these are the grammar
   errors and every policy limit.
3. `check` exits 0 for valid files and 1 for any invalid one, and `export --json` prints one object
   per file.
4. The package uses the standard library only, and its tests run in CI's script tests.

**Deps.** STARK-1400.

**As built (2026-12-10).**
* `tools/starkcard/` (standard library only): `__main__.py` (the `check`, `show`, `export --json`
  CLI), `registry.py` (detect by the header line), `errors.py`, `_util.py` (a line cursor and the
  canonical-number helpers), and the parsers `lf.py`, `wifi.py`, `hid_record.py`, `hid_script.py`.
* The three firmware-log formats have no firmware reader, so `starkcard` is their reference. Each
  is parsed strictly from its format document: the header on line 1, the lines in order, no blank
  lines, every count and range checked, and `-- end --` with nothing after it. `hid_script.py`
  mirrors `hid_script.c`'s grammar and `hid_policy.c`'s limits.
* **A note on the LF format doc.** Its first code block is a grammar template (`<vv>` placeholders),
  not a file; the real example is the later block. The tool reads files, not templates.
* **Tests.** `scripts/test_starkcard.py` (18 tests, run by the scripts' unittest discovery): each
  format's example and variants, each rejection with its line, the committed wifi seed, and the CLI
  exit codes and JSON. It puts `tools/` on `sys.path`.

## STARK-1402 — the capture formats

**Goal.** Parsers for the IR (`stark-ir 1`), Sub-GHz (`stark-subghz 1`) and NFC (`stark-nfc 1`)
captures:
* the rf and nfc files as strictly as `subghz_raw.c` and `nfc_dump.c` (sizes, order, ranges, sign
  alternation, the page count and numbering);
* the ir file as tolerantly as `ir_raw.c` (comments, unknown keys) with its ranges.

**Files.** `tools/starkcard/**`, `scripts/test_starkcard.py`.

**AC.**
1. The documented examples parse.
2. Every rejection the format documents is refused with its line.
3. Same tooling rules as STARK-1401.

**Deps.** STARK-1401.

**As built (2026-12-10).**
* `tools/starkcard/{ir,subghz,nfc}.py`, registered in `registry.py` as first-content-line headers.
* **NFC** matches the firmware's own parser (`nfc_dump.c`), the one capture format with a reader:
  upper-case hex only, whole-line `#` comments only, no `\r`, no blank lines between fields, the
  fields in order, exactly `pages` numbered page lines, nothing after.
* **Sub-GHz** is as strict as `subghz_raw.c`: five header lines in order, the band and ranges,
  canonical decimals, the symbols' sign alternation (first positive) and the 2 s span, at most 16
  to a line, inline `#` comments, lines ≤ 160 before a `#`, the file ≤ 24 576 bytes.
* **IR** is as tolerant as `ir_raw.c`: a comment may precede the header, unknown keys are ignored,
  `timings` is required (1–256 values, each 1–65535, decimal or `0x`), `carrier` 20000–60000.
* **Held to the firmware already.** The committed `.ir` seeds parse, and `lab_bad.ir` (which the
  firmware also rejects) is refused. STARK-1403 adds `.rf` and `.nfc` fixtures from the writers.
* **Tests.** `test_starkcard.py` grows to 27: each capture example and variants, every documented
  rejection with its line, and the committed `.ir` seeds (with `lab_bad.ir` expected to fail).

## STARK-1403 — fixtures written by the firmware's own writers

**Goal.** `test/host/gen_card_fixtures.c` writes one file of each kind into the host build
directory. It uses the firmware's pure writers: `lf_log`, `wifi_log`, `hid_record`, the ir and rf
writers, and the NFC dump writer. A CTest then runs `python3 -m starkcard check` on them.

**Files.** `test/host/gen_card_fixtures.c`, `test/host/CMakeLists.txt`.

**AC.**
1. The fixture test passes in the host test run (and so in CI).
2. A deliberate change to one writer's header makes it fail. This is shown once, locally, and
   recorded.

**Deps.** STARK-1402.

**As built (2026-12-10).**
* `test/host/gen_card_fixtures.c` writes one file of each kind (`lf`, `hid`, `wifi`, `ir`, `rf`,
  `nfc`) into a directory, using the firmware's own pure writers only: `lf_log_line`,
  `hid_record_line`, `wifi_log_line` + `ble_svc_line` + the literal `-- end --`, `ir_raw_format`,
  `subghz_raw_format` and `nfc_dump_format`. The host target links just those writers and their
  dependencies.
* `test/host/run_card_fixtures.cmake` is the CTest body: it runs the generator, then
  `python3 -m starkcard check` on the six files from `tools/`. `stark_starkcard_fixtures` is now
  part of the host test run (115 tests), so it runs in CI's `host` job.
* **The break was shown (AC 2).** Changing the LF writer's header to `v2` made the fixture test
  fail (`starkcard rejected a firmware-written fixture`), then it was reverted. The tool is held
  to the firmware.
* **A CMake slip, caught and fixed.** A single-occurrence string replace first hit the
  `ir_core_nocov` object library instead of the new target; it was restored and the gen target's
  IR sources set correctly (`ir_raw` needs `ir_codec` and the per-protocol codecs for
  `ir_decode`/`ir_encode`/`ir_protocol_name`).

## STARK-1404 — host tools exit

**Goal.**
* `docs/host-tools.md`, covering the commands, the formats, the JSON shapes and the read-only
  rule;
* a row in docs/DEVELOPMENT.md;
* README and ROADMAP status.

**Deps.** STARK-1403.

**As built (2026-12-10).** `docs/host-tools.md` documents the commands, the recognised formats
(by header line), the JSON output and the read-only rule. `docs/DEVELOPMENT.md` gains a row,
and README and ROADMAP carry the status. The milestone is complete.

---

# USB firmware update (V2) — ADR-0040

The owner updates the device from a released image over USB, and the device recovers from a bad one.
A dual-OTA flash layout, a pure verified-before-boot core, an armed USB MSC staging volume, a
Firmware Update app and an emulator test image. Software and emulator first; real USB and real flash
timing are a V1 HIL step (ADR-0040 decision 5).

## STARK-1500 — open the firmware-update milestone (ADR-0040)

**Goal.** Design the milestone before any code: the ADR, the ROADMAP milestone and this task
breakdown. No code.

**AC.**
1. ADR-0040 names the dual-OTA layout, the pure core and its rejections, the armed MSC staging path,
   the emulator test image, and what stays HIL.
2. ROADMAP carries the milestone.
3. TASKS lists STARK-1501 … 1507.

## STARK-1501 — the dual-OTA flash layout

**Goal.** `partitions.csv` becomes `nvs` + `phy_init` + `otadata` + `ota_0` (4 M) + `ota_1` (4 M) +
`fwstage` (4 M FAT), replacing `factory`. The bootloader rollback/anti-rollback Kconfig is set. Every
emulator image's partition table follows (they derive from the production table). No update logic
yet: the device boots `ota_0` and self-confirms so it never rolls back on a normal boot.

**Files.** `partitions.csv`, `test/emu/*/partitions.csv`, `sdkconfig.defaults`, `HARDWARE.md §8`,
`scripts/check_emu_image.py` (if the image checks assert the table).

**AC.**
1. `idf.py build` clean; the app fits `ota_0`.
2. Every emulator image builds and its `check_emu_image.py` passes with the new table.
3. Every existing scene and soak stays green. The 200 000 B floor holds.
4. On a normal boot the running slot is marked valid (no accidental rollback).

**Deps.** STARK-1500.

## STARK-1502 — the pure update core (`stark_fwupdate`, host-tested)

**Goal.** A pure core: parse `esp_app_desc` (magic, project, app/IDF version, 32-byte SHA-256), check
the image fits the inactive slot, enforce anti-rollback, and run the state machine `IDLE → RECEIVING
→ VERIFYING → READY → APPLYING → PENDING_VERIFY → CONFIRMED | ROLLED_BACK`. No ESP-IDF header.

**Files.** `components/stark_fwupdate/**` (core + public header), `test/host/**`.

**AC.**
1. Host tests cover every transition, the hold at PENDING_VERIFY, and every rejection (bad magic,
   wrong chip/project, short image, oversize image, older version, SHA-256 mismatch), each with its
   reason.
2. Layer check passes: no ESP-IDF header in the core.
3. Warnings-as-errors clean; `fmt --check` clean.

**Deps.** STARK-1501.

**As built (2026-12-11).** `components/stark_fwupdate` holds the pure core, three files and no ESP-IDF
header (L3 in `scripts/check_layers.py` for the adapter to come; today it requires only `stark_err`).
* `fw_image` verifies the image as a stream, so the staged file never has to fit in RAM: the 24-byte
  header (magic 0xE9, 1…16 segments, chip id, `hash_appended`), the segment walk, the 256-byte
  `esp_app_desc` at the start of the first segment (magic 0xABCD5432, NUL-terminated version/project/
  IDF fields, the project name, `secure_version` against the running one), the padding and XOR
  checksum byte, then the appended SHA-256 recomputed over every earlier byte. It refuses with the
  first reason found (bad magic, malformed, wrong chip, wrong project, no SHA-256, short, oversize,
  older version, checksum, SHA-256 mismatch, trailing data) and reads nothing after a refusal. An
  image whose declared size exceeds the slot is refused before a byte is read.
* `fw_sha256` is a portable FIPS 180-4 SHA-256, so the same verifier runs on the target and the host.
* `fw_update` is the state machine with its side exits (disarm, refused, decline, apply failed — the
  reason is kept until the next arm) and its start from the bootloader's view (`fw_update_boot`:
  normal, pending, rolled back). PENDING_VERIFY accepts only self-confirm or rollback.
* Evidence: `test_fw_sha256` (FIPS examples, a million 'a', every split, the padding edges),
  `test_fw_image` (a good image at every chunk size and every padding length, each refusal on its
  own, every truncation short), `test_fw_update` (the full state × event table). The verifier also
  accepted the real `idf.py build` output (`stark-one.bin`, 1 359 200 B, project `stark-one`, IDF
  v6.1), refused it as "older version" against a floor of 1, and as "checksum mismatch" with one
  byte flipped.

## STARK-1503 — the OTA apply adapter and the emulator apply path

**Goal.** The ESP-IDF adapter behind the core's seam: `esp_ota_begin/write/end/set_boot_partition`,
`esp_app_get_description`, `esp_ota_mark_app_valid_cancel_rollback`. The read-back of the staged image
from `fwstage`, the verify, the apply to the inactive slot and the pending/self-confirm handshake. In
the emulator the staged image is injected into `fwstage`; apply → reset → the new slot runs and
self-confirms.

**Files.** `components/stark_fwupdate/**` (adapter), the emulator apply wiring.

**AC.**
1. In the emulator a staged good image applies, the device resets, and the new slot self-confirms.
   *(ADR-0041 §3: verified by STARK-1506's good-image scenario, the first point at which the
   firmware has an owner-confirmed trigger; here, the boot path runs on the production image in
   the emulator and the apply sequence is host-tested.)*
2. A bad image (SHA-256 mismatch) is refused before any OTA byte is written; the running slot is
   untouched. *(Host-tested with a fake port, `test_fw_apply.c`; in the emulator, STARK-1506's
   bad-image scenario.)*
3. The adapter is the only file that includes `esp_ota` headers.

**Deps.** STARK-1502.

**As built (2026-12-12).** ADR-0041. `fw_apply.c` (pure) runs verify-then-write over a port:
`fw_apply_check` reads and verifies the whole staged file with no slot call; `fw_apply_write`
reads it again, verifies it again while streaming it into the slot and finishes and selects the
slot only for FW_OK with the confirmed size and SHA-256, aborting otherwise. 12 host tests
(`test_fw_apply.c`): the good image checked then copied byte for byte at every chunk size; SHA-256
mismatch, older version and oversize refused with not one slot call; a file corrupted, replaced or
resized after the check aborted and never selected; open, read, begin, write and finish failures.
`stark_fwupdate.c` is the L3 service and OTA adapter (the port over stdio and `esp_ota_*`, the
policy from `esp_app_get_description` and the inactive slot, a 4 KB buffer only while a check or an
apply runs, a static mutex), and the only `esp_ota` includer — `scripts/check.sh`
`ota-adapter-only`; the Self-Test flash check now reads the running slot through it. The composition
root calls `stark_fwupdate_init` after the UI task starts: it logs `fwupdate: boot slot=… state=…
version=…` and confirms a pending image (`fwupdate: self-confirmed slot=…`).

## STARK-1504 — the armed USB MSC staging interface

**Goal.** Armed from the app (lazy bring-up, ADR-0028/0036), present one USB MSC interface backed by
the `fwstage` FAT volume over `stark_usb_transport`/`esp_tinyusb`; disarm and uninstall on leave.
Honest descriptors (VID 0x303A, "STARK ONE"). Nothing at boot or on a plug installs it.

**Files.** `components/stark_usb_transport/**` or a sibling MSC adapter, the arm/disarm wiring.

**AC.**
1. The MSC stack installs only when armed and uninstalls on leave; a boot/settings/plug path never
   installs it.
2. The descriptors are honest; the volume is the `fwstage` partition only.
3. Build clean; the floor holds (installed only while armed).

**Deps.** STARK-1503.

**As built (2026-12-12).** ADR-0042.

* **The component.** `components/stark_usb_msc` (L1) owns the `fwstage` volume through esp_tinyusb's
  MSC storage over a wear-levelled partition. The volume is exported to the host (stack installed),
  mounted for the device at `/fwstage` (stack uninstalled), or off. Moving between owners always
  passes through "no medium" for the host. A volume with no FAT is formatted before its first
  export.
* **Descriptors.** VID 0x303A, PID 0x4002, "STARK ONE" strings, no serial number, exactly one MSC
  interface. The SCSI INQUIRY answer is "STARK" / "STARK ONE stage", replaced through
  `-Wl,--wrap=tud_msc_inquiry_cb`.
* **The service.** `stark_fwupdate` is its only caller:
  * `arm` exports the volume (on failure the machine stays IDLE);
  * `check` mounts it before reading `STARK_FWUPDATE_STAGED`;
  * a refusal, a decline, an apply and a disarm close it.

  `scripts/check_hid_policy.py` (now the USB policy) enforces all of this, with unit tests:
  `stark_usb_msc_*` only from `stark_fwupdate.c`, `stark_fwupdate_arm` only from
  `apps/app_fwupdate`, nothing on the boot path, one MSC interface, a 512 B buffer, no MSC worker
  task.
* **Sectors.** FAT and wear-levelling sectors are 512 B (`sdkconfig.defaults`). The host sees
  512-byte blocks and the static MSC endpoint buffer is 512 B.
* **The floor.**
  * The storage image's boot heap is 202 032 B (it was 200 864 B). The diagnostics app's rows and
    the NFC view's read copy moved to PSRAM to make up for the MSC class's static state.
  * Production DIRAM `.bss` falls 912 B.
* **Not verified here.** Nothing in this task arms the volume: the app is STARK-1505. The emulator
  has no USB OTG device, so real enumeration and transfer are STARK-1507's V1 checklist.

## STARK-1505 — the Firmware Update app

**Goal.** The app: arm, wait for a staged `firmware.bin`, read it back and verify (STARK-1502), show
its project name, version, size and SHA-256, ask the owner to confirm, apply (STARK-1503), show
progress and the result, and surface the rollback story. Confirm is a deliberate in-app action.

**Files.** `components/stark_app_fwupdate/**` (or the app registry convention), the composition-root
registry line.

**AC.**
1. The app arms, shows the staged image's identity, and applies only after an explicit confirmation.
2. A refused image (bad hash or older version) is shown as refused; the device stays on the running
   slot.
3. Added as one app component with the registry line at the composition root (ADR-0016), under the
   line budget.

**Deps.** STARK-1504.

**As built (2026-12-12).** ADR-0043.

* **The app.** `apps/app_fwupdate/app_fwupdate.c` (one file), filed under "USB" after HID Keyboard,
  plus one registry line. Its rows are Running, Arm, Check and Apply, and each runs as one job on
  the app worker:
  * Check shows a progress screen, then the image's project, version, size and SHA-256 prefix, or
    "Refused: <verdict>" with the running version.
  * Apply's confirm dialog names the full SHA-256. A second dialog offers the restart.
  * A rollback is shown when the app opens.
  * Leaving the app disarms or declines whatever is open.
* **The service.** `check` and `apply` take a stop callback, polled between 4 KB chunks; a stop
  returns the new `STARK_ERR_CANCELLED`, and an apply aborts the slot. The state is readable without
  the lock. New calls: `running_version`, `host_connected`, `progress` and `restart` (PENDING_VERIFY
  only).
* **The USB test image.** Its fake transport defines inert `tud_hid_*` callbacks, because the app
  links esp_tinyusb's HID class driver into every image.
* **Line budget.** No numeric budget exists in the plan. The app is one file of about 460 lines,
  smaller than the HID app.
* **Not verified here.** The app's emulator scenarios are STARK-1506. Real USB is STARK-1507.

## STARK-1506 — the firmware-update emulator test image and scenario

**Goal.** A `fwupdate` test image (ADR-0037's pattern) with a fake host that stages an image into
`fwstage` and the dual-OTA layout in emulated flash; `scripts/check_emu_image.py --image fwupdate`.
Scenarios: stage → verify → apply → reset → self-confirm; and a rejected image (SHA-256 mismatch,
then an older version) refused.

**Files.** `test/emu/fwupdate_image/**`, `scripts/check_emu_image.py`, `scripts/emu_shards.py` /
the emulator scenario set, CI matrix entry.

**AC.**
1. `check_emu_image.py --image fwupdate` passes; the image's substitutions are closed and named.
2. The good-image and the two bad-image scenarios pass in CI. They are also STARK-1503's emulator
   acceptance (ADR-0041 §3): the good image applies, resets and self-confirms; the bad one is refused
   before any OTA byte and the running slot is untouched.
3. Every other image's check still passes.

**Deps.** STARK-1505.

**As built (2026-12-12).** ADR-0044.

* **The image.** `test/emu/fwupdate_image` has one substitution, `stark_usb_msc` (a fake host), and
  production's partition table exactly. `check_emu_image.py --image fwupdate` holds, with six
  contract tests.
* **The seed.** `stage.py` writes `good.bin` (the image itself), `badhash.bin` and `other.bin` into
  the flashed `fwstage` volume. At export the host renames the file the poke `emu_fw_file` picks to
  `firmware.bin`.
* **Resets.** The harness gained resets the firmware does itself (`soft_resets`, `reset_by_ms`, a
  `boot` index on presses and pokes), with five harness tests.
* **The scenes.**
  * `v15-fw-apply`: arm, check (verified), apply to `ota_1`, restart. The bootloader loads
    0x420000, the slot boots pending and self-confirms, and the app then opens on CONFIRMED.
  * `v15-fw-refused`: "sha-256 mismatch", then "wrong project". After a reset the bootloader still
    loads 0x20000 and the image is "normal".
  * In both, no OTA line comes before a refusal. They also stand as STARK-1503's emulator
    acceptance.
* **Bug found.** The adapter clamped every file to 4 GB, because a signed 32-bit `off_t` was
  compared with `(off_t)UINT32_MAX`. Every update was refused as "image too large". It is fixed in
  `stark_fwupdate.c`.
* **Deviation.** "An older version" cannot be staged while the production secure version is 0
  (ADR-0044 §3). The wrong-project image is the second refusal, and older-version stays host-tested.
* **Memory.** The lowest `int_min` is 200 452 B, during the apply: 452 B above the floor.

## STARK-1507 — firmware-update exit: soak, measurements, V1 HIL checklist

**Goal.** Soak stays green; the measurements and the UNVERIFIED notes are recorded; the V1 HIL
checklist `docs/bringup/v1-fwupdate.md` is written (real USB enumeration, the MSC transfer, flash
timing, a power-loss during apply); README, ROADMAP and docs/DEVELOPMENT carry the status.

**Files.** `docs/measurements.md`, `docs/bringup/v1-fwupdate.md`, `README.md`, `ROADMAP.md`,
`docs/DEVELOPMENT.md`, `TASKS.md`.

**AC.**
1. The soak matrix stays green with the dual-OTA layout and the armed MSC path.
2. `docs/measurements.md` records what is verified in software/emulator and what is UNVERIFIED
   (real USB, real flash timing, power-loss recovery).
3. The V1 HIL checklist exists with blank checks; README/ROADMAP/DEVELOPMENT carry the status.

**Deps.** STARK-1506.

**As built (2026-12-12).**

* **The soak.** `soak/v15-soak.toml` runs on the fwupdate test image, CI soak matrix `v15`. It does
  three applies, each in its own boot, alternating `ota_1`, `ota_0`, `ota_1`; each self-confirms.
  A fourth boot opens the app on CONFIRMED. `fw-open`, `fw-check` and `fw-apply` int are each at
  spread 0 B over the passes. The lowest `int_min` is 200 452 B. It passed in 208 s.
* **The fake host.** The rename uses up `good.bin` on the first pass. The host now says it keeps
  the earlier `firmware.bin` (`emu-msc: host keeps firmware.bin`), as a real stick would. Before,
  it reported "host has no good.bin" and the check read the earlier copy silently.
* **The records.**
  * `docs/measurements.md` gains the emulated figures and the exit evidence. The real USB, flash
    timing and power-loss rows are UNVERIFIED.
  * `docs/VALIDATION.md` gains §3.15, and TESTING gains the host-test and soak rows.
  * `docs/bringup/v1-fwupdate.md` has 16 blank checks; it is ROADMAP V1 exit 18.
  * README, ROADMAP ("complete (software / emulator-verified)") and DEVELOPMENT §4.2 carry the
    status.

---

# Breadboard kit: the owner's parts (V1 prototype) — ADR-0045

**Scope source:** [ROADMAP.md](ROADMAP.md) "V1 prototype — the breadboard kit" and ADR-0045. The
owner's breadboard has a 1.3" ST7789 240×240 panel with no CS line and an RC522 NFC reader, not
the 2.8" ILI9341 and PN532 that V0 was built around. This milestone makes one firmware drive both
sets of parts, chosen by a board variant, and writes the owner's build guide. The default board,
the production image and every emulator image are unchanged.

## STARK-1600 — open the breadboard-kit milestone (ADR-0045)

**Goal.** Record the decision, the pin map and the task breakdown before the code lands.

**AC.**
1. ADR-0045 names the board variant, the kit's pin map, the second SPI bus for a panel without CS,
   the ST7789 panel choice, the RC522 frontend, and what stays UNVERIFIED.
2. ROADMAP carries the milestone, and TASKS lists STARK-1601 … 1605.

## STARK-1601 — the kit board profile and the ST7789 panel

**Goal.** `STARK_BOARD_DEVKITC1_KIT` with the ADR-0045 pin map, a panel on its own SPI3 bus when it
has no CS, and the Kconfig panel choice (ILI9341 320×240 by default, ST7789 240×240 for the kit).

**AC.**
1. `scripts/build.sh --docker --kit` builds with zero warnings; CI job `firmware-kit` builds it and
   uploads the flash files.
2. The default build's pin map, panel and behaviour are unchanged; the emulator boots it as before.
3. HARDWARE §2.5 holds the kit's pin table; DEVELOPMENT documents the build and the local flash.

## STARK-1602 — every screen on a 240-px-wide panel

**Goal.** Every screen lays out from the display's width, so a 240×240 panel loses no value.

**AC.**
1. A host test renders the launcher, the dialog, the status bar and every app's main screens at
   240×240: nothing outside the surface, and no value cut.
2. At 320 px every existing host test and emulator scene passes unchanged.

## STARK-1603 — an RC522 frontend for stark_nfc

**Goal.** stark_nfc drives an RC522 on SPI2 through the same reader, writer and dump flows as the
PN532, behind a frontend seam. The PN532 path is unchanged and found first.

**AC.**
1. The pure RC522 driver and the seam are host-tested against a fake MFRC522: every catalogue tag
   identified as on the PN532 path, NTAG read, dump and NDEF write, cascade levels, timeouts and
   CRC errors. MFAuthent is never written (SECURITY_SCOPE).
2. Every NFC emulator scene (PN532) passes unchanged.
3. The RC522 on hardware is UNVERIFIED until the kit's bring-up.

## STARK-1604 — the kit's build guide

**Goal.** `docs/bringup/kit/` holds the owner's build guide in Turkish: every connection as module
pin → GPIO → voltage, wiring diagrams, the build order with a check per step, flashing,
troubleshooting and a blank checklist. It is rendered to `wiring.pdf` by `scripts/render_kit_pdf.sh`.

**AC.**
1. Every pin in the guide matches HARDWARE §2.5 and `components/stark_board`.
2. The PDF renders from the HTML in the repository; no external resources.

## STARK-1605 — kit exit: integration and status

**Goal.** The four pieces together on one branch: the kit image built with the RC522 frontend and the
narrow layout, every check and emulator image green, and README/ROADMAP carrying the status.

**AC.**
1. CI green on the integrated branch, `firmware-kit` included.
2. README, ROADMAP and VALIDATION state: build-verified and host-tested, UNVERIFIED on hardware
   until the owner runs the guide's checklist.

**Deps.** STARK-1601 … 1604.

**As built (2026-12-13).** ADR-0045.

* **STARK-1601.** `board_devkitc1_kit.c` holds the kit's pin table, and `board_init.c` is now shared
  by both boards. SPI3 serves a panel with its own bus, using mode 3 when the panel has no CS.
  `stark_board_validate` gains two rules: the panel's bus pins are both set or both -1, and a panel
  without CS has its own bus. The ST7789 driver is ESP-IDF's built-in `esp_lcd_new_panel_st7789`.
  The kit defaults are RGB order, inversion on, no swap, no mirror and gaps 0, all to be confirmed
  at bring-up. The default board's boot `int_min` is unchanged at 207 940 B.
* **STARK-1602.** `stark_ui_text_cols()`, a list-row rule that cuts a label one cell before its
  value, and a narrow dialog layout. Fourteen apps shorten or wrap where a value would be lost, each
  with a NOTE. There are 13 `test_ui_narrow*` suites, and every frame at 320 px is pixel-identical.
* **STARK-1603.** The frontend seam (`nfc_frontend.h`) puts PN532 and RC522 behind one interface.
  `rc522.c` is pure. `nfc_transport_spi.c` is the RC522's port on SPI2. The fakes assert that
  MFAuthent is never written. The new tests are `stark_rc522_tests` (10) and
  `stark_nfc_rc522_tests` (9). All 9 NFC emulator scenes pass unchanged.
* **STARK-1604.** `docs/bringup/kit/wiring.html` is rendered to a 14-page `wiring.pdf` by
  `scripts/render_kit_pdf.sh`. The guide marks what could not be verified: the regulator's rating,
  the SD and IR module pin orders, and MISO release.
* **The floor.** CI caught that the narrow layout's row tables and the RC522 state cost 815 B of
  internal statics. That put the fwupdate image's apply at `int_min` 199 620 B, under the floor:
  the ADR-0044 revisit trigger. The NFC, I2C and Sub-GHz view tables moved to PSRAM
  (`EXT_RAM_BSS_ATTR`), as STARK-1503 did for the IR lists. The apply's lowest `int_min` is now
  202 564 B. The floor is not lowered.
* **Checks.** Host tests: 134 of 134. `check.sh`, fmt and tidy are clean. The production and kit
  builds have 0 warnings, and `v0-boot` and `v01-navigation` pass.

---

## STARK-1606 — the kit's stage-by-stage assembly guide

**Goal.** A second owner guide in `docs/bringup/kit/`, for a builder with no breadboard
experience: which part goes on which of the two breadboards (830 and 400 points), in which hole,
in which order, with a figure and a check per stage. The pin map is unchanged; `wiring.pdf` stays
the electrical reference.

**AC.**
1. `assembly.html` and `assembly.pdf` in `docs/bringup/kit/`, Turkish, A4, no external resources.
2. Every stage has an overview figure, a zoom, numbered steps that match the numbers in the
   figure, and a check.
3. The figures and steps come from one generator whose GPIOs are checked against
   `components/stark_board/board_devkitc1_kit.c`; `scripts/check.sh` fails if the committed HTML
   differs from the generator's output.

**Deps.** STARK-1604.

**As built (2026-12-14).** `scripts/gen_kit_assembly.py` draws both boards, the parts and every
wire from one element list; each element carries its stage and its step text, so the badges in
the figures and the numbered steps cannot drift apart. The 400-point board holds only the ESP32,
J1 on the near side, pin N in column N, leaving one free hole beside every pin if the headers are
0.9 in apart; stage 2 gives the female-male fallback if they are not. The 830-point board carries
the rails, bridged at the middle and with the two GND rails joined, the six buttons straddling the
channel, the LED, buzzer and IR circuits, and a three-strip SPI2 junction that the SD module and
the RC522 share. The display, SD and RC522 lie on the table on female-male wires. There are 12
stages and 68 numbered steps. `scripts/render_kit_pdf.sh` now renders both guides. The guide is
UNVERIFIED on hardware, like the rest of the kit.

## STARK-1607 — compact kit: the display on the board, the buttons as a D-pad

**Goal.** At the owner's request, the core device (ESP32, display, buttons) becomes compact. The
display plugs into the 830-point board and lies on it instead of on the table, and the buttons
form a game-pad: a D-pad on the left, with OK and BACK beside it. SD and RC522 stay off the board
and become optional stages. The pin map is unchanged.

**AC.**
1. `assembly.html`/`.pdf` show the display on the board and the D-pad. The figures and the
   steps still come from `scripts/gen_kit_assembly.py`, and `kit-assembly-reproducible` stays
   green.
2. The display's VCC cannot come from 5V. It goes to the 3V3 rail next to its header; the 5V
   rail is under the module, on the far edge.
3. Buttons placed inside one half (UP, DOWN) carry the continuity rule: the pair of legs that
   beeps unpressed goes in one column.

**Deps.** STARK-1606.

**As built (2026-12-14).**
* **Display.** The GMT130 is about 27.5 × 39 mm. Its header is in f57…f63, just behind the
  channel, and the module lies face up over the channel and the lower half, overhanging the front
  edge by under 1 cm. It cannot sit wholly on the board: the holes it covers are unusable, so the
  header's strips must keep their free holes (g–j) outside the module, which puts the header
  mid-board. GND and VCC take short jumpers from j57 and j58 to the top GND and 3V3 rails. The
  signals land in i59…i63.
* **Moved parts.** The SPI2 junction moved to columns 44/46/48 and the IR receiver to f50…f52;
  columns 54–63 of the lower half stay empty under the display.
* **Buttons.** LEFT, RIGHT, OK and BACK straddle the channel (columns 2, 8, 13, 17). UP and DOWN
  sit in the upper and lower halves at column 5. DOWN's wire goes round the board's left end so
  that it does not lie over the buttons.
* **Cables.** SD and RC522 are marked optional; stage 8 ends with the core device ready. The
  guide counts its cables from the element list.
* **Status.** The guide is UNVERIFIED on hardware.

## STARK-1608 — kit route B: the core device on one board

**Goal.** At the owner's request, a second assembly route next to route A
(`assembly.pdf`). ESP32, display and six buttons all go on the 830-point board, so the core
device is built and carried on one board. The optional parts move to the 400-point board behind
it. The pin map and the firmware are the same as route A.

**AC.**
1. `assembly-b.html`/`.pdf` exist and are generated by `scripts/gen_kit_assembly_b.py` from one
   element list. The generator reuses route A's primitives and pin check, and
   `kit-assembly-reproducible` covers both guides.
2. Stages 1–6 build the core device on the big board alone, and the guide says it is complete
   after stage 6. Stages 7–12 (LED, buzzer, SD, RC522, IR receiver, IR transmitter) are marked
   optional.
3. No 5V reaches the big board. The display and the RC522 take 3V3 from its top rail; 5V exists
   only on the small board's bottom rail, for SD and the IR LED branch.
4. Route A's guide points to route B, and route A's output is otherwise unchanged.

**Deps.** STARK-1607.

**As built (2026-12-14).**
* **ESP32.** It sits turned round at the right end of the big board: USB ports on the left,
  antenna on the right, pin N in column 64 − N. J1 is in row i, with its free holes at the back
  (j). J3 is in row b, with its free holes at the front (a). Power takes three short jumpers:
  j63 → 3V3 rail, j42 → top GND, a63 → bottom GND. The USB cable leaves through the gap between
  the display and the ESP32 and turns back.
* **Core parts.** The D-pad, OK and BACK sit in columns 1–16, and the display header in
  f20…f26. Signal wires come off the back row and arc over the top rails. Only GPIO21 (BLK)
  starts at the front; its wire goes round through the gap to h26.
* **Optional parts.** The small board stands behind, right edges aligned, so small column s is
  behind big column s + 33. It carries the IR receiver, IR transmitter, SPI junction
  (15/17/19), LED and buzzer. Its GND comes from the big board's top GND rail and its 5V from
  J1-21. SD lies on the table on the left and RC522 on the right.
* **Status.** UNVERIFIED on hardware, like route A. It also relies on the 0.9 in header
  spacing; if the headers are wider, route B is not possible and route A's fallback applies.

## STARK-1609 — kit guides: the owner's rail order, no rail bridges

**Goal.** Match both assembly guides to the owner's 830-point board, as measured on
2026-12-15. On the j side the + rail sits inside, next to row j, and the − rail outside, at the
edge. All rails run end to end, so the stage-1 bridge jumpers are not needed.

**AC.**
1. In `assembly.pdf` and `assembly-b.pdf` the big board's top rail pair is drawn + inside,
   − outside. The a-side pair and the small board are unchanged.
2. Stage 1 of both guides places no bridge jumpers. Route A keeps its one long GND jumper
   (top − ↔ bottom −); route B's stage 1 has no wiring at all.
3. Step texts that name a top rail match the new order: wires to the top − rail say they cross
   the + rail.
4. Stage 1's troubleshooting still covers a board whose rails are split: bridge 30 ↔ 34.

**Deps.** STARK-1608.

**As built (2026-12-15).** `Board` takes `swap_top`; only the two guides' big boards and the
breadboard explainer use it. The column numbers moved 2 units down so the inner + rail's line
no longer runs through them. Wiring, pin map and firmware are unchanged. Hardware
verification: UNVERIFIED.

## STARK-1610 — kit route B for the owner's wide ESP32 board

**Goal.** The owner's ESP32-S3 board is wider than route B assumed: its headers are 1.0 inch
apart, so on one breadboard only one side keeps a free hole. Redraw route B for that board so the
core device still builds on the 830-point board alone, and name ESP32 pins by their printed
labels; the owner's board does not print J1 or J3.

**AC.**
1. In `assembly-b.pdf` the ESP32's J1 sits in row i with its free holes in j42…j63. J3 sits in
   row a, and no step wires anything to J3.
2. The core device (stages 1–6) needs no J3 pin. The bottom − rail is fed by a long jumper from
   the top − rail, and the display's BLK goes to the 3V3 rail.
3. RC522 and IR, whose GPIOs are all on J3, are removed from route B. The guide says why, and
   ADR-0046 records the decision.
4. Step texts name each ESP32 pin by the label printed next to it; "J1" and "J3" do not appear
   in the steps. Stage 2 says how to tell the two rows apart by their labels.
5. Route A's cover says to use route B on a wide board.

**Deps.** STARK-1609.

**As built (2026-12-15).** Route B now has nine stages: 1–6 core, then 7–9 LED, buzzer and SD,
all optional. `esp_hole()` rejects J3. The ESP32 drawing labels its rows "arka sıra" and "ön
sıra". The firmware and pin map are unchanged. GPIO21 still drives BLK in the firmware but
reaches nothing on this build. Hardware verification: UNVERIFIED.

## STARK-1611 — kit route B as the owner built it: NFC and IR back, one board

**Goal.** The owner's photos show their route B build. The ESP32 stands on its header spacers, the
display is in i19…i25, the buzzer is an active type, and solid wire is on hand. Redraw route B to
match that build, bring NFC and IR back by wires laid under the ESP32, and drop the small board.

**AC.**
1. A new stage before the ESP32 lays four solid wires under it, in rows e, d, c and b. They run
   from GPIO41, 40, 48 and 47 out to columns 38, 37, 36 and 35. No two wires share a row or cross.
2. The display is drawn at i19…i25 with its wires in j19…j25. OK and BACK sit in the left
   corners (legs moved to i/g and d/b by STARK-1612).
3. The LED, the active buzzer (no resistor), the SPI2 junction and a 100 Ω direct-drive IR LED
   fit in columns 31–38 of the 830-point board. SD, RC522 and the IR receiver module are wired
   from the table. No step uses the small board.
4. wiring.pdf gains §4.10 with the route B differences: under-board wires, active buzzer, and
   transistorless IR LED. ADR-0047 records the decision.
5. The firmware and pin map do not change. `scripts/check.sh` passes.

**Deps.** STARK-1610.

**As built (2026-12-15).** Route B has 13 stages: 1–7 core (stage 2, the under-board wires, is
optional but must come before the ESP32), then 8–13 LED, buzzer, SD, RC522, IR receiver and IR
LED. Hardware verification: UNVERIFIED.

## STARK-1612 — kit route B: no wire under a button body

**Goal.** The owner found that route B's OK button (legs j1/j3/g1/g3) covers j2, where LEFT's
wire lands. OK's own wires (i1, i3) and BACK's (c1, c3) were under the bodies too. Keep OK and BACK in
the corners but move their legs one row in, so every wire lands in an open hole. Then check the
whole guide for the same fault.

**AC.**
1. OK's legs are in i1, i3, g1 and g3, with its wires in j1 and j3. BACK's legs are in d1, d3,
   b1 and b3, with its wires in a1 and a3. LEFT's wire stays in j2.
2. A check in the generator fails the build if any wire or part leg lands in a hole that a
   button, the buzzer or the display covers.
3. Stage 6 tells the builder to use only the holes the steps name.
4. `scripts/check.sh` passes.

**Deps.** STARK-1611.

## STARK-1700 — open the cyberdeck milestone (ADR-0048)

**Goal.** Record the direction, the scope guardrail and the Faz 0 task breakdown before any code.

**AC.**
1. ADR-0048 names the four-phase track, marks Faz 0 as presentation-only (no transmit/connect path),
   and defers Faz 1–3 each to its own ADR, keeping SECURITY_SCOPE §3 non-features out of all of them.
2. ROADMAP carries the cyberdeck milestone with Faz 0 active and Faz 1–3 planned; TASKS lists
   STARK-1701 … STARK-1703.
3. Documentation only — no component changes. `scripts/check.sh` passes.

## STARK-1701 — launcher taxonomy: tools first, a Developer group

**Goal.** The launcher opens on the real tools, with the test and example apps collected under one
`Developer` category that sorts last.

**AC.**
1. Radio, Lab and the Device/USB tool apps sort to the top of the launcher; About, Hello and the
   display/input/buzzer/app test apps carry `.category = "Developer"` and sort last. Achieved
   through each app's `.category` and the registry order, with at most an explicit category-order
   list — no change to the launcher engine's grouping contract (stark_app.h).
2. Every app still appears exactly once; no app is dropped or duplicated; capability gating
   (STARK-0502) is unchanged.
3. A host test asserts the category order the launcher builds (`Developer` last) and that the count
   of listed apps is unchanged.
4. `idf.py build` clean, zero warnings; `scripts/check.sh` passes.

**Deps.** STARK-1700.

## STARK-1702 — home identity: status bar fields and a boot splash

**Goal.** A cyberdeck identity surface: the status bar shows the device's live state and boot shows
an identity splash — honest about Faz 0 (no network IP yet).

**AC.**
1. The status bar (`ui_statusbar.c`) shows, besides the title and the existing storage icon, the
   power source, an SD indicator and a clock, plus a radio indicator that reads survey/off state —
   never an IP or a link that Faz 0 cannot provide.
2. A boot identity splash shows the product name and firmware version (`stark_version`), then the
   launcher.
3. Host render tests at 240×240 and 320 px: every field fits the 16 px bar, nothing drawn outside
   the surface, no value cut (STARK-1602 rule).
4. `idf.py build` clean, zero warnings; `scripts/check.sh` passes.

**Deps.** STARK-1701.

## STARK-1703 — cyberdeck theme

**Goal.** A deliberate cyberdeck look through the existing theme tokens, not hard-coded colours.

**AC.**
1. The palette, the title style and the monospace choice come from `STARK_THEME_*` tokens; no app or
   screen hard-codes a colour or a literal 240/320 (STARK-0103 holds).
2. The theme applies to the launcher, the status bar, the splash and the dialog; a host render test
   captures them at 240×240 and 320 px.
3. `idf.py build` clean, zero warnings; `scripts/check.sh` passes.

**Deps.** STARK-1702.

## Task hygiene rules for the implementing agent

1. **One task per branch, one branch per PR.** The PR description names the task ID and
   copies its acceptance criteria as a checklist.
2. **Do not invent scope.** If a task seems to need something a later task owns, stop
   and say so; the plan gets amended rather than exceeded.
3. **Do not leave TODOs for planned work** — planned work lives in this file, not in
   comments. `TODO` in code is grounds for rejection; `NOTE:` explaining a non-obvious
   decision is welcome.
4. **Update the docs in the same change.** If the pin map moves, HARDWARE.md and
   `diagram.json` move with it, in that commit.
5. **If a decision is required that this plan does not answer,** write it up as a new
   ADR in DECISIONS.md and flag it in the PR instead of deciding silently.
6. **Never commit secrets, tokens, or capture files containing real identifiers.**
