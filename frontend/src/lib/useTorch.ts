"use client";
// The torch effect: a light circle follows the pointer; where it passes, the translation shows through.
// PERFORMANCE: each text cell's offset inside the paper is measured ONCE (and again only on resize / font load).
// After that, every frame writes just two CSS variables (--px, --py) on the paper and CSS does the rest.
// (The first version read every cell's position on every frame, which forced a full re-layout 60 times a second.)
import { useEffect, type RefObject } from "react";

export function useTorch(ref: RefObject<HTMLDivElement>, active: boolean) {
  useEffect(() => {
    const el = ref.current;
    if (!el || !active) return;
    let user = false, timer: ReturnType<typeof setTimeout>, raf = 0, visible = true, last = 0, w = 0, h = 0;
    const phase = Math.random() * 3000;
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;   // respect the OS "reduce motion" setting

    const measure = () => {
      const box = el.getBoundingClientRect();
      w = box.width; h = box.height;
      el.querySelectorAll<HTMLElement>(".tx").forEach((c) => {
        const r = c.getBoundingClientRect();
        c.style.setProperty("--ox", r.left - box.left + "px");
        c.style.setProperty("--oy", r.top - box.top + "px");
      });
    };
    const move = (x: number, y: number) => { el.style.setProperty("--px", x + "px"); el.style.setProperty("--py", y + "px"); };

    const onMove = (e: PointerEvent) => { user = true; clearTimeout(timer); const b = el.getBoundingClientRect(); move(e.clientX - b.left, e.clientY - b.top); };
    const onLeave = () => { clearTimeout(timer); timer = setTimeout(() => (user = false), 2200); };
    const io = new IntersectionObserver(([e]) => (visible = e.isIntersecting));
    io.observe(el);
    const ro = new ResizeObserver(measure);             // layout changed (rotate phone, language switch): measure again
    ro.observe(el);
    document.fonts?.ready.then(measure);                // web fonts change text sizes: measure after they load
    measure();

    const loop = (t: number) => {
      raf = requestAnimationFrame(loop);
      if (user || !visible || document.hidden || t - last < 33) return;   // idle wander runs at ~30 fps, not 60
      last = t;
      const a = t * 0.00028 + phase;                         // slower and a smaller path: calm, not restless
      move(w * (0.5 + 0.3 * Math.sin(a)), h * (0.5 + 0.3 * Math.sin(a * 1.37 + 1)));
    };
    if (still) move(w * 0.5, h * 0.4); else raf = requestAnimationFrame(loop);
    el.addEventListener("pointermove", onMove);
    el.addEventListener("pointerdown", onMove);
    el.addEventListener("pointerleave", onLeave);
    return () => { cancelAnimationFrame(raf); io.disconnect(); ro.disconnect(); clearTimeout(timer); el.removeEventListener("pointermove", onMove); el.removeEventListener("pointerdown", onMove); el.removeEventListener("pointerleave", onLeave); };
  }, [ref, active]);
}
