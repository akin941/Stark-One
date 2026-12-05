/*
 * stark_lf.h — the LF lab module's service (TASKS.md STARK-1104…1106, ADR-0034, ADR-0035): the one
 * owner of the module's lease, for both the 125 kHz reader and the 1-Wire bus. STARK-1104 gives it
 * the module's presence; the read and bus sessions come with STARK-1105.
 */
#pragma once

#include <stdbool.h>
#include "stark_err.h"

/* After a module change (called by the composition root on STARK_SYS_MODULE, on the UI task):
 * claims a present LF module, opens its transport and confirms LF125 / ONEWIRE, or lets a
 * departed one go. Synchronous; allocates nothing and starts no task. */
void stark_lf_refresh(void);

/* True while the module is held. */
bool stark_lf_present(void);
