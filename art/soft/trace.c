// Ray-traces a unit built from spheres, cones/cylinders and boxes, lit like common.py's stage.
// Compiled and driven by render.py.
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct { int kind; float inv[12]; float r0, r1; float col[3]; float metal, rough, emit; int team; float bc[3], br; } Prim;
typedef struct { float x, y, z; } V;
static V v(float x, float y, float z) { V a = {x, y, z}; return a; }
static V add(V a, V b) { return v(a.x + b.x, a.y + b.y, a.z + b.z); }
static V mul(V a, float s) { return v(a.x * s, a.y * s, a.z * s); }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V norm(V a) { return mul(a, 1.0f / sqrtf(dot(a, a) + 1e-20f)); }
static V cross(V a, V b) { return v(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }

// Nearest hit past tmin in the shape's own space; n gets the normal there.
static float hit(const Prim *p, V o, V d, float tmin, V *n) {
    const float *m = p->inv;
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
static int near_ray(const Prim *p, V o, V d) {
    V c = add(v(p->bc[0], p->bc[1], p->bc[2]), mul(o, -1)); float a = dot(c, d); return dot(c, c) - a*a <= p->br * p->br;
}
static int blocked(const Prim *ps, int n, V o, V d, float far) {
    for (int i = 0; i < n; i++) if (near_ray(&ps[i], o, d) && hit(&ps[i], o, d, 1e-3f, 0) < far) return 1;
    return 0;
}
static float rnd(unsigned *s) { *s ^= *s << 13; *s ^= *s >> 17; *s ^= *s << 5; return (*s & 0xffffff) / 16777216.0f; }
static V jitter(V d, float r, unsigned *s) {
    V a = norm(cross(d, fabsf(d.z) < 0.9f ? v(0, 0, 1) : v(1, 0, 0))), b = cross(d, a); float t = 6.2831853f * rnd(s), q = r * sqrtf(rnd(s));
    return norm(add(d, add(mul(a, q * cosf(t)), mul(b, q * sinf(t)))));
}
// out: size*size*5 floats: linear rgb (summed over covered samples / covered), coverage, team share.
void render(const Prim *ps, int n, int size, int ss, float scale, const float *look, float elev, const float *lights, int nl, const float *world, float *out) {
    float ce = cosf(elev), se = sinf(elev); V dir = v(0, ce, -se), up = v(0, se, ce), at = v(look[0], look[1], look[2]);
    #pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < size; y++) for (int x = 0; x < size; x++) {
        unsigned seed = 2463534242u ^ (unsigned)(y * 7919 + x * 104729 + 1); for (int i = 0; i < 4; i++) rnd(&seed);
        float acc[3] = {0, 0, 0}; int cov = 0, team = 0;
        for (int k = 0; k < ss * ss; k++) {
            float sx = ((x + (k % ss + rnd(&seed)) / ss) / size - 0.5f) * scale, sy = (0.5f - (y + (k / ss + rnd(&seed)) / ss) / size) * scale;
            V o = add(add(at, mul(dir, -20)), add(v(sx, 0, 0), mul(up, sy))), N = {0, 0, 0}, nn; float best = 1e8f; int id = -1;
            for (int i = 0; i < n; i++) if (near_ray(&ps[i], o, dir)) { float t = hit(&ps[i], o, dir, 0, &nn); if (t < best) { best = t; id = i; N = nn; } }
            if (id < 0) continue;
            const Prim *p = &ps[id]; if (dot(N, dir) > 0) N = mul(N, -1);
            V pos = add(add(o, mul(dir, best)), mul(N, 2e-3f)), view = mul(dir, -1);
            float open = 0; for (int q = 0; q < 2; q++) { V h = norm(add(N, mul(jitter(N, 1e3f, &seed), 0.98f))); open += blocked(ps, n, pos, h, 0.4f) ? 0 : 0.5f; }
            open = 0.35f + 0.65f * open;                  // light still finds its way into the folds
            float a2 = p->rough * p->rough; a2 *= a2; float NV = fmaxf(dot(N, view), 1e-3f); float c[3];
            for (int j = 0; j < 3; j++) {
                float f0 = 0.04f * (1 - p->metal) + p->col[j] * p->metal, fr = f0 + (fmaxf(1 - p->rough, f0) - f0) * powf(1 - NV, 5);
                c[j] = world[j] * open * (p->col[j] * (1 - p->metal) + fr) + p->col[j] * p->emit;
            }
            for (int l = 0; l < nl; l++) {
                V L = v(lights[l*4], lights[l*4+1], lights[l*4+2]); float NL = dot(N, L), e = lights[l*4+3] / 3.14159265f;
                if (NL <= 0 || blocked(ps, n, pos, jitter(L, 0.07f, &seed), 1e8f)) continue;
                V H = norm(add(L, view)); float NH = dot(N, H), q = NH*NH*(a2 - 1) + 1, D = a2 / (q*q), kk = p->rough * p->rough / 2;
                float G = 1 / ((NL*(1-kk)+kk) * (NV*(1-kk)+kk)) / 4, F = powf(1 - fmaxf(dot(H, view), 0), 5);
                for (int j = 0; j < 3; j++) { float f0 = 0.04f * (1 - p->metal) + p->col[j] * p->metal; c[j] += e * NL * (p->col[j] * (1 - p->metal) + (f0 + (1 - f0) * F) * D * G); }
            }
            for (int j = 0; j < 3; j++) acc[j] += fminf(c[j], 1.5f);
            cov++; team += p->team;
        }
        float *w = out + (y * size + x) * 5; float s = cov ? 1.0f / cov : 0;
        w[0] = acc[0]*s; w[1] = acc[1]*s; w[2] = acc[2]*s; w[3] = (float)cov / (ss*ss); w[4] = team * s;
    }
}
