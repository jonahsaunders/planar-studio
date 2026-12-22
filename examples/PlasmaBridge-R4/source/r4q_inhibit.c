/* Non-actuating, freestanding monitor for isolated replay. No peripheral or drive API.
 * Each frame is a fixed array of 32-bit words. See r4q_control.py for test vectors.
 * Thresholds describe a synthetic, unpowered fixture and grant no safety credit.
 */
#include <stdint.h>
#include <stddef.h>
#include <limits.h>

enum { LATCHED=0, ACKNOWLEDGED=1, INHIBITED=2 };
enum { BAD_FRAME=1u, TIME=2u, SOURCE=4u, DIAGNOSTICS=8u, OUTPUT=16u,
       OPERATOR=32u, ENERGY=64u, DISAGREE=128u, WATCHDOG=256u, STATE=512u };
enum { TICK=0, TIME_US, A_SEQ, B_SEQ, A_TIME, B_TIME, A_ID, B_ID, FLAGS,
       COMMAND, TEST_N, ARM, RESET, A_OUT, A_STORE, A_LAND, A_REMOTE, A_MA,
       B_OUT, B_STORE, B_LAND, B_REMOTE, B_MA, WORDS };
typedef struct {
    uint32_t state, quiet, first_fault, current_fault, seen, invalid_epoch;
    uint32_t last[6];
} monitor;

static void fault(monitor *m, uint32_t bits) {
    m->state=LATCHED;
    m->quiet=0;
    m->current_fault=bits;
    if (bits & (TIME|WATCHDOG|SOURCE|STATE)) m->invalid_epoch=1;
    if (!m->first_fault) m->first_fault=bits;
}

void init_monitor(monitor *m) {
    if (m) *m=(monitor){0};
}

/* Call from a separate replay clock. No frame arriving is itself a fault. */
uint32_t check_silence(monitor *m, uint32_t now) {
    if (!m) return LATCHED;
    if (!m->seen || now<m->last[TIME_US] || now-m->last[TIME_US]>100u)
        fault(m,WATCHDOG);
    return m->state;
}

uint32_t observe_frame(monitor *m, const int32_t *word, size_t size) {
    if (!m) return LATCHED;
    /* Do not rebase a failed time source with a delayed packet or a reset. */
    if (m->invalid_epoch) {
        fault(m,STATE);
        return LATCHED;
    }
    if (!word || size!=WORDS) {
        fault(m,BAD_FRAME);
        return LATCHED;
    }
    uint32_t err=0, stamp[6];
    if (m->state>INHIBITED || m->quiet>2u || m->seen>1u) err|=STATE;
    for (unsigned k=0;k<6;++k) {
        stamp[k]=(uint32_t)word[k];
        if (word[k]<0 || (m->seen && stamp[k]<=m->last[k])) err|=TIME;
    }
    if (m->seen && (stamp[TIME_US]-m->last[TIME_US]>100u ||
        stamp[TICK]-m->last[TICK]!=1u || stamp[A_SEQ]-m->last[A_SEQ]!=1u ||
        stamp[B_SEQ]-m->last[B_SEQ]!=1u)) err|=TIME;
    if (stamp[TIME_US]-stamp[A_TIME]>50u || stamp[TIME_US]-stamp[B_TIME]>50u) err|=TIME;
    if (word[A_ID]!=1 || word[B_ID]!=2) err|=SOURCE;
    /* Require every defined diagnostic and reject unknown high bits. */
    if (word[FLAGS]!=INT32_C(0x1fffffff)) err|=DIAGNOSTICS;
    if (word[COMMAND]!=0 || word[TEST_N]!=1) err|=OUTPUT;
    if (word[ARM]!=0 || (word[RESET]!=0 && word[RESET]!=1)) err|=OPERATOR;
    for (unsigned k=0;k<5;++k) {
        int64_t a=word[A_OUT+k], b=word[B_OUT+k];
        int64_t limit=k==4?10:100;
        if (a>limit || a< -limit || b>limit || b< -limit) err|=ENERGY;
        if (a-b>limit/2 || b-a>limit/2) err|=DISAGREE;
    }
    /* A stale or malformed clock cannot update the trusted frontier. */
    if (!(err & (TIME|SOURCE|STATE))) {
        for (unsigned k=0;k<6;++k) m->last[k]=stamp[k];
        m->seen=1;
    }
    if (err) {
        fault(m,err);
        return LATCHED;
    }
    m->current_fault=0;
    if (word[RESET]) {
        if (m->state==LATCHED && m->quiet==2) m->state=ACKNOWLEDGED;
        else if (m->state==INHIBITED) m->state=LATCHED;
        m->quiet=0;
    } else {
        if (m->state==ACKNOWLEDGED) m->state=INHIBITED;
        if (m->quiet<2u) ++m->quiet;
    }
    return m->state;
}
