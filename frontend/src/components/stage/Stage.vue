<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import { blinkConfig, eyeTrackingConfig, stageCharacters } from "./stageConfig";

const props = defineProps<{
  shy: boolean;
}>();

const root = ref<HTMLElement | null>(null);

type EyeGeom = {
  eye: Element;
  cx: number;
  cy: number;
  rx: number;
  ry: number;
};

let eyes: Element[] = [];
let pupils: HTMLElement[] = [];
let chars: HTMLElement[] = [];
let wraps: HTMLElement[] = [];

let eyeGeom: EyeGeom[] = [];
let rafId = 0;
let blinkTimeouts: number[] = [];
let paused = false;

let pointer = { x: window.innerWidth * 0.5, y: window.innerHeight * 0.4 };
let target = { x: pointer.x, y: pointer.y };
let hasPointer = false;

type WrapMotion = { mx: number; my: number; rz: number };
const wrapMotion: WrapMotion[] = [];

const drag = {
  active: false,
  el: null as HTMLElement | null,
  startPx: 0,
  startPy: 0,
  startX: 0,
  startY: 0
};

function computeEyeGeometry() {
  eyeGeom = eyes.map((eye) => {
    const r = (eye as HTMLElement).getBoundingClientRect();
    const rx = r.width * 0.5 - eyeTrackingConfig.pupilMargin;
    const ry = r.height * 0.5 - eyeTrackingConfig.pupilMargin;
    return {
      eye,
      cx: r.left + r.width * 0.5,
      cy: r.top + r.height * 0.5,
      rx: Math.max(2, rx),
      ry: Math.max(2, ry)
    };
  });
}

function clampToEllipse(dx: number, dy: number, rx: number, ry: number) {
  const nx = dx / rx;
  const ny = dy / ry;
  const d2 = nx * nx + ny * ny;
  if (d2 <= 1) return { x: dx, y: dy };
  const s = 1 / Math.sqrt(d2);
  return { x: dx * s, y: dy * s };
}

function setTargetToPointer(x: number, y: number) {
  target.x = x;
  target.y = y;
}

function getFallbackTargetForEye(g: EyeGeom) {
  return { x: g.cx, y: g.cy };
}

const pupilState: Array<{ ox: number; oy: number }> = [];

function startTick() {
  pupilState.length = eyeGeom.length;
  for (let i = 0; i < eyeGeom.length; i++) pupilState[i] = { ox: 0, oy: 0 };

  wrapMotion.length = wraps.length;
  for (let i = 0; i < wraps.length; i++) wrapMotion[i] = { mx: 0, my: 0, rz: 0 };

  const tick = () => {
    if (paused) {
      rafId = window.requestAnimationFrame(tick);
      return;
    }
    if (eyeGeom.length !== eyes.length) computeEyeGeometry();

    // Parallax follow for blocks (skip while dragging)
    const host = root.value;
    if (host && wraps.length && !drag.active) {
      const stageEl = host.querySelector(".stage") as HTMLElement | null;
      if (stageEl) {
        const r = stageEl.getBoundingClientRect();
        const cx = r.left + r.width * 0.5;
        const cy = r.top + r.height * 0.5;
        const tx = (hasPointer ? target.x : cx) - cx;
        const ty = (hasPointer ? target.y : cy) - cy;
        const nx = r.width > 0 ? Math.max(-1, Math.min(1, tx / (r.width * 0.5))) : 0;
        const ny = r.height > 0 ? Math.max(-1, Math.min(1, ty / (r.height * 0.5))) : 0;
        const base = 22;

        for (let i = 0; i < wraps.length; i++) {
          const w = wraps[i];
          const s = wrapMotion[i];
          if (!w || !s) continue;

          const depth = parseFloat(getComputedStyle(w).getPropertyValue("--depth")) || 1;
          const txp = nx * base * depth;
          const typ = ny * base * depth;
          const trz = nx * 2.4 * depth;

          s.mx += (txp - s.mx) * 0.08;
          s.my += (typ - s.my) * 0.08;
          s.rz += (trz - s.rz) * 0.08;

          w.style.setProperty("--mx", `${s.mx.toFixed(2)}px`);
          w.style.setProperty("--my", `${s.my.toFixed(2)}px`);
          w.style.setProperty("--rz", `${s.rz.toFixed(2)}deg`);
        }
      }
    }

    for (let i = 0; i < eyeGeom.length; i++) {
      const g = eyeGeom[i];
      const p = pupils[i];
      const s = pupilState[i];
      if (!p || !s) continue;

      const t = hasPointer ? target : getFallbackTargetForEye(g);

      const dx = t.x - g.cx;
      const dy = t.y - g.cy;

      const rawX = dx * eyeTrackingConfig.sensitivity;
      const rawY = dy * eyeTrackingConfig.sensitivity;
      const clamped = clampToEllipse(rawX, rawY, g.rx, g.ry);

      s.ox += (clamped.x - s.ox) * eyeTrackingConfig.followEase;
      s.oy += (clamped.y - s.oy) * eyeTrackingConfig.followEase;

      p.style.transform = `translate(calc(-50% + ${s.ox}px), calc(-50% + ${s.oy}px))`;
    }

    rafId = window.requestAnimationFrame(tick);
  };

  rafId = window.requestAnimationFrame(tick);
}

function scheduleBlink(charEl: HTMLElement) {
  const charEyes = Array.from(charEl.querySelectorAll("[data-eye]"));
  const min = blinkConfig.minDelayMs;
  const max = blinkConfig.maxDelayMs;
  const nextIn = Math.floor(min + Math.random() * (max - min));

  const t1 = window.setTimeout(() => {
    charEyes.forEach((e) => e.classList.add("blinking"));
    const t2 = window.setTimeout(() => {
      charEyes.forEach((e) => e.classList.remove("blinking"));
      scheduleBlink(charEl);
    }, blinkConfig.closeMs);
    blinkTimeouts.push(t2);
  }, nextIn);

  blinkTimeouts.push(t1);
}

function refreshDomCache() {
  const el = root.value;
  if (!el) return;
  eyes = Array.from(el.querySelectorAll("[data-eye]"));
  pupils = Array.from(el.querySelectorAll("[data-pupil]")) as HTMLElement[];
  chars = Array.from(el.querySelectorAll("[data-char]")) as HTMLElement[];
  wraps = Array.from(el.querySelectorAll(".char-wrap")) as HTMLElement[];
}

function applyShyClass(on: boolean) {
  chars.forEach((c) => c.classList.toggle("shy", !!on));
}

let onPointerMove: ((e: PointerEvent) => void) | null = null;
let onLeave: (() => void) | null = null;
let onBlur: (() => void) | null = null;
let onResize: (() => void) | null = null;
let onScroll: (() => void) | null = null;
let onVisibility: (() => void) | null = null;
let onStagePointerDown: ((e: PointerEvent) => void) | null = null;
let onStagePointerMove: ((e: PointerEvent) => void) | null = null;
let onStagePointerUp: ((e: PointerEvent) => void) | null = null;

onMounted(() => {
  refreshDomCache();
  computeEyeGeometry();
  startTick();

  chars.forEach(scheduleBlink);
  applyShyClass(props.shy);

  onPointerMove = (e: PointerEvent) => {
    hasPointer = true;
    pointer.x = e.clientX;
    pointer.y = e.clientY;
    setTargetToPointer(pointer.x, pointer.y);
  };
  window.addEventListener("pointermove", onPointerMove, { passive: true });

  onLeave = () => {
    hasPointer = false;
  };
  window.addEventListener("mouseleave", onLeave);

  onBlur = () => {
    hasPointer = false;
  };
  window.addEventListener("blur", onBlur);

  onResize = () => {
    computeEyeGeometry();
  };
  window.addEventListener("resize", onResize);

  onScroll = () => {
    window.requestAnimationFrame(computeEyeGeometry);
  };
  window.addEventListener("scroll", onScroll, { passive: true });

  onVisibility = () => {
    paused = document.visibilityState !== "visible";
  };
  document.addEventListener("visibilitychange", onVisibility);

  // Drag blocks to reposition (enterprise but playful interaction)
  const host = root.value;
  const stageEl = host?.querySelector(".stage") as HTMLElement | null;
  if (stageEl) {
    stageEl.style.touchAction = "none";

    onStagePointerDown = (e: PointerEvent) => {
      const targetEl = e.target as HTMLElement | null;
      const wrap = targetEl?.closest?.(".char-wrap") as HTMLElement | null;
      if (!wrap) return;
      const r = stageEl.getBoundingClientRect();
      if (!r.width || !r.height) return;
      drag.active = true;
      drag.el = wrap;
      drag.startPx = e.clientX;
      drag.startPy = e.clientY;
      drag.startX = parseFloat(getComputedStyle(wrap).getPropertyValue("--x")) || 50;
      drag.startY = parseFloat(getComputedStyle(wrap).getPropertyValue("--y")) || 50;
      wrap.classList.add("dragging");
      (wrap as any).setPointerCapture?.(e.pointerId);
      e.preventDefault();
    };

    onStagePointerMove = (e: PointerEvent) => {
      if (!drag.active || !drag.el) return;
      const r = stageEl.getBoundingClientRect();
      const dx = e.clientX - drag.startPx;
      const dy = e.clientY - drag.startPy;
      const px = r.width > 0 ? (dx / r.width) * 100 : 0;
      const py = r.height > 0 ? (dy / r.height) * 100 : 0;
      const nx = Math.max(8, Math.min(92, drag.startX + px));
      const ny = Math.max(10, Math.min(92, drag.startY + py));
      drag.el.style.setProperty("--x", `${nx.toFixed(2)}%`);
      drag.el.style.setProperty("--y", `${ny.toFixed(2)}%`);
    };

    onStagePointerUp = (e: PointerEvent) => {
      if (!drag.active) return;
      drag.active = false;
      if (drag.el) drag.el.classList.remove("dragging");
      drag.el = null;
      e.preventDefault();
    };

    stageEl.addEventListener("pointerdown", onStagePointerDown);
    stageEl.addEventListener("pointermove", onStagePointerMove);
    stageEl.addEventListener("pointerup", onStagePointerUp);
    stageEl.addEventListener("pointercancel", onStagePointerUp);
  }
});

watch(
  () => props.shy,
  (v) => applyShyClass(v)
);

onBeforeUnmount(() => {
  if (rafId) window.cancelAnimationFrame(rafId);
  blinkTimeouts.forEach((t) => window.clearTimeout(t));
  blinkTimeouts = [];

  if (onPointerMove) window.removeEventListener("pointermove", onPointerMove);
  if (onLeave) window.removeEventListener("mouseleave", onLeave);
  if (onBlur) window.removeEventListener("blur", onBlur);
  if (onResize) window.removeEventListener("resize", onResize);
  if (onScroll) window.removeEventListener("scroll", onScroll);
  if (onVisibility) document.removeEventListener("visibilitychange", onVisibility);

  const host = root.value;
  const stageEl = host?.querySelector(".stage") as HTMLElement | null;
  if (stageEl && onStagePointerDown && onStagePointerMove && onStagePointerUp) {
    stageEl.removeEventListener("pointerdown", onStagePointerDown);
    stageEl.removeEventListener("pointermove", onStagePointerMove);
    stageEl.removeEventListener("pointerup", onStagePointerUp);
    stageEl.removeEventListener("pointercancel", onStagePointerUp);
  }
});
</script>

<template>
  <div ref="root" class="leftWrap">
    <div class="stage" aria-label="动效展示区">
      <div class="stage-title">
        <div></div>
      </div>

      <div class="characters" id="characters">
        <div
          v-for="c in stageCharacters"
          :key="c.role"
          class="char-wrap"
          :data-role="c.role"
          :style="c.cssVars"
        >
          <div class="char" data-char :style="{ '--charColor': c.charColor }" :aria-label="c.ariaLabel">
            <div class="hands" aria-hidden="true">
              <div class="hand left"></div>
              <div class="hand right"></div>
            </div>

            <div class="face" aria-hidden="true">
              <div class="eyes">
                <div class="eye" data-eye>
                  <div class="pupil" data-pupil><span class="shine"></span></div>
                </div>
                <div class="eye" data-eye>
                  <div class="pupil" data-pupil><span class="shine"></span></div>
                </div>
              </div>
              <div class="mouth"></div>
            </div>
          </div>
        </div>
      </div>

      <div class="stage-footer"></div>
    </div>
  </div>
</template>

<style scoped>
.leftWrap{
  height:100%;
  width:100%;
}

/* =========================
   Left: Character Stage (1:1 with original demo)
   ========================= */
.stage{
  position:relative;
  height:100%;
  width:100%;
  border-radius: 0;
  border: none;
  box-shadow: none;
  padding: clamp(14px, 2.6vw, 26px);
  overflow:hidden;
  isolation:isolate;
  background:
    radial-gradient(900px 640px at 46% 54%, rgba(56,189,248,.16), transparent 62%),
    radial-gradient(760px 520px at 14% 26%, rgba(167,139,250,.14), transparent 66%),
    radial-gradient(760px 560px at 86% 74%, rgba(52,211,153,.10), transparent 70%),
    linear-gradient(180deg, #070b16 0%, #0b1224 55%, #070b16 100%);
}

.stage::before{
  content:"";
  position:absolute;
  inset:0;
  pointer-events:none;
  background:
    radial-gradient(1200px 900px at 50% 55%, transparent 56%, rgba(2,6,23,.72) 100%),
    linear-gradient(90deg, rgba(255,255,255,.035) 1px, transparent 1px),
    linear-gradient(180deg, rgba(255,255,255,.028) 1px, transparent 1px);
  background-size: auto, 44px 44px, 44px 44px;
  z-index:0;
}

.stage::after{
  content:"";
  position:absolute;
  left: 50%;
  top: 74%;
  width: min(520px, 92vw);
  height: 190px;
  transform: translateX(-50%);
  background: radial-gradient(closest-side, rgba(2,6,23,.72), transparent 70%);
  filter: blur(12px);
  opacity:.28;
  pointer-events:none;
  z-index:0;
}

.stage-title{
  position:relative;
  z-index:2;
  display:flex;
  align-items:flex-start;
  justify-content:space-between;
  gap:12px;
  max-width: 560px;
  margin-bottom: 10px;
}

.characters{
  position:absolute;
  inset:0;
  z-index:1;
  pointer-events:auto;
}

.char-wrap{
  position:absolute;
  left: var(--x);
  top: var(--y);
  z-index: var(--z, 1);
  pointer-events:auto;
  cursor: grab;
  user-select:none;
  will-change: transform;
  animation: floaty var(--floatDur) ease-in-out infinite;
  animation-delay: var(--floatDelay);
  filter: var(--fx, none);
}

.char-wrap.dragging{
  cursor: grabbing;
  animation-play-state: paused;
}

@keyframes floaty{
  0%{
    transform: translate3d(calc(-50% + var(--mx, 0px)), calc(-50% + var(--my, 0px)), 0)
      scale(var(--scale, 1))
      rotateZ(var(--rz, 0deg));
  }
  50%{
    transform: translate3d(
        calc(-50% + var(--mx, 0px)),
        calc(-50% + var(--my, 0px) - var(--floatAmp, 8px)),
        0
      )
      scale(var(--scale, 1))
      rotateZ(var(--rz, 0deg));
  }
  100%{
    transform: translate3d(calc(-50% + var(--mx, 0px)), calc(-50% + var(--my, 0px)), 0)
      scale(var(--scale, 1))
      rotateZ(var(--rz, 0deg));
  }
}

.char{
  width: 132px;
  aspect-ratio: 1/1;
  border-radius: 22px;
  background:
    radial-gradient(140px 140px at 18% 18%, rgba(255,255,255,.18), transparent 62%),
    radial-gradient(140px 140px at 70% 72%, rgba(255,255,255,.08), transparent 64%),
    linear-gradient(180deg, rgba(255,255,255,.10), rgba(255,255,255,.06));
  border: 1px solid rgba(255,255,255,.10);
  box-shadow: var(--charShadow, 0 16px 32px rgba(15,23,42,.14));
  position:relative;
  display:flex;
  align-items:center;
  justify-content:center;
  overflow:hidden;
  transform: translateZ(0);
}

.char{
  position:relative;
}

.char .face{
  pointer-events:none;
}

.char::after{
  animation: pulseGlow 4.8s ease-in-out infinite;
  animation-delay: var(--pulseDelay, 0s);
}

@keyframes pulseGlow{
  0%   { opacity: .55; filter: blur(0px); }
  45%  { opacity: .95; filter: blur(.4px); }
  100% { opacity: .55; filter: blur(0px); }
}
.char::before{
  content:"";
  position:absolute;
  inset: 0;
  background:
    radial-gradient(220px 160px at 50% 12%, var(--charColor), transparent 62%),
    radial-gradient(220px 160px at 50% 112%, rgba(255,255,255,.10), transparent 62%);
  pointer-events:none;
  opacity:.18;
}

.char::after{
  content:"";
  position:absolute;
  inset:-2px;
  border-radius:22px;
  background: radial-gradient(180px 180px at 30% 20%, rgba(255,255,255,.20), transparent 58%);
  pointer-events:none;
  opacity:.9;
}

.face{
  position:absolute;
  inset:0;
  display:flex;
  align-items:center;
  justify-content:center;
  flex-direction:column;
  gap: 10px;
}

.eyes{
  display:flex;
  gap: 12px;
  align-items:center;
  justify-content:center;
}

.eye{
  width: 28px;
  height: 28px;
  border-radius: 999px;
  background: rgba(2,6,23,.55);
  border: 1px solid rgba(255,255,255,.16);
  position:relative;
  box-shadow:
    inset 0 0 0 1px rgba(255,255,255,.05),
    0 10px 20px rgba(2,6,23,.35);
  overflow:hidden;
}

.pupil{
  width: 12px;
  height: 12px;
  border-radius: 999px;
  background: radial-gradient(closest-side, rgba(255,255,255,.92), rgba(255,255,255,.38));
  position:absolute;
  left: 50%;
  top: 50%;
  transform: translate(-50%, -50%);
  will-change: transform;
}

.shine{
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--charColor);
  position:absolute;
  left: 58%;
  top: 42%;
  pointer-events:none;
}

.mouth{
  display:none;
}

.mouth::after{ display:none; }

.eye.blinking{
  animation: blink 140ms ease-in-out 1;
}
@keyframes blink{
  0%   { transform: scaleY(1); }
  50%  { transform: scaleY(0.08); }
  100% { transform: scaleY(1); }
}

.hands{
  display:none;
}

.hand{
  position:absolute;
  top: 58px;
  width: 56px;
  height: 28px;
  border-radius: 999px;
  background: rgba(255,255,255,.42);
  border:1px solid rgba(15,23,42,.10);
  box-shadow: 0 10px 18px rgba(15,23,42,.08);
  backdrop-filter: blur(6px);
}
.hand.left{ left: 18px; transform: rotate(-18deg); }
.hand.right{ right: 18px; transform: rotate(18deg); }

.char.shy .hands{ display:none; }
.char.shy .mouth{ display:none; }

.stage-footer{
  position:absolute;
  left: clamp(18px, 3.2vw, 34px);
  bottom: clamp(16px, 3.0vw, 26px);
  z-index:2;
}

@media (prefers-reduced-motion: reduce){
  .char-wrap{ animation: none !important; }
  .pupil{ transition:none !important; }
}

@media (max-width: 980px){
  .char{
    width: 120px;
    border-radius: 20px;
  }
}
</style>

