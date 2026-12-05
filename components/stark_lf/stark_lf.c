/*
 * stark_lf.c — binds lf_mod (the owner decision) to stark_module and stark_lf_transport
 * (stark_lf.h, STARK-1104). Target and emulator; the decision itself is host-tested.
 */
#include "stark_lf.h"

#include "lf_mod.h"
#include "stark_lf_transport.h"
#include "stark_log.h"
#include "stark_module.h"

static lf_mod_t s_mod;
static bool s_inited;

static size_t io_list(void *ctx, stark_module_entry_t *out, size_t max)
{
    (void)ctx;
    return stark_module_list(out, max);
}

static stark_err_t io_claim(void *ctx, uint8_t slot, stark_module_lease_t *out)
{
    (void)ctx;
    return stark_module_claim(slot, STARK_CAP_MOD_SPI | STARK_CAP_MOD_IRQ, "lf", out);
}

static void io_release(void *ctx, const stark_module_lease_t *lease)
{
    (void)ctx;
    stark_module_release(lease);
}

static bool io_lease_valid(void *ctx, const stark_module_lease_t *lease)
{
    (void)ctx;
    return stark_module_lease_valid(lease);
}

static stark_err_t io_open(void *ctx, const stark_module_lease_t *lease)
{
    (void)ctx;
    return stark_lf_transport_open(lease);
}

static void io_close(void *ctx)
{
    (void)ctx;
    stark_lf_transport_close();
}

static bool io_line_idle_high(void *ctx)
{
    (void)ctx;
    return stark_lf_transport_line_idle_high();
}

static void io_confirm(void *ctx, uint32_t caps, bool present)
{
    (void)ctx;
    stark_module_confirm(caps, present);
}

static void io_log(void *ctx, lf_mod_log_t what, unsigned a, unsigned b)
{
    (void)ctx;
    switch (what) {
        case LF_MOD_LOG_READY:
            STARK_LOGI("lf", "module ready slot %u 1-wire %s", a, b != 0u ? "idle" : "held low");
            break;
        case LF_MOD_LOG_LOST:
            STARK_LOGI("lf", "module lost slot %u", a);
            break;
        case LF_MOD_LOG_FAIL:
            STARK_LOGI("lf", "module not usable slot %u: %s", a, stark_err_str((stark_err_t)b));
            break;
        default:
            break;
    }
}

static const lf_mod_io_t k_io = {
    io_list,  io_claim,          io_release, io_lease_valid, io_open,
    io_close, io_line_idle_high, io_confirm, io_log,         NULL,
};

void stark_lf_refresh(void)
{
    if (!s_inited) {
        lf_mod_init(&s_mod, &k_io);
        s_inited = true;
    }
    (void)lf_mod_refresh(&s_mod);
}

bool stark_lf_present(void)
{
    return s_inited && lf_mod_held(&s_mod);
}
