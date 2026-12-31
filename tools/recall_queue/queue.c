/* The three-station network of Dai, Nguyen and Reiman (1994, section 3.1), event by event.  Customers arrive at station 1 (Poisson); 1 -> 2; 2 -> 1 or 3; 3 -> 2 or out, each with probability 1/2.  One server a
   station, first come first served.  Service: constant (c2 = 0), Erlang (c2 < 1), exponential (c2 = 1), hyperexponential with balanced means (c2 > 1), as in the paper.  The network starts empty.
   out: the mean time a visit lasts at station 1, 2, 3 and the mean time in the network, over the visits and customers that END in (warm, warm + length]. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>

typedef struct { uint64_t a, b; } Gen;
static uint64_t mix(uint64_t *z) { uint64_t x = (*z += 0x9E3779B97F4A7C15ULL); x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ULL; x = (x ^ (x >> 27)) * 0x94D049BB133111EBULL; return x ^ (x >> 31); }
static double u(Gen *g) {
    uint64_t a = g->a, b = g->b, r = a + b;
    b ^= a; g->a = ((a << 24) | (a >> 40)) ^ b ^ (b << 16); g->b = (b << 37) | (b >> 27);
    return ((r >> 11) + 0.5) * (1.0 / 9007199254740992.0);
}
static double ex(Gen *g) { return -log(u(g)); }
static double serve(Gen *g, double m, double c) {
    if (c == 0.0) return m;
    if (c < 1.0) { int k = (int) lround(1.0 / c); double t = 0.0; for (int i = 0; i < k; i++) t += ex(g); return t * m / k; }
    double p = 0.5 * (1.0 + sqrt((c - 1.0) / (c + 1.0)));
    return u(g) < p ? ex(g) * m / (2.0 * p) : ex(g) * m / (2.0 * (1.0 - p));
}
typedef struct { double *came, *entered; long head, n, cap; } Line;           /* when a customer came to the network, and to the station */

static int grow(Line *q) {
    double *a = malloc(2 * q->cap * sizeof(double)), *b = malloc(2 * q->cap * sizeof(double));
    if (!a || !b) return 1;
    for (long i = 0; i < q->n; i++) { a[i] = q->came[(q->head + i) % q->cap]; b[i] = q->entered[(q->head + i) % q->cap]; }
    free(q->came); free(q->entered);
    q->came = a; q->entered = b; q->head = 0; q->cap *= 2;
    return 0;
}

static int run(double rate, const double *m, const double *c, double warm, double length, uint64_t seed, double *out) {
    Gen g; g.a = mix(&seed); g.b = mix(&seed);
    Line q[3]; double end[3], sum[4] = {0, 0, 0, 0}, last = warm + length, next = ex(&g) / rate, t; long many[4] = {0, 0, 0, 0}; int bad = 0;
    for (int i = 0; i < 3; i++) { q[i].cap = 256; q[i].head = q[i].n = 0; q[i].came = malloc(256 * sizeof(double)); q[i].entered = malloc(256 * sizeof(double)); end[i] = INFINITY; }
    while (!bad) {
        int at = -1, to; double came;
        t = next;
        for (int i = 0; i < 3; i++) if (end[i] < t) { t = end[i]; at = i; }
        if (t > last) break;
        if (at < 0) { came = t; to = 0; next = t + ex(&g) / rate; }
        else {
            Line *l = &q[at];
            came = l->came[l->head];
            if (t > warm) { sum[at] += t - l->entered[l->head]; many[at]++; }
            l->head = (l->head + 1) % l->cap; l->n--;
            end[at] = l->n ? t + serve(&g, m[at], c[at]) : INFINITY;
            to = at == 0 ? 1 : at == 1 ? (u(&g) < 0.5 ? 0 : 2) : (u(&g) < 0.5 ? 1 : 3);
            if (to == 3) { if (t > warm) { sum[3] += t - came; many[3]++; } continue; }
        }
        Line *l = &q[to];
        if (l->n == l->cap && (bad = grow(l))) break;
        long k = (l->head + l->n) % l->cap;
        l->came[k] = came; l->entered[k] = t;
        if (l->n++ == 0) end[to] = t + serve(&g, m[to], c[to]);
    }
    for (int i = 0; i < 4; i++) out[i] = many[i] ? sum[i] / many[i] : NAN;
    for (int i = 0; i < 3; i++) { free(q[i].came); free(q[i].entered); }
    return bad;
}

/* n runs: rate [n], m [n, 3], c [3], seed [n]; out [n, 4] */
int runs(long n, const double *rate, const double *m, const double *c, double warm, double length, const uint64_t *seed, double *out) {
    int bad = 0;
    for (long i = 0; i < n; i++) bad |= run(rate[i], m + 3 * i, c, warm, length, seed[i], out + 4 * i);
    return bad;
}
