// Ray-traces a unit built from spheres, cones/cylinders and boxes, lit like common.py's stage.
// Compiled and driven by render.py (units) and buildings.py (which also uses the triangles, textures and
// cut-off heights).
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct { int kind; float inv[12]; float r0, r1; float col[3]; float metal, rough, emit; int team; float bc[3], br; float clip; int tex; float org[3]; } Prim;
typedef struct { int kind, axes; float a[3], b[3], c[3]; float p[4]; float bump, weather; } Tex;
typedef struct { float x, y, z; } V;
static V v(float x, float y, float z) { V a = {x, y, z}; return a; }
static V add(V a, V b) { return v(a.x + b.x, a.y + b.y, a.z + b.z); }
static V mul(V a, float s) { return v(a.x * s, a.y * s, a.z * s); }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V norm(V a) { return mul(a, 1.0f / sqrtf(dot(a, a) + 1e-20f)); }
static V cross(V a, V b) { return v(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }

// Nearest hit past tmin in the shape's own space; n gets the normal there.
static float hit_whole(const Prim *p, V o, V d, float tmin, V *n) {
    const float *m = p->inv;
    if (p->kind == 3) {                                   // triangle: a corner and two edges
        V e1 = v(m[3], m[4], m[5]), e2 = v(m[6], m[7], m[8]), h = cross(d, e2); float det = dot(e1, h); if (fabsf(det) < 1e-12f) return 1e9f;
        V s = v(o.x - m[0], o.y - m[1], o.z - m[2]); float u = dot(s, h) / det; if (u < 0 || u > 1) return 1e9f;
        V q = cross(s, e1); float w = dot(d, q) / det; if (w < 0 || u + w > 1) return 1e9f;
        float t = dot(e2, q) / det; if (t < tmin) return 1e9f; if (n) *n = norm(cross(e1, e2)); return t;
    }
    V a = v(m[0]*o.x + m[1]*o.y + m[2]*o.z + m[3], m[4]*o.x + m[5]*o.y + m[6]*o.z + m[7], m[8]*o.x + m[9]*o.y + m[10]*o.z + m[11]);
    V b = v(m[0]*d.x + m[1]*d.y + m[2]*d.z, m[4]*d.x + m[5]*d.y + m[6]*d.z, m[8]*d.x + m[9]*d.y + m[10]*d.z);
    float best = 1e9f; V ln = {0, 0, 0};
    if (p->kind == 0) {                                   // unit sphere
        float A = dot(b, b), B = dot(a, b), C = dot(a, a) - 1, D = B*B - A*C;
        if (D < 0) return 1e9f;
        D = sqrtf(D);
        float t = (-B - D) / A; if (t < tmin) t = (-B + D) / A;
        if (t < tmin) return 1e9f;
        best = t; ln = add(a, mul(b, t));
    } else if (p->kind == 1) {                            // cone frustum, z 0..1, radius r0..r1
        float k = p->r1 - p->r0, ra = p->r0 + k * a.z, rb = k * b.z;
        float A = b.x*b.x + b.y*b.y - rb*rb, B = a.x*b.x + a.y*b.y - ra*rb, C = a.x*a.x + a.y*a.y - ra*ra, D = B*B - A*C;
        if (D >= 0 && fabsf(A) > 1e-12f) {
            D = sqrtf(D);
            for (int s = -1; s <= 1; s += 2) {
                float t = (-B + s * D) / A, z = a.z + b.z * t;
                if (t > tmin && t < best && z >= 0 && z <= 1 && p->r0 + k * z >= 0) { best = t; ln = v(a.x + b.x*t, a.y + b.y*t, -(p->r0 + k*z) * k); }
            }
        }
        if (fabsf(b.z) > 1e-12f) for (int s = 0; s < 2; s++) {
            float t = (s - a.z) / b.z, r = s ? p->r1 : p->r0, x = a.x + b.x*t, y = a.y + b.y*t;
            if (t > tmin && t < best && x*x + y*y <= r*r) { best = t; ln = v(0, 0, s ? 1 : -1); }
        }
    } else {                                              // cube -1..1
        float lo = -1e9f, hi = 1e9f; int al = 0, ah = 0; float A[3] = {a.x, a.y, a.z}, Bv[3] = {b.x, b.y, b.z};
        for (int i = 0; i < 3; i++) {
            if (fabsf(Bv[i]) < 1e-12f) { if (fabsf(A[i]) > 1) return 1e9f; continue; }
            float t0 = (-1 - A[i]) / Bv[i], t1 = (1 - A[i]) / Bv[i]; if (t0 > t1) { float q = t0; t0 = t1; t1 = q; }
            if (t0 > lo) { lo = t0; al = i; } if (t1 < hi) { hi = t1; ah = i; }
        }
        if (lo > hi) return 1e9f;
        int ax = al; float t = lo; if (t < tmin) { t = hi; ax = ah; } if (t < tmin) return 1e9f;
        best = t; float q = A[ax] + Bv[ax]*t; float w[3] = {0, 0, 0}; w[ax] = q > 0 ? 1 : -1; ln = v(w[0], w[1], w[2]);
    }
    if (best < 1e8f && n) *n = norm(v(m[0]*ln.x + m[4]*ln.y + m[8]*ln.z, m[1]*ln.x + m[5]*ln.y + m[9]*ln.z, m[2]*ln.x + m[6]*ln.y + m[10]*ln.z));
    return best;
}
static int inside(const Prim *p, V o) {
    const float *m = p->inv; if (p->kind == 3) return 0;
    V a = v(m[0]*o.x + m[1]*o.y + m[2]*o.z + m[3], m[4]*o.x + m[5]*o.y + m[6]*o.z + m[7], m[8]*o.x + m[9]*o.y + m[10]*o.z + m[11]);
    if (p->kind == 0) return dot(a, a) < 1;
    if (p->kind == 1) { float r = p->r0 + (p->r1 - p->r0) * a.z; return a.z > 0 && a.z < 1 && a.x*a.x + a.y*a.y < r*r; }
    return fabsf(a.x) < 1 && fabsf(a.y) < 1 && fabsf(a.z) < 1;
}
// The same, for a shape sawn off flat at height `clip`.
static float hit(const Prim *p, V o, V d, float tmin, V *n) {
    if (p->clip > 1e8f) return hit_whole(p, o, d, tmin, n);
    if (fabsf(d.z) < 1e-9f) return o.z > p->clip ? 1e9f : hit_whole(p, o, d, tmin, n);
    float tc = (p->clip - o.z) / d.z;
    if (d.z > 0) { float t = hit_whole(p, o, d, tmin, n); return t > tc ? 1e9f : t; }
    if (tc > tmin) { if (inside(p, add(o, mul(d, tc)))) { if (n) *n = v(0, 0, 1); return tc; } tmin = tc; }
    return hit_whole(p, o, d, tmin, n);
}
static int near_ray(const Prim *p, V o, V d) {
    V c = add(v(p->bc[0], p->bc[1], p->bc[2]), mul(o, -1)); float a = dot(c, d); return dot(c, c) - a*a <= p->br * p->br;
}
// A tree of boxes over the shapes, so a ray only tries the ones it passes near.
typedef struct { float lo[3], hi[3]; int a, b; } Node;      // b > 0: a leaf of b shapes from order[a]; else children a and a + 1
typedef struct { const Prim *ps; int *order; Node *nodes; int used; } Tree;
static const Prim *sort_ps; static int sort_axis;
static int by_axis(const void *x, const void *y) { float a = sort_ps[*(int *)x].bc[sort_axis], b = sort_ps[*(int *)y].bc[sort_axis]; return a < b ? -1 : a > b; }
static void split(Tree *t, int id, int from, int count) {
    Node *n = &t->nodes[id]; for (int j = 0; j < 3; j++) { n->lo[j] = 1e9f; n->hi[j] = -1e9f; }
    float cl[3] = {1e9f, 1e9f, 1e9f}, ch[3] = {-1e9f, -1e9f, -1e9f};
    for (int i = from; i < from + count; i++) { const Prim *p = &t->ps[t->order[i]]; for (int j = 0; j < 3; j++) {
        n->lo[j] = fminf(n->lo[j], p->bc[j] - p->br); n->hi[j] = fmaxf(n->hi[j], p->bc[j] + p->br); cl[j] = fminf(cl[j], p->bc[j]); ch[j] = fmaxf(ch[j], p->bc[j]); } }
    if (count <= 4) { n->a = from; n->b = count; return; }
    int ax = 0; for (int j = 1; j < 3; j++) if (ch[j] - cl[j] > ch[ax] - cl[ax]) ax = j;
    sort_ps = t->ps; sort_axis = ax; qsort(t->order + from, count, sizeof(int), by_axis);
    int kids = t->used; t->used += 2; n->a = kids; n->b = 0; split(t, kids, from, count / 2); split(t, kids + 1, from + count / 2, count - count / 2);
}
static Tree grow(const Prim *ps, int n) {
    Tree t = {ps, malloc(sizeof(int) * (n + 1)), malloc(sizeof(Node) * (2 * n + 2)), 1}; for (int i = 0; i < n; i++) t.order[i] = i;
    if (n) split(&t, 0, 0, n); else t.used = 0; return t;
}
static void fell(Tree *t) { free(t->order); free(t->nodes); }
static int enters(const Node *n, V o, V iv, float far) {
    float a = (n->lo[0] - o.x) * iv.x, b = (n->hi[0] - o.x) * iv.x, lo = fminf(a, b), hi = fmaxf(a, b);
    a = (n->lo[1] - o.y) * iv.y; b = (n->hi[1] - o.y) * iv.y; lo = fmaxf(lo, fminf(a, b)); hi = fminf(hi, fmaxf(a, b));
    a = (n->lo[2] - o.z) * iv.z; b = (n->hi[2] - o.z) * iv.z; lo = fmaxf(lo, fminf(a, b)); hi = fminf(hi, fmaxf(a, b));
    return hi >= fmaxf(lo, 0) && lo < far;
}
static V inverse(V d) { return v(1 / (fabsf(d.x) > 1e-9f ? d.x : 1e-9f), 1 / (fabsf(d.y) > 1e-9f ? d.y : 1e-9f), 1 / (fabsf(d.z) > 1e-9f ? d.z : 1e-9f)); }
static int nearest(const Tree *t, V o, V d, float *best, V *N) {
    int stack[64], top = 0, id = -1; V iv = inverse(d), nn; if (!t->used) return -1; stack[top++] = 0;
    while (top) { const Node *n = &t->nodes[stack[--top]]; if (!enters(n, o, iv, *best)) continue;
        if (!n->b) { stack[top++] = n->a; stack[top++] = n->a + 1; continue; }
        for (int i = n->a; i < n->a + n->b; i++) { const Prim *p = &t->ps[t->order[i]]; if (!near_ray(p, o, d)) continue;
            float h = hit(p, o, d, 0, &nn); if (h < *best) { *best = h; id = t->order[i]; *N = nn; } } }
    return id;
}
static int blocked(const Tree *t, V o, V d, float far) {
    int stack[64], top = 0; V iv = inverse(d); if (!t->used) return 0; stack[top++] = 0;
    while (top) { const Node *n = &t->nodes[stack[--top]]; if (!enters(n, o, iv, far)) continue;
        if (!n->b) { stack[top++] = n->a; stack[top++] = n->a + 1; continue; }
        for (int i = n->a; i < n->a + n->b; i++) { const Prim *p = &t->ps[t->order[i]]; if (near_ray(p, o, d) && hit(p, o, d, 1e-3f, 0) < far) return 1; } }
    return 0;
}
static float rnd(unsigned *s) { *s ^= *s << 13; *s ^= *s >> 17; *s ^= *s << 5; return (*s & 0xffffff) / 16777216.0f; }
static V jitter(V d, float r, unsigned *s) {
    V a = norm(cross(d, fabsf(d.z) < 0.9f ? v(0, 0, 1) : v(1, 0, 0))), b = cross(d, a); float t = 6.2831853f * rnd(s), q = r * sqrtf(rnd(s));
    return norm(add(d, add(mul(a, q * cosf(t)), mul(b, q * sinf(t)))));
}
// --- Textures: Blender's brick, noise and Voronoi patterns, near enough.
static unsigned mix3(int x, int y, int z) { unsigned h = x * 374761393u + y * 668265263u + z * 2147483647u + 1274126177u; h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16; h *= 2246822519u; return h ^ (h >> 13); }
static float h01(int x, int y, int z) { return (mix3(x, y, z) & 0xffffff) / 16777216.0f; }
static float grad(int x, int y, int z, float a, float b, float c) { unsigned h = mix3(x, y, z) & 15; float u = h < 8 ? a : b, w = h < 4 ? b : (h == 12 || h == 14 ? a : c); return (h & 1 ? -u : u) + (h & 2 ? -w : w); }
static float fade(float t) { return t*t*t*(t*(t*6 - 15) + 10); }
static float perlin(V p) {
    int X = (int)floorf(p.x), Y = (int)floorf(p.y), Z = (int)floorf(p.z); float x = p.x - X, y = p.y - Y, z = p.z - Z, u = fade(x), w = fade(y), q = fade(z), r[2];
    for (int k = 0; k < 2; k++) { float a = grad(X, Y, Z+k, x, y, z-k), b = grad(X+1, Y, Z+k, x-1, y, z-k), c = grad(X, Y+1, Z+k, x, y-1, z-k), d = grad(X+1, Y+1, Z+k, x-1, y-1, z-k); a += (b - a)*u; c += (d - c)*u; r[k] = a + (c - a)*w; }
    return r[0] + (r[1] - r[0]) * q;
}
static float fbm(V p, int oct) { float s = 0, a = 1, t = 0; for (int i = 0; i < oct; i++) { s += a * perlin(p); t += a; a *= 0.5f; p = mul(p, 2.0f); } return 0.5f + 0.5f * s / t * 1.35f; }
static float cells(V p) { int X = (int)floorf(p.x), Y = (int)floorf(p.y), Z = (int)floorf(p.z); float best = 9;
    for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) for (int k = -1; k <= 1; k++) { float a = X+i+h01(X+i,Y+j,Z+k) - p.x, b = Y+j+h01(X+i,Y+j,Z+k+971) - p.y, c = Z+k+h01(X+i+517,Y+j,Z+k) - p.z; best = fminf(best, a*a + b*b + c*c); } return sqrtf(best); }
static float clamp01(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
// Height at q (for the bump), and the colour if c is given.
static float pattern(const Tex *t, V q, float *c) {
    float f, g = 0;
    if (t->kind == 1) {
        float x = t->axes == 0 ? q.x + q.y : t->axes == 2 ? q.y : q.x, y = t->axes == 3 ? q.y : q.z; int row = (int)floorf(y / t->p[1]); x += (row & 1) * t->p[0] * 0.5f; int col = (int)floorf(x / t->p[0]);
        float ex = x - col * t->p[0], ey = y - row * t->p[1]; ex = fminf(ex, t->p[0] - ex); ey = fminf(ey, t->p[1] - ey); float e = fminf(ex, ey) / t->p[2];
        f = e >= 1 ? 1 : e < 0.7f ? 0 : (e - 0.7f) / 0.3f; g = h01(col, row, 5);
        if (c) for (int j = 0; j < 3; j++) c[j] = t->c[j] + (t->a[j] + (t->b[j] - t->a[j]) * g - t->c[j]) * f;
        if (c) { float w = 1 - t->weather + t->weather * clamp01(fbm(mul(q, 3), 5)); for (int j = 0; j < 3; j++) c[j] *= w; }
        return f;
    }
    f = clamp01(t->kind == 2 ? fbm(mul(q, t->p[0]), 6) : cells(mul(q, t->p[0])));
    if (c) { float w = 0.75f + 0.25f * clamp01(fbm(mul(q, 1.5f), 5)); for (int j = 0; j < 3; j++) c[j] = (t->a[j] + (t->b[j] - t->a[j]) * f) * w; }
    return f;
}
// out: size*size*5 floats: linear rgb (summed over covered samples / covered), coverage, team share.
void render(const Prim *ps, int n, const Tex *tx, const Prim *shade, int ns, int size, int ss, float scale, const float *look, float elev, const float *lights, int nl, const float *world, float *out) {
    Tree seen = grow(ps, n), dark = grow(shade, ns);    // what the camera sees, and what blocks the light
    float ce = cosf(elev), se = sinf(elev); V dir = v(0, ce, -se), up = v(0, se, ce), at = v(look[0], look[1], look[2]);
    #pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < size; y++) for (int x = 0; x < size; x++) {
        unsigned seed = 2463534242u ^ (unsigned)(y * 7919 + x * 104729 + 1); for (int i = 0; i < 4; i++) rnd(&seed);
        float acc[3] = {0, 0, 0}; int cov = 0, team = 0;
        for (int k = 0; k < ss * ss; k++) {
            float sx = ((x + (k % ss + rnd(&seed)) / ss) / size - 0.5f) * scale, sy = (0.5f - (y + (k / ss + rnd(&seed)) / ss) / size) * scale;
            V o = add(add(at, mul(dir, -20)), add(v(sx, 0, 0), mul(up, sy))), N = {0, 0, 0}; float best = 1e8f; int id = -1;
            id = nearest(&seen, o, dir, &best, &N);
            // A triangle's r1 is how clear it is (0: solid): that share of a pixel's samples goes on through. r0: how much its edges glow.
            for (int deep = 0; deep < 8 && id >= 0 && ps[id].kind == 3 && ps[id].r1 > 0; deep++) {
                if (((k * 7 + deep * 5 + (x * 5 + y * 3)) % (ss * ss) + 0.5f) / (ss * ss) >= ps[id].r1) break;
                o = add(o, mul(dir, best + 1e-3f)); best = 1e8f; id = nearest(&seen, o, dir, &best, &N);
            }
            if (id < 0) continue;
            const Prim *p = &ps[id]; if (dot(N, dir) > 0) N = mul(N, -1);
            float col[3] = {p->col[0], p->col[1], p->col[2]};
            if (p->tex) {
                const Tex *t = &tx[p->tex]; V q = add(add(o, mul(dir, best)), v(-p->org[0], -p->org[1], -p->org[2])); float h = pattern(t, q, col), e = 0.006f, k = t->bump / e;
                V G = v(pattern(t, add(q, v(e, 0, 0)), 0) - h, pattern(t, add(q, v(0, e, 0)), 0) - h, pattern(t, add(q, v(0, 0, e)), 0) - h); G = add(G, mul(N, -dot(G, N)));
                float len = k * sqrtf(dot(G, G)); if (len > 1.2f) k *= 1.2f / len;
                N = norm(add(N, mul(G, -k))); if (dot(N, dir) > 0) N = norm(add(N, mul(dir, -1.02f * dot(N, dir))));
            }
            V pos = add(add(o, mul(dir, best)), mul(N, 2e-3f)), view = mul(dir, -1);
            float sheen = p->tex ? 0.016f : 0.04f; float open = 0; for (int q = 0; q < 2; q++) { V h = norm(add(N, mul(jitter(N, 1e3f, &seed), 0.98f))); open += blocked(&dark, pos, h, 0.4f) ? 0 : 0.5f; }
            open = 0.35f + 0.65f * open;                  // light still finds its way into the folds
            float a2 = p->rough * p->rough; a2 *= a2; float NV = fmaxf(dot(N, view), 1e-3f); float c[3];
            for (int j = 0; j < 3; j++) {
                float f0 = sheen * (1 - p->metal) + col[j] * p->metal, fr = f0 + (fmaxf(1 - p->rough, f0) - f0) * powf(1 - NV, 5);
                c[j] = world[j] * open * (col[j] * (1 - p->metal) + fr) + col[j] * p->emit;
            }
            if (p->kind == 3 && p->r0 > 0) { float w = p->r0 * (1 - NV) * (1 - NV); c[0] += 0.62f * w; c[1] += 0.84f * w; c[2] += w; }
            for (int l = 0; l < nl; l++) {
                V L = v(lights[l*4], lights[l*4+1], lights[l*4+2]); float NL = dot(N, L), e = fabsf(lights[l*4+3]) / 3.14159265f;    // a negative energy casts no shadows
                if (NL <= 0 || (lights[l*4+3] > 0 && blocked(&dark, pos, jitter(L, 0.07f, &seed), 1e8f))) continue;
                V H = norm(add(L, view)); float NH = dot(N, H), q = NH*NH*(a2 - 1) + 1, D = a2 / (q*q), kk = p->rough * p->rough / 2;
                float G = 1 / ((NL*(1-kk)+kk) * (NV*(1-kk)+kk)) / 4, F = powf(1 - fmaxf(dot(H, view), 0), 5);
                for (int j = 0; j < 3; j++) { float f0 = sheen * (1 - p->metal) + col[j] * p->metal; c[j] += e * NL * (col[j] * (1 - p->metal) + (f0 + (1 - f0) * F) * D * G); }
            }
            for (int j = 0; j < 3; j++) acc[j] += fminf(c[j], 1.5f);
            cov++; team += p->team;
        }
        float *w = out + (y * size + x) * 5; float s = cov ? 1.0f / cov : 0;
        w[0] = acc[0]*s; w[1] = acc[1]*s; w[2] = acc[2]*s; w[3] = (float)cov / (ss*ss); w[4] = team * s;
    }
    fell(&seen); fell(&dark);
}
// How much of the sun each spot of open ground (z = 0) has lost: size*size floats.
void ground_shadow(const Prim *ps, int n, int size, int ss, float scale, const float *look, float elev, const float *sun, float *out) {
    Tree dark = grow(ps, n); float ce = cosf(elev), se = sinf(elev); V dir = v(0, ce, -se), up = v(0, se, ce), at = v(look[0], look[1], look[2]), L = v(sun[0], sun[1], sun[2]);
    #pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < size; y++) for (int x = 0; x < size; x++) {
        unsigned seed = 2463534242u ^ (unsigned)(y * 7919 + x * 104729 + 1); for (int i = 0; i < 4; i++) rnd(&seed); int hid = 0;
        for (int k = 0; k < ss * ss; k++) {
            float sx = ((x + (k % ss + rnd(&seed)) / ss) / size - 0.5f) * scale, sy = (0.5f - (y + (k / ss + rnd(&seed)) / ss) / size) * scale;
            V o = add(add(at, mul(dir, -20)), add(v(sx, 0, 0), mul(up, sy))); V g = add(o, mul(dir, -o.z / dir.z)); g.z = 1e-3f;
            hid += blocked(&dark, g, jitter(L, 0.08f, &seed), 1e8f);
        }
        out[y * size + x] = (float)hid / (ss * ss);
    }
    fell(&dark);
}
