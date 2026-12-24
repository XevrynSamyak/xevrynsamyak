<picture>
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="assets/hero-dark-still.svg">
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/hero-light-still.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <img src="assets/hero-light.svg" width="100%" alt="Samyak Jain, in huge letters, with a coloured glass tesseract turning through them.">
</picture>

## Learning loud, building quiet.

I'm a Computer Science student at UPES, Dehradun. Exploring ideas, experimenting with technology, and turning curiosity into things that work.

That shape is a tesseract, a cube with a fourth dimension. [A C program in this repo](assets/tesseract.c) draws it.

## Tech stack

<picture>
  <source media="(max-width: 767px)" srcset="assets/stack-phone.svg">
  <img src="assets/stack.svg" width="100%" alt="C, Python, TypeScript, JavaScript, HTML, CSS, GLSL, React, Next.js, Three.js, Tailwind, Vite, FastAPI, MongoDB, PyTorch, NumPy, scikit-learn, Git and Vercel.">
</picture>

## Git stats

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/stats-dark.svg">
  <img src="assets/stats-light.svg" width="100%" alt="My commits per day, across all my repos.">
</picture>

## Most used languages

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/languages-dark.svg">
  <img src="assets/languages-light.svg" width="100%" alt="My most used languages, by share of code.">
</picture>

Both charts include my private repos. Languages are measured by size of code, without duplicate repos or pages that are mostly embedded images.

<details>
<summary><b>How the tesseract works</b></summary>

<br>

It has 16 corners, and each one is four numbers: x, y, z and w. The program turns them through the xw plane, which is a turn you can't make in 3D, then flattens the result twice, from 4D to 3D and from 3D to 2D.

```c
turn(v, X, W, t);                 /* the turn you cannot make in 3D */
turn(v, Y, Z, t);

double k = 2.9 / (2.9 - v[W]);    /* 4D -> 3D */
k *= 5.2 / (5.2 - v[Z] * k);      /* 3D -> 2D */
```

- **The coloured faces reach into the fourth dimension.** The ones that stay in our three are clear glass, so you only see their edges.
- **The colours mix for real.** In dark mode the faces are red, green and blue light. In light mode they're cyan, magenta and yellow ink. Inside the letters it's always the opposite.
- **The loop has no seam.** Half a turn puts a tesseract exactly back on itself, so 90 frames are enough to run forever.

There's no JavaScript and there are no libraries. To draw it yourself:

```bash
cd assets
cc -O2 -o tesseract tesseract.c -lm
./tesseract dark > hero-dark.svg
./tesseract light > hero-light.svg
```

</details>
