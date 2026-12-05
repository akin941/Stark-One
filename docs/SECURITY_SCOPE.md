# USE POLICY & FEATURE SCOPE

This document is **binding on design**, not a disclaimer. It is referenced by
[ADR-0013](../DECISIONS.md) and by every radio-related milestone in
[ROADMAP.md](../ROADMAP.md). Feature requests are evaluated against it before they
become tasks.

---

## 1. Intended use

STARK ONE is built for use on:

* electronic devices we own,
* our own RF / NFC / IR test hardware,
* laboratory and bench environments,
* CTF and educational systems,
* systems we have explicit, documented authorisation to test.

## 2. In scope — legitimate embedded & security engineering

These are designed properly, thoroughly, and to a professional standard:

| Capability | Notes |
| --- | --- |
| GPIO read/write/pulse/PWM, frequency & duty measurement | Bench debugging |
| I²C scanning, register read/write, device identification | Bench debugging |
| SPI transaction probing | Bench debugging. Only on a module slot whose module declares SPI and no function (a "SPI breakout"): a slot owned by a driver, the Sub-GHz radio included, is refused at the request, again at the send and again by the transport, so a raw transfer can never set a radio's power table or strobe its transmitter around the transmit policy; one confirmed transaction of 1 to 32 bytes at a time, never repeated, streamed or looped, the lease claimed and released inside it, and only the slot's own chip select ever asserted (the panel and the card on the shared bus are out of reach) (ADR-0023 §6) |
| UART bridging, monitoring, auto-baud detection | Bench debugging. Our own lines only: the "bridge" is a loopback test on the two lab pins (no USB bridge to a host before V2), the monitor drives nothing, a send is one confirmed press (1 to 32 bytes, never repeated), and what is received goes only to the user's own card (`logs/uart_NNNN.log`, 1 MiB at most) and never to the console log (ADR-0023 §7) |
| Logic-level timing capture and analysis | Protocol work |
| IR receive, decode, and replay **of our own devices** | Remote/appliance development |
| NFC tag reading, technology identification, NDEF read/write **on tags we own** | Tag development |
| Sub-GHz spectrum observation, RSSI, raw capture, bitstream framing analysis | RF development |
| Replay of **our own** recorded signals to **our own** receivers | Test-rig validation |
| Protocol dissection and documentation of open/published protocols | Research |
| Self-test, diagnostics, measurement, logging, export | Product quality. The self-test reads and probes our own hardware and writes nothing the user did not ask for: one transient RAM block, the flash read-only, address-only I²C probes of the module ID EEPROM addresses (never a write), one 4 kB temporary file on the card that is deleted again and, on request, a report to the card (`logs/report_NNNN.txt`, 16 kB at most, control characters stripped, no setting value, file content or credential in it). What only the operator can judge is `attested` or `fail`, never `pass`; nothing is sent anywhere (ADR-0023 §8) |
| Wi-Fi / BLE observation, scanning, RSSI/channel survey, packet & frame dissection (receive-first) | Wireless analysis (ADR-0025). Receive and analyse only: no frame injection of any kind. Logging goes to the user's own card, never the console, and captures never store another network's credential material: a save is one confirmed press writing `logs/wifi_NNNN.txt` with aggregate and header fields only (channel counts and RSSI, BSSIDs, frame type/sequence summaries, BLE addresses and advertised names) — no frame body, SSID or key material; the console carries counts and header numbers, never a BSSID, address or name (STARK-1008, docs/wifi-format.md). Receive-only is a CI gate: `scripts/check_radio_rx.py` fails on any transmit, inject, advertise, connect or station/AP-mode call (STARK-1009) |
| 125 kHz RFID read & identification, 1-Wire / iButton read — **of tags and devices we own** | Credential-technology development (ADR-0025). Read and identify only; no key recovery, no cloning or emulation of identifiers we do not own. Read-only by construction (ADR-0034 §4): no emulate, tag-write or 1-Wire memory-write function exists, and only read and convert commands reach a bus; `scripts/check_lf_ro.py` fails CI if that changes (STARK-1107). A read is shown on the screen and saved, on a confirmed press, to `logs/lf_NNNN.txt` on the user's own card; the console carries the tag kind and counts, never an ID or a ROM code (STARK-1106, docs/lf-format.md) |
| USB-HID scripted output ("BadUSB") on **a host we own and consent to** | Automation/testing (ADR-0025, ADR-0036). A deliberate, confirmed action on our own machine; not covert, not an access-control bypass. The user's own `stark-hid v1` scripts from `/stark/scripts` on the card, under the fixed limits of §4.8. The keyboard is armed only in the HID Keyboard app, and one confirmation names the script, its counts, the time and the layout. It is visible while it types, and any key aborts with the keys released. A record of what ran (not what was typed) goes to the user's card (`docs/hid-format.md`); the console carries counts and hashes only (STARK-1206) |

Receive, analyse, measure and document: these are the core of the product and are not
limited.

## 3. Out of scope — not designed, not implemented, not stubbed

The following are excluded by policy. They are not deprioritised features; they are
non-features. A pull request implementing one is rejected regardless of quality.

* Defeating or circumventing access control of any kind (doors, gates, vehicles,
  alarms, safes, locks, turnstiles).
* Recovering, cracking, or brute-forcing keys of credentials we do not own —
  including Mifare Classic key-recovery attacks (nested, darkside, hardnested),
  default-key sweeps against third-party tags, and equivalent techniques on any
  other credential technology.
* Cloning, emulating, or spoofing identifiers belonging to another person or
  organisation (card UIDs, tag contents, remote identities, RFID badges).
* Rolling-code attacks, code-grabbing, or "jam and replay" against garage doors,
  vehicles, or any access system.
* Jamming, deauthentication, flooding, or any denial-of-service transmission.
* Beacon/SSID flooding or spam, "evil portal"/captive-portal credential capture, and any
  Wi-Fi/BLE frame **injection** — the offensive half of comparable tools is out of scope (ADR-0025).
* Brute-force or dictionary transmission of codes toward a receiver we do not own.
* Bundled databases of third-party codes, keys, or credentials.
* Covert operation, detection evasion, or anti-forensic features.
* Any capability whose primary purpose is unauthorised access.

## 4. Guardrails that follow from this policy

These are engineering requirements, tracked as acceptance criteria in the relevant
tasks:

1. **Receive-first.** Every radio app defaults to receive-only. Transmit is a separate,
   deliberate action.
2. **Explicit confirmation for transmit.** A modal confirmation naming the frequency,
   duration and payload precedes any RF transmission.
3. **Rate and duty limiting.** Sub-GHz transmission respects a firmware duty-cycle cap
   and a power cap, consistent with the SRD band rules in
   [HARDWARE.md §7](../HARDWARE.md). The limiter is not user-adjustable past the legal
   envelope. V0.6's values are fixed constants (ADR-0022 §6), not settings: tune 433.05–434.79 MHz,
   `PATABLE` 0x60, at most 2048 symbols and 2 s per transmission, at most 360 s in any rolling
   3600 s and an off-time of 9× each transmission, one transmission per confirmation, only from a
   saved raw capture. They live in `subghz_txpolicy.c` and are enforced on the request, on the
   transmit path and on the chip itself (STARK-0605); a boot starts with the longest off-time
   running, so a reboot is not a way round them.
4. **No unattended transmission loops.** No "repeat forever", no sweep-transmit, no
   scheduled emission.
5. **Transmission is logged.** What was sent, when, at what frequency — visible to the
   user and written to the log. Every Sub-GHz refusal is logged with its reason
   (`subghz: tx refused: offtime`).
6. **Pin safety.** Lab GPIO tooling refuses reserved pins and confirms before driving
   an output. V0.7's values are fixed constants (ADR-0023 §3), not settings: only the lab
   pins and an empty slot's pins are offered (HARDWARE §2.4); every drive needs an arm after
   a confirmation, uses the weakest drive strength, is read back for contention, and ends in
   hi-Z; a pin is withdrawn the moment a module or driver takes its slot. The I²C tool never
   writes the module ID EEPROMs (nor reads one with a 16-bit register, which would), never
   touches the PN532 while the NFC driver owns it, writes only after a confirmation each time,
   and never loops; the SPI probe works only on a slot whose module declares no function (it is
   refused on a Sub-GHz module, so it cannot bypass guardrail 3), one confirmed transaction
   at a time. Bench tools never bypass another owner's policy.
7. **Test vectors come from our own hardware** and are documented as such.
8. **USB-HID output (ADR-0036).** The keyboard is armed only from its app, never at boot or on a
   plug, and a host's enumeration never starts typing. The limits are fixed constants, not
   settings:
   * the user's own scripts from the card (`/stark/scripts`), `stark-hid v1`, with none bundled or
     fetched;
   * at most 4 096 bytes, 256 lines and 2 048 keystrokes;
   * a `DELAY` of 10 s at most, and 120 s for the whole run;
   * one report every 10 ms at most;
   * one run per confirmation, which names the script, its counts, the duration and the layout.

   While a run types, the screen and the status LED show it. Any key, an unplug or a suspend
   aborts it, and the abort sends a keys-up report. The device carries honest descriptors
   (Espressif's VID, "STARK ONE") and has one keyboard interface: no storage, serial, mouse or
   vendor channel. The console and the card record log counts, hashes and the outcome, never the
   typed text.

## 5. Legal note

Radio transmission is regulated. In Turkey and the EU the 433.05–434.79 MHz SRD band
carries ERP and duty-cycle limits; other bands may require licensing. Compliance is the
operator's responsibility, and the firmware's limiters exist to make compliance the
default rather than an afterthought. Using this device against systems you do not own
or are not authorised to test is illegal in most jurisdictions and is outside the
purpose of this project.

## 6. Applying this policy

When a proposed feature is ambiguous, the test is: **what is the feature's primary
purpose, and what does it do that receiving and analysing cannot?** A capture-and-
analyse view of an unknown protocol is engineering. A one-button "open it" is not.
If the answer is unclear, the feature waits and the question goes into DECISIONS.md.
