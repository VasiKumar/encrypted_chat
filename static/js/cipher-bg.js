/**
 * cipher-bg.js
 * ------------
 * Renders a subtle animated "cipher stream" on a full-screen canvas:
 * columns of falling hex/binary glyphs, evoking ciphertext streaming
 * through the encryption pipeline. This is the site's signature visual
 * element, kept quiet and low-opacity so it never competes with content.
 */

(function () {
  const canvas = document.getElementById("cipher-canvas");
  if (!canvas) return;

  // Respect reduced-motion preference: skip animation entirely.
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const ctx = canvas.getContext("2d");
  const GLYPHS = "0123456789ABCDEF01101001";
  const FONT_SIZE = 15;

  let columns = [];
  let width, height;

  function resize() {
    width = canvas.width = window.innerWidth;
    height = canvas.height = window.innerHeight;
    const columnCount = Math.floor(width / FONT_SIZE);
    columns = new Array(columnCount).fill(0).map(() => Math.random() * -height);
  }

  function draw() {
    ctx.fillStyle = "rgba(5, 8, 15, 0.18)";
    ctx.fillRect(0, 0, width, height);

    ctx.font = `${FONT_SIZE}px monospace`;

    for (let i = 0; i < columns.length; i++) {
      const glyph = GLYPHS[Math.floor(Math.random() * GLYPHS.length)];
      const x = i * FONT_SIZE;
      const y = columns[i];

      // Slight cyan glow on the leading glyph, dimmer trailing ones
      ctx.fillStyle = "rgba(0, 229, 255, 0.55)";
      ctx.fillText(glyph, x, y);

      if (y > height && Math.random() > 0.975) {
        columns[i] = 0;
      } else {
        columns[i] += FONT_SIZE;
      }
    }
  }

  window.addEventListener("resize", resize);
  resize();

  if (!prefersReducedMotion) {
    setInterval(draw, 60);
  } else {
    // Draw a single static-looking frame and stop.
    draw();
  }
})();
