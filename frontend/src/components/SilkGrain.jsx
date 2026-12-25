import { useEffect, useRef } from "react";

/*
  Layered silk made of grain: a few ribbons of tiny points. Each ribbon has a
  wandering centre line and a width that swings through zero, so the sheet
  twists; where it twists the points crowd together and read as a bright
  crease. All the motion runs in the vertex shader, so the CPU only sets a
  clock each frame. Colors come from the CSS tokens and follow light/dark.
*/

const VERT = `
attribute vec4 a;            // u, v, layer, random
uniform float t;
uniform float layers;
uniform float dpr;
uniform float aspect;
uniform vec3 g0;
uniform vec3 g1;
uniform vec3 g2;
uniform vec3 g3;
uniform float alpha;
varying vec4 col;

vec3 grain(float k) {
  if (k < 0.5) return g0;
  if (k < 1.5) return g1;
  if (k < 2.5) return g2;
  return g3;
}

void main() {
  float u = a.x, v = a.y, L = a.z, r = a.w;
  float ph = L * 1.7;
  float s = t * 0.11;

  float centre = 0.34 * sin(u * 2.2 + s * 1.3 + ph)
               + 0.17 * sin(u * 4.6 - s * 1.9 + ph * 2.0)
               + 0.07 * sin(u * 9.3 + s * 2.6 + ph * 0.5)
               + (L / max(layers - 1.0, 1.0) - 0.5) * 1.1;
  float width = 0.50 * sin(u * 1.7 - s * 1.1 + ph * 1.3)
              + 0.18 * sin(u * 3.8 + s * 1.6 + ph);
  float billow = 0.05 * sin(v * 12.566 + u * 5.0 + s * 3.0 + ph);

  float y = centre + (v - 0.5) * width + billow * width;
  float x = u * 2.6 - 1.3 + 0.04 * sin(v * 3.0 + s + L);

  // grain: a fixed scatter plus a slow shimmer
  x += (r - 0.5) * 0.007;
  y += (fract(r * 91.7) - 0.5) * 0.007 + 0.003 * sin(t * 0.7 + r * 40.0);

  // lay the field on a gentle diagonal
  float ang = -0.2;
  vec2 p = vec2(x * cos(ang) - y * sin(ang), x * sin(ang) + y * cos(ang));
  // Wide screens: stretch the field up a little. Tall phones: let it fill the
  // height and crop the sides, so the folds keep their size.
  if (aspect >= 1.0) p.y *= min(aspect, 1.6) * 0.75;
  else { p.y *= 1.15; p.x *= 0.65 / max(aspect, 0.4); }
  gl_Position = vec4(p, 0.0, 1.0);

  float light = 0.45 + 0.55 * sin(u * 6.0 + v * 3.0 + s * 2.0 + ph);
  float edge = smoothstep(0.0, 0.14, v) * smoothstep(1.0, 0.86, v)
             * smoothstep(0.0, 0.12, u) * smoothstep(1.0, 0.88, u);
  // Each layer has its own grain colour and drifts into the next one along its length.
  vec3 c = mix(grain(L), grain(mod(L + 1.0, 4.0)), smoothstep(0.2, 0.95, u + 0.2 * sin(s + ph)));
  col = vec4(c, alpha * light * edge);

  gl_PointSize = dpr * (1.3 + 1.1 * fract(r * 13.3)) * (0.85 + 0.12 * L);
}
`;

const FRAG = `
precision mediump float;
varying vec4 col;
void main() {
  float d = length(gl_PointCoord - 0.5);
  gl_FragColor = vec4(col.rgb, col.a * smoothstep(0.5, 0.15, d));
}
`;

const LAYERS = 4;

function tokenRgb(name) {
  const probe = document.createElement("span");
  probe.style.color = `var(${name})`;
  probe.style.display = "none";
  document.body.appendChild(probe);
  const m = getComputedStyle(probe).color.match(/[\d.]+/g) || ["0", "0", "0"];
  probe.remove();
  return m.slice(0, 3).map((n) => Number(n) / 255);
}

function compile(gl, type, src) {
  const sh = gl.createShader(type);
  gl.shaderSource(sh, src);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
  return sh;
}

export default function SilkGrain() {
  const ref = useRef(null);

  useEffect(() => {
    const canvas = ref.current;
    const gl = canvas.getContext("webgl", { antialias: false, premultipliedAlpha: false, alpha: true });
    if (!gl || gl.isContextLost()) return undefined;

    // If the GPU refuses, keep the plain page colour rather than break the app.
    const prog = gl.createProgram();
    try {
      gl.attachShader(prog, compile(gl, gl.VERTEX_SHADER, VERT));
      gl.attachShader(prog, compile(gl, gl.FRAGMENT_SHADER, FRAG));
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
    } catch (err) {
      console.warn("Silk background off:", err);
      return undefined;
    }
    gl.useProgram(prog);
    const loc = (n) => gl.getUniformLocation(prog, n);
    const U = { t: loc("t"), layers: loc("layers"), dpr: loc("dpr"), aspect: loc("aspect"), g: [0, 1, 2, 3].map((k) => loc(`g${k}`)), alpha: loc("alpha") };

    // Fewer points on small screens.
    const cols = window.innerWidth < 700 ? 220 : 380;
    const rows = 96;
    const data = new Float32Array(cols * rows * LAYERS * 4);
    let i = 0;
    for (let L = 0; L < LAYERS; L++)
      for (let y = 0; y < rows; y++)
        for (let x = 0; x < cols; x++) {
          data[i++] = (x + Math.random()) / cols;
          data[i++] = (y + Math.random()) / rows;
          data[i++] = L;
          data[i++] = Math.random();
        }
    const count = i / 4;
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    const aLoc = gl.getAttribLocation(prog, "a");
    gl.enableVertexAttribArray(aLoc);
    gl.vertexAttribPointer(aLoc, 4, gl.FLOAT, false, 0, 0);
    gl.enable(gl.BLEND);
    gl.uniform1f(U.layers, LAYERS);

    const root = document.documentElement;
    const motionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");

    const applyTheme = () => {
      const dark = root.dataset.theme === "dark";
      U.g.forEach((u, k) => gl.uniform3fv(u, tokenRgb(`--grain-${k + 1}`)));
      gl.uniform1f(U.alpha, dark ? 0.9 : 1.0);
      // Plain alpha blending: overlaps never get brighter than the palette.
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    };

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      canvas.width = Math.round(window.innerWidth * dpr);
      canvas.height = Math.round(window.innerHeight * dpr);
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.uniform1f(U.dpr, dpr);
      gl.uniform1f(U.aspect, window.innerWidth / window.innerHeight);
    };

    let raf = 0;
    const start = performance.now() - 40000; // begin mid-flow, not at rest
    const draw = (now) => {
      gl.uniform1f(U.t, (now - start) / 1000);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.drawArrays(gl.POINTS, 0, count);
    };
    const loop = (now) => {
      draw(now);
      raf = requestAnimationFrame(loop);
    };
    const run = () => {
      cancelAnimationFrame(raf);
      if (motionQuery.matches) draw(performance.now());
      else raf = requestAnimationFrame(loop);
    };

    const onTheme = () => { applyTheme(); run(); };
    const onResize = () => { resize(); if (motionQuery.matches) draw(performance.now()); };

    applyTheme();
    resize();
    run();
    window.addEventListener("resize", onResize);
    // The theme toggle flips data-theme on <html>; recolour when it does.
    const themeWatch = new MutationObserver(onTheme);
    themeWatch.observe(root, { attributes: true, attributeFilter: ["data-theme"] });
    motionQuery.addEventListener("change", run);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", onResize);
      themeWatch.disconnect();
      motionQuery.removeEventListener("change", run);
      // Free GPU memory but keep the context: React may mount again on this canvas.
      gl.deleteBuffer(buffer);
      gl.deleteProgram(prog);
    };
  }, []);

  return <canvas ref={ref} className="silk" aria-hidden="true" />;
}
