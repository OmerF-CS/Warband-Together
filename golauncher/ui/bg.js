"use strict";
// The picture behind the launcher in motion: banners in the wind, drifting clouds and mist, dust.
// One WebGL quad over bg.jpg at 30 frames a second. It sleeps when it is switched off, when the window is
// hidden and while the game runs. Without WebGL the still picture of style.css stays.
const Bg = (() => {
  const VS = `attribute vec2 p; varying vec2 v; void main() { v = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }`;
  const FS = `precision highp float;
varying vec2 v; uniform sampler2D img; uniform float t; uniform vec4 fit;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
// a small pennon on the castle: pole x, middle y, length to the left, half height, in the pixels of the picture
vec2 flag(vec2 q, vec4 f, float a, float s) {
  float u = (f.x - q.x) / f.z;
  float m = smoothstep(.02, .22, u) * (1. - smoothstep(1.03, 1.3, u)) * (1. - smoothstep(f.w, f.w * 1.9, abs(q.y - f.y)));
  float w = u * 7. - t * s + f.x;
  return m * vec2(a * .35 * cos(w * .9), a * (.35 + .65 * u) * sin(w));
}
// a banner hangs from its crossbar: top (x, y), foot (x, y); half width; the wind runs down the cloth
vec2 cloth(vec2 q, vec4 f, float half_w, float a, float s) {
  float u = (q.y - f.y) / (f.w - f.y), x = q.x - mix(f.x, f.z, u);
  float m = smoothstep(.0, .35, u) * (1. - smoothstep(1.0, 1.16, u)) * (1. - .55 * smoothstep(.7, 1., u)) * (1. - smoothstep(half_w, half_w * 1.5, abs(x)));
  float w = u * 5.5 - t * s + f.x + x / half_w * .8;
  return m * vec2(a * u * sin(w), a * .30 * cos(w * 1.1) * (.4 + .6 * x / half_w));
}
void main() {
  vec2 q = vec2(v.x * fit.x + fit.z, (1. - v.y) * fit.y + fit.w);   // picture pixels
  float g = .75 + .25 * sin(t * .7) + .2 * sin(t * 1.9);            // gusts
  vec2 d = cloth(q, vec4(262., 585., 207., 832.), 72., 9. * g, 2.7) + cloth(q, vec4(616., 502., 585., 774.), 78., 9. * g, 2.4)
         + cloth(q, vec4(1023., 436., 1017., 730.), 84., 9. * g, 2.2) + cloth(q, vec4(1347., 516., 1350., 772.), 76., 9. * g, 2.5)
         + cloth(q, vec4(1583., 628., 1596., 847.), 64., 8. * g, 2.8)
         + flag(q, vec4(1021., 365., 46., 11.), 3. * g, 5.5) + flag(q, vec4(1144., 291., 38., 9.), 3. * g, 5.1)
         + flag(q, vec4(1229., 271., 38., 9.), 3. * g, 5.9) + flag(q, vec4(1530., 381., 42., 10.), 3. * g, 5.3);
  // clouds: two copies of the sky slide on and take turns
  float sky = 1. - smoothstep(300., 430., q.y);
  sky *= 1. - smoothstep(880., 1000., q.x) * (1. - smoothstep(1570., 1690., q.x)) * smoothstep(150., 240., q.y);
  float a = fract(t / 46.), b = fract(a + .5);
  vec2 c = q + d;
  vec3 one = texture2D(img, (c + vec2((a - .5) * -190. * sky, 0.)) / vec2(1920., 1080.)).rgb;
  vec3 two = texture2D(img, (c + vec2((b - .5) * -190. * sky, 0.)) / vec2(1920., 1080.)).rgb;
  vec3 col = mix(one, two, abs(a * 2. - 1.));
  // evening light and mist over the plain
  float sun = exp(-pow(distance(q * vec2(.66, 1.25), vec2(1536., 648.) * vec2(.66, 1.25)) / 300., 1.4));
  col += sun * vec3(.10, .062, .026) * (.5 * sin(t * .43) + .5 * noise(vec2(t * .8, 3.)));
  float n = noise(vec2(q.x * .0042 - t * .05, q.y * .017)) * .6 + noise(vec2(q.x * .011 - t * .09, q.y * .03 + 7.)) * .4;
  float lum = dot(col, vec3(.3, .6, .1));
  col += vec3(.62, .45, .30) * exp(-pow((q.y - 800.) / 52., 2.)) * smoothstep(.38, .95, n) * .30 * smoothstep(.09, .2, lum);
  // dust of the hooves floats in the low sun
  for (int i = 0; i < 18; i++) {
    float k = float(i), life = 9. + 7. * hash(vec2(k, 1.)), h = t / life + hash(vec2(k, 2.)), f = fract(h), r = hash(vec2(k, floor(h)));
    vec2 s = vec2(120. + 1650. * r + 26. * sin(t * .9 + k * 2.) + f * 90., 960. - f * (330. + 170. * hash(vec2(k, 4.))));
    float z = 1.1 + 1.5 * hash(vec2(k, 5.));
    col += vec3(.75, .52, .28) * exp(-dot(q - s, q - s) / (z * z * 1.6)) * sin(3.1416 * f) * (.6 + .4 * sin(t * 7. + k));
  }
  gl_FragColor = vec4(col, 1.);
}`;
  let gl, uT, uFit, canvas, ready = false, on = true, busy = false, timer = 0, clock = 0, last = 0;

  function program() {
    const make = (type, src) => {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      return s;
    };
    const p = gl.createProgram();
    gl.attachShader(p, make(gl.VERTEX_SHADER, VS)); gl.attachShader(p, make(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    gl.useProgram(p);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const at = gl.getAttribLocation(p, "p"); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);
    uT = gl.getUniformLocation(p, "t"); uFit = gl.getUniformLocation(p, "fit");
  }
  function texture(img) {
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, img);
    for (const [k, w] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, w);
  }
  function size() { // the same crop as "28% 0 / cover" of the still picture
    const w = canvas.clientWidth, h = canvas.clientHeight, dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); }
    const k = Math.max(w / 1920, h / 1080);
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.uniform4f(uFit, w / k, h / k, (1920 - w / k) * .28, 0);
  }
  function draw(at) { size(); gl.uniform1f(uT, at); gl.drawArrays(gl.TRIANGLES, 0, 3); }
  function frame() {
    timer = 0;
    if (!moving()) return;
    const now = performance.now();
    clock += Math.min(now - last, 100) / 1000; last = now;
    draw(clock);
    timer = setTimeout(() => requestAnimationFrame(frame), 24);
  }
  const moving = () => ready && on && !busy && !document.hidden;
  function update() {
    if (canvas) canvas.hidden = !(ready && on);
    if (moving() && !timer) { last = performance.now(); timer = 1; requestAnimationFrame(frame); }
  }
  function start(node, img) {
    canvas = node;
    canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); ready = false; update(); });
    document.addEventListener("visibilitychange", update);
    img.onload = () => {
      try {
        gl = canvas.getContext("webgl", { alpha: false, antialias: false, powerPreference: "low-power" });
        if (!gl) return;
        program(); texture(img); ready = true;
      } catch (e) { console.warn("background:", e.message); }
      update();
    };
    img.src = "bg.jpg";
  }
  return { start, draw, set(move, pause) { if (move !== on || pause !== busy) { on = move; busy = pause; update(); } }, get ready() { return ready; } };
})();
