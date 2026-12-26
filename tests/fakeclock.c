/* Test-only clock shim: LD_PRELOAD it into the app server to run the suite at a chosen time of day.
   The offset (seconds, may change while the server runs) is read from the file named in FAKE_OFFSET_FILE. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/time.h>
#include <time.h>

static double offset_now(void) {
    const char *f = getenv("FAKE_OFFSET_FILE");
    double o = 0;
    if (f) {
        FILE *fp = fopen(f, "r");
        if (fp) { if (fscanf(fp, "%lf", &o) != 1) o = 0; fclose(fp); }
    }
    return o;
}

int clock_gettime(clockid_t c, struct timespec *ts) {
    static int (*real)(clockid_t, struct timespec *) = 0;
    if (!real) real = dlsym(RTLD_NEXT, "clock_gettime");
    int r = real(c, ts);
    if (r == 0 && (c == CLOCK_REALTIME || c == CLOCK_REALTIME_COARSE)) {
        double o = offset_now();
        long s = (long)o;
        long ns = (long)((o - s) * 1e9);
        ts->tv_sec += s; ts->tv_nsec += ns;
        if (ts->tv_nsec >= 1000000000L) { ts->tv_sec++; ts->tv_nsec -= 1000000000L; }
        if (ts->tv_nsec < 0) { ts->tv_sec--; ts->tv_nsec += 1000000000L; }
    }
    return r;
}

int gettimeofday(struct timeval *tv, void *tz) {
    struct timespec ts;
    if (clock_gettime(CLOCK_REALTIME, &ts)) return -1;
    if (tv) { tv->tv_sec = ts.tv_sec; tv->tv_usec = ts.tv_nsec / 1000; }
    return 0;
}

time_t time(time_t *t) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    if (t) *t = ts.tv_sec;
    return ts.tv_sec;
}
