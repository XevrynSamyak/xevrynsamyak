/* tesseract.c - draws the moving picture at the top of my profile.
 *
 * A tesseract has 16 corners, 32 edges and 24 square faces. This program turns
 * one through a real fourth axis (w), projects it 4D -> 3D -> 2D, and prints
 * every frame into a single looping SVG. No libraries, no JavaScript.
 *
 *   cc -O2 -o tesseract tesseract.c -lm
 *   ./tesseract dark > hero-dark.svg
 *   ./tesseract light > hero-light.svg
 *   ./tesseract dark still > hero-dark-still.svg   (for people who turn motion off)
 */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "letters.h" /* NAME: the letters, as SVG path data */

enum { X, Y, Z, W, FRAMES = 90, FIRST = 13 };
#define SECONDS 26
#define PI 3.14159265358979323846

static double px[FRAMES + 1][16], py[FRAMES + 1][16];

static void turn(double *v, int a, int b, double t)
{
    double p = v[a], q = v[b];
    v[a] = p * cos(t) - q * sin(t);
    v[b] = p * sin(t) + q * cos(t);
}

static void project(void)
{
    for (int f = 0; f <= FRAMES; f++) {
        /* Half a turn maps the tesseract onto itself, so the loop has no seam. */
        double t = PI * f / FRAMES;
        for (int c = 0; c < 16; c++) {
            double v[4];
            for (int a = 0; a < 4; a++) v[a] = (c >> a & 1) ? 1 : -1;
            turn(v, X, W, t);      /* the turn you cannot make in 3D */
            turn(v, Y, Z, t);
            turn(v, X, Z, 0.62);   /* a fixed three-quarter view */
            turn(v, Y, Z, 0.42);
            double k = 2.9 / (2.9 - v[W]);           /* 4D -> 3D */
            k *= 5.2 / (5.2 - v[Z] * k);             /* 3D -> 2D */
            px[f][c] = 944 + 116 * v[X] * k;
            py[f][c] = 446 + 116 * v[Y] * k;
        }
    }
}

static void quad(int f, const int *c)
{
    for (int i = 0; i < 4; i++)
        printf("%c%.1f %.1f", i ? 'L' : 'M', px[f][c[i]], py[f][c[i]]);
    putchar('Z');
}

static void wires(int f)
{
    for (int c = 0; c < 16; c++)
        for (int a = 0; a < 4; a++)
            if (!(c >> a & 1)) {
                int d = c | 1 << a;
                printf("M%.1f %.1fL%.1f %.1f", px[f][c], py[f][c], px[f][d], py[f][d]);
            }
}

/* One shape: a still outline, or the same outline animated through every frame. */
static void shape(const char *cls, const int *face, int moving)
{
    printf("<path class=\"%s\" d=\"", cls);
    face ? quad(FIRST, face) : wires(FIRST);
    if (!moving) { puts("\"/>"); return; }
    printf("\"><animate attributeName=\"d\" dur=\"%ds\" repeatCount=\"indefinite\" values=\"", SECONDS);
    for (int i = 0; i <= FRAMES; i++) {
        int f = (FIRST + i) % FRAMES;
        if (i) putchar(';');
        face ? quad(f, face) : wires(f);
    }
    puts("\"/></path>");
}

static void solid(int moving)
{
    for (int a = 0; a < 4; a++)
        for (int b = a + 1; b < 4; b++)
            for (int c = 0; c < 16; c++)
                if (!(c >> a & 1) && !(c >> b & 1)) {
                    int face[4] = { c, c | 1 << a, c | 1 << a | 1 << b, c | 1 << b };
                    char cls[] = "f x";
                    cls[2] = "xyz"[a];
                    /* Only faces that reach into w get colour. The other 12 are
                       clear glass, so all you see of them is their edges. */
                    if (b == W) shape(cls, face, moving);
                }
    shape("e", NULL, moving);
}

int main(int argc, char **argv)
{
    /* Over a dark ground the faces mix as light (RGB, screen). Over a white one
       they mix as ink (CMY, multiply). The letters are always the opposite of the
       page, so the same glass flips from light to ink as it crosses a letter.
       Neither mode cares about order, so nothing ever needs depth sorting. */
    static const char *light = "--mix:screen;--line:#fff;--x:#ff2a1a;--y:#00d060;--z:#2440ff;";
    static const char *ink = "--mix:multiply;--line:#0a0d1f;--x:#00b4f0;--y:#ff1f8f;--z:#ffd400;";
    if (argc < 2) {
        fputs("usage: tesseract dark|light [still]\n", stderr);
        return 1;
    }
    int dark = !strcmp(argv[1], "dark");

    project();
    puts("<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 1280 824\">");
    printf("<style>.page{%s--a:%s}.type{%s--a:%s}"
           ".f{mix-blend-mode:var(--mix);fill-opacity:var(--a)}"
           ".x{fill:var(--x)}.y{fill:var(--y)}.z{fill:var(--z)}"
           ".e{fill:none;stroke:var(--line);stroke-width:1.8;stroke-linejoin:round;stroke-opacity:.8}</style>\n",
           dark ? light : ink, dark ? ".62" : ".5", dark ? ink : light, dark ? ".4" : ".5");
    printf("<defs><clipPath id=\"n\"><path d=\"%s\"/></clipPath><g id=\"g\">\n", NAME);
    solid(argc < 3);
    puts("</g></defs>");
    puts("<g class=\"page\"><use href=\"#g\"/></g>");
    printf("<g clip-path=\"url(#n)\"><path fill=\"%s\" d=\"M0 0H1280V824H0Z\"/><g class=\"type\"><use href=\"#g\"/></g></g>\n",
           dark ? "#fff" : "#0a0d1f");
    puts("</svg>");
    return 0;
}
