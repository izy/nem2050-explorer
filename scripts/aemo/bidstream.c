/* bidstream: one pass over AEMO's per-interval bid revisions (BIDPEROFFER, or BIDOFFERPERIOD from August 2024).

   AEMO's monthly archive files these revisions sorted by unit, bid type, trading day, offer time and period,
   one row per period of every revision, which makes them hundreds of gigabytes as text. This reads the
   decompressed CSV on standard input once and writes two much smaller files:

   - rows: the rows of the revisions listed in the wanted file (each with the periods it is wanted for),
     that is, the bids in force for some interval plus each unit's latest bid; written as a plain CSV with
     the table's own columns.
   - versions: one line per revision: its unit, bid type, direction, trading day and offer time, how many
     periods it has, and how it changed the availability (MAXAVAIL and the ten bands) from the unit's
     revision before it for the same trading day: periods changed, the first and last of them, the largest
     change in MAXAVAIL (signed, MW) and the mean change over the changed periods.

   Usage: bidstream TABLE WANTED ROWS_OUT VERSIONS_OUT < table.csv
   WANTED lines: KEY<TAB>DAY<TAB>OFFER<TAB>MASK, where KEY is DUID|BIDTYPE|DIRECTION (GEN where the table has
   no DIRECTION or leaves it empty), DAY and OFFER are AEMO's text as in the file without quotes, and MASK is
   '*' (every period) or five comma-separated 64-bit words, bit p-1 for period p.
   TABLE may name several tables, comma-separated (from March 2021 AEMO files BIDOFFERPERIOD, in a newer layout
   with TRADINGDATE and OFFERDATETIME, under the BIDPEROFFER name). Prints a JSON summary to standard output;
   max_period is the highest period seen (48: half-hours; 288: five-minute periods);
   order_breaks counts revisions out of AEMO's usual order, which make the summaries untrustworthy (the kept rows
   don't depend on the order). */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAXF 96
#define MAXP 288
#define MAXLINE (1 << 16)

static uint64_t fnv(const char *s, size_t n, uint64_t h) {
    for (size_t i = 0; i < n; i++) { h ^= (unsigned char)s[i]; h *= 1099511628211ULL; }
    return h;
}

/* ---- wanted set: open addressing on a 64-bit hash of KEY\tDAY\tOFFER, with the text kept to confirm ---- */
typedef struct { uint64_t h; char *id; uint8_t all; uint64_t mask[(MAXP + 63) / 64]; } Want;
static Want *wt; static size_t wcap, wn;

static void want_put(const char *id, size_t n, const char *mask) {
    if ((wn + 1) * 2 > wcap) {
        size_t oc = wcap; Want *old = wt;
        wcap = wcap ? wcap * 2 : 1 << 16; wt = calloc(wcap, sizeof(Want));
        if (!wt) { fprintf(stderr, "out of memory\n"); exit(1); }
        for (size_t i = 0; i < oc; i++) if (old[i].id) {
            size_t j = old[i].h & (wcap - 1);
            while (wt[j].id) j = (j + 1) & (wcap - 1);
            wt[j] = old[i];
        }
        free(old);
    }
    uint64_t h = fnv(id, n, 1469598103934665603ULL);
    size_t j = h & (wcap - 1);
    while (wt[j].id && !(wt[j].h == h && strlen(wt[j].id) == n && !memcmp(wt[j].id, id, n))) j = (j + 1) & (wcap - 1);
    if (!wt[j].id) { wt[j].h = h; wt[j].id = strndup(id, n); wn++; }
    if (mask[0] == '*') { wt[j].all = 1; return; }
    const char *s = mask;
    for (int w = 0; w < (MAXP + 63) / 64 && *s; w++) {
        char *end; wt[j].mask[w] |= strtoull(s, &end, 10);
        s = *end == ',' ? end + 1 : end;
    }
}

static Want *want_get(const char *id, size_t n) {
    if (!wcap) return NULL;
    uint64_t h = fnv(id, n, 1469598103934665603ULL);
    size_t j = h & (wcap - 1);
    while (wt[j].id) {
        if (wt[j].h == h && strlen(wt[j].id) == n && !memcmp(wt[j].id, id, n)) return &wt[j];
        j = (j + 1) & (wcap - 1);
    }
    return NULL;
}

/* ---- key-days already read: a unit's trading day must come in one run, its revisions in offer order ---- */
typedef struct { uint64_t h; char *id; } Seen;
static Seen *st; static size_t scap, sn;

static int seen_add(const char *id, size_t n) {  /* 1 if it was already there */
    if ((sn + 1) * 2 > scap) {
        size_t oc = scap; Seen *old = st;
        scap = scap ? scap * 2 : 1 << 14; st = calloc(scap, sizeof(Seen));
        if (!st) { fprintf(stderr, "out of memory\n"); exit(1); }
        for (size_t i = 0; i < oc; i++) if (old[i].id) {
            size_t j = old[i].h & (scap - 1);
            while (st[j].id) j = (j + 1) & (scap - 1);
            st[j] = old[i];
        }
        free(old);
    }
    uint64_t h = fnv(id, n, 1469598103934665603ULL);
    size_t j = h & (scap - 1);
    while (st[j].id) {
        if (st[j].h == h && strlen(st[j].id) == n && !memcmp(st[j].id, id, n)) return 1;
        j = (j + 1) & (scap - 1);
    }
    st[j].h = h; st[j].id = strndup(id, n); sn++;
    return 0;
}

/* ---- CSV fields of one line (AEMO quotes text fields; a quoted field may hold commas) ---- */
static char *fs[MAXF]; static size_t fl[MAXF]; static int nf;

static void split_line(char *s, size_t n) {  /* records pointers; never writes to s */
    nf = 0; size_t i = 0;
    while (i <= n && nf < MAXF) {
        if (i < n && s[i] == '"') {
            size_t j = i + 1;
            while (j < n && s[j] != '"') j++;
            fs[nf] = s + i + 1; fl[nf] = j - i - 1; nf++;
            i = j + 1;
            while (i < n && s[i] != ',') i++;
            i++;
        } else {
            char *c = i < n ? memchr(s + i, ',', n - i) : NULL;
            size_t j = c ? (size_t)(c - s) : n;
            fs[nf] = s + i; fl[nf] = j - i; nf++;
            i = j + 1;
        }
    }
}

static const char *tables;  /* comma-separated table names to read */

static int wanted_table(const char *name, size_t n) {
    const char *t = tables;
    while (*t) {
        const char *e = strchr(t, ',');
        size_t tn = e ? (size_t)(e - t) : strlen(t);
        if (tn == n && !memcmp(t, name, n)) return 1;
        if (!e) break;
        t = e + 1;
    }
    return 0;
}

static int col(const char *name) {
    for (int i = 4; i < nf; i++) if (fl[i] == strlen(name) && !memcmp(fs[i], name, fl[i])) return i;
    return -1;
}

/* ---- the revision being read and the one before it for the same unit and trading day ---- */
static char cur_kd[512], cur_off[64]; static size_t cur_kd_n;    /* key + day; offer */
static int have_cur, cur_periods;
static uint64_t cur_state[MAXP + 1], prev_state[MAXP + 1];
static double cur_mx[MAXP + 1], prev_mx[MAXP + 1];
static uint8_t cur_has[MAXP + 1], prev_has[MAXP + 1], cur_mxok[MAXP + 1], prev_mxok[MAXP + 1];
static int have_prev;
static FILE *vout;
static long long versions, order_breaks;

static void finish_version(void) {
    if (!have_cur) return;
    int changed = 0, first = 0, last = 0; double maxd = 0, sumd = 0; int nd = 0;
    if (have_prev) {
        for (int p = 1; p <= MAXP; p++) {
            if (!cur_has[p] && !prev_has[p]) continue;
            int diff = cur_has[p] != prev_has[p] || cur_state[p] != prev_state[p];
            if (diff) { changed++; if (!first) first = p; last = p; }
            if (diff && cur_has[p] && prev_has[p] && cur_mxok[p] && prev_mxok[p]) {
                double d = cur_mx[p] - prev_mx[p];
                if (d != 0) { if (d * d > maxd * maxd) maxd = d; sumd += d; nd++; }
            }
        }
    }
    /* key (DUID|BIDTYPE|DIRECTION) and day are tab-separated in cur_kd */
    char *tab = memchr(cur_kd, '\t', cur_kd_n);
    size_t kn = tab ? (size_t)(tab - cur_kd) : cur_kd_n;
    fwrite(cur_kd, 1, kn, vout); fputc('\t', vout);
    if (tab) fwrite(tab + 1, 1, cur_kd_n - kn - 1, vout);
    fputc('\t', vout); fputs(cur_off, vout);
    if (have_prev) fprintf(vout, "\t%d\t%d\t%d\t%d\t%.6g\t%.6g\n", cur_periods, changed, first, last, maxd, nd ? sumd / changed : 0.0);
    else fprintf(vout, "\t%d\t\t\t\t\t\n", cur_periods);
    versions++;
}

int main(int argc, char **argv) {
    if (argc != 5) { fprintf(stderr, "usage: bidstream TABLE WANTED ROWS_OUT VERSIONS_OUT < csv\n"); return 1; }
    tables = argv[1];
    static char line[MAXLINE];
    FILE *wf = fopen(argv[2], "r");
    if (!wf) { perror(argv[2]); return 1; }
    while (fgets(line, sizeof line, wf)) {
        size_t n = strlen(line);
        while (n && (line[n - 1] == '\n' || line[n - 1] == '\r')) line[--n] = 0;
        char *t3 = NULL; int tabs = 0;
        for (size_t i = 0; i < n; i++) if (line[i] == '\t' && ++tabs == 3) { t3 = line + i; break; }
        if (!t3) continue;
        want_put(line, (size_t)(t3 - line), t3 + 1);
    }
    fclose(wf);
    FILE *rout = fopen(argv[3], "w"); vout = fopen(argv[4], "w");
    if (!rout || !vout) { perror("output"); return 1; }
    setvbuf(rout, NULL, _IOFBF, 1 << 22); setvbuf(vout, NULL, _IOFBF, 1 << 22);
    fputs("KEY\tDAY\tOFFER\tPERIODS\tCHANGED\tFIRST\tLAST\tMAX_MX_CHANGE\tMEAN_MX_CHANGE\n", vout);

    int c_duid = -1, c_type = -1, c_dir = -1, c_day = -1, c_off = -1, c_pid = -1, c_mx = -1, c_band[10];
    int header_written = 0; char header_text[4096] = "";
    long long rows = 0, kept = 0, other = 0, headers = 0; int max_period = 0;
    while (fgets(line, sizeof line, stdin)) {
        size_t n = strlen(line);
        while (n && (line[n - 1] == '\n' || line[n - 1] == '\r')) line[--n] = 0;
        if (n < 2) continue;
        if (line[0] == 'I' && line[1] == ',') {
            char copy[MAXLINE]; memcpy(copy, line, n + 1);
            split_line(copy, n);
            if (nf < 5 || !wanted_table(fs[2], fl[2])) continue;
            headers++;
            c_duid = col("DUID"); c_type = col("BIDTYPE"); c_dir = col("DIRECTION"); c_day = col("SETTLEMENTDATE") >= 0 ? col("SETTLEMENTDATE") : col("TRADINGDATE");
            c_off = col("OFFERDATETIME") >= 0 ? col("OFFERDATETIME") : col("OFFERDATE"); c_pid = col("PERIODID"); c_mx = col("MAXAVAIL");
            for (int b = 0; b < 10; b++) { char nm[16]; snprintf(nm, sizeof nm, "BANDAVAIL%d", b + 1); c_band[b] = col(nm); }
            if (c_duid < 0 || c_type < 0 || c_day < 0 || c_off < 0 || c_pid < 0) { fprintf(stderr, "missing key columns\n"); return 1; }
            /* the header of the rows file: the table's own columns */
            char *after = line; int commas = 0;
            while (*after && commas < 4) if (*after++ == ',') commas++;
            size_t an = strlen(after);
            while (an && (after[an - 1] == '\r')) after[--an] = 0;
            if (!header_written) { snprintf(header_text, sizeof header_text, "%s", after); fprintf(rout, "%s\n", after); header_written = 1; }
            else if (strcmp(header_text, after) != 0) { fprintf(stderr, "the columns changed between parts\n"); return 1; }
            continue;
        }
        if (line[0] != 'D' || line[1] != ',') continue;
        split_line(line, n);
        if (nf < 5 || !wanted_table(fs[2], fl[2])) { other++; continue; }
        if (c_pid < 0) { fprintf(stderr, "data before a header\n"); return 1; }
        rows++;
        char kd[512]; size_t kdn = 0;
        if (fl[c_duid] + fl[c_type] + fl[c_day] + (c_dir >= 0 ? fl[c_dir] : 0) + 8 > sizeof kd || fl[c_off] >= 64) { other++; continue; }
#define PUT(p, n) do { memcpy(kd + kdn, (p), (n)); kdn += (n); } while (0)
        PUT(fs[c_duid], fl[c_duid]); kd[kdn++] = '|'; PUT(fs[c_type], fl[c_type]); kd[kdn++] = '|';
        if (c_dir >= 0 && fl[c_dir]) PUT(fs[c_dir], fl[c_dir]); else PUT("GEN", 3);
        kd[kdn++] = '\t'; PUT(fs[c_day], fl[c_day]);
#undef PUT
        char off[64]; memcpy(off, fs[c_off], fl[c_off]); off[fl[c_off]] = 0;
        int same_kd = have_cur && kdn == cur_kd_n && !memcmp(kd, cur_kd, kdn);
        if (!same_kd || strcmp(off, cur_off) != 0) {
            if (same_kd && strcmp(off, cur_off) < 0) order_breaks++;   /* revisions out of offer order */
            if (!same_kd && seen_add(kd, kdn)) order_breaks++;          /* a unit-day split across the file */
            finish_version();
            if (same_kd) {
                memcpy(prev_state, cur_state, sizeof cur_state); memcpy(prev_mx, cur_mx, sizeof cur_mx);
                memcpy(prev_has, cur_has, sizeof cur_has); memcpy(prev_mxok, cur_mxok, sizeof cur_mxok); have_prev = 1;
            } else have_prev = 0;
            memset(cur_has, 0, sizeof cur_has); memset(cur_mxok, 0, sizeof cur_mxok);
            memcpy(cur_kd, kd, kdn); cur_kd_n = kdn; snprintf(cur_off, sizeof cur_off, "%s", off);
            have_cur = 1; cur_periods = 0;
        }
        int pid = 0;
        for (size_t i = 0; i < fl[c_pid] && fs[c_pid][i] >= '0' && fs[c_pid][i] <= '9'; i++) pid = pid * 10 + (fs[c_pid][i] - '0');
        if (pid > max_period) max_period = pid;
        if (pid >= 1 && pid <= MAXP) {
            uint64_t h = 1469598103934665603ULL;
            if (c_mx >= 0) h = fnv(fs[c_mx], fl[c_mx], h);
            for (int b = 0; b < 10; b++) if (c_band[b] >= 0) { h = fnv(",", 1, h); h = fnv(fs[c_band[b]], fl[c_band[b]], h); }
            cur_state[pid] = h; cur_has[pid] = 1; cur_periods++;
            if (c_mx >= 0 && fl[c_mx] && fl[c_mx] < 63) { char mb[64]; memcpy(mb, fs[c_mx], fl[c_mx]); mb[fl[c_mx]] = 0; cur_mx[pid] = strtod(mb, NULL); cur_mxok[pid] = 1; }
        }
        Want *w = NULL;
        if (wn) {
            char id[640]; size_t idn = kdn;
            memcpy(id, kd, kdn); id[idn++] = '\t'; memcpy(id + idn, off, fl[c_off]); idn += fl[c_off];
            w = want_get(id, idn);
        }
        if (w && (w->all || (pid >= 1 && pid <= MAXP && (w->mask[(pid - 1) / 64] >> ((pid - 1) % 64) & 1)))) {
            char *after = line; int commas = 0;
            while (*after && commas < 4) if (*after++ == ',') commas++;
            fputs(after, rout); fputc('\n', rout); kept++;
        }
    }
    finish_version();
    fclose(rout); fclose(vout);
    printf("{\"headers\": %lld, \"rows\": %lld, \"kept\": %lld, \"versions\": %lld, \"other_rows\": %lld, \"order_breaks\": %lld, \"wanted\": %zu, \"max_period\": %d}\n",
           headers, rows, kept, versions, other, order_breaks, wn, max_period);
    return 0;  /* order_breaks > 0: the revision summaries compare the wrong revisions; the kept rows are unaffected */
}
