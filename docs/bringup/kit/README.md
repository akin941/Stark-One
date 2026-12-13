# Breadboard kit build guide (ADR-0045)

The owner's build guide for the "kit" board profile (`STARK_BOARD_DEVKITC1_KIT`): an
ESP32-S3-DevKitC-1 N16R8 on a breadboard with a GMT130 ST7789 240×240 display, an RC522,
an HW-203 SD module, IR receiver and BC337 IR driver, six buttons, buzzer and LED.
`wiring.html` is the source (Turkish, self-contained, print-ready A4); `wiring.pdf` is
rendered from it with `scripts/render_kit_pdf.sh` (headless Google Chrome; set `CHROME`
to override its path). Edit the HTML, re-run the script, commit both together.
**Nothing in this guide has been verified on hardware yet**: the kit image is build-verified
only, and the owner's first build is its first bring-up.
