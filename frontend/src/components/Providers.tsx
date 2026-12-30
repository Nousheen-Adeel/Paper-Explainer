"use client";
import { useEffect, type ReactNode } from "react";
import Lenis from "lenis";
import { AuthProvider } from "@/lib/auth";
import { I18nProvider } from "@/lib/i18n";
import Chrome from "./Chrome";

/** Smooth, inertial scrolling for the whole site (Lenis). Skipped when the user asked for reduced motion. */
function SmoothScroll() {
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const lenis = new Lenis({ lerp: 0.09, wheelMultiplier: 0.95 });
    let raf = 0;
    const loop = (t: number) => { lenis.raf(t); raf = requestAnimationFrame(loop); };
    raf = requestAnimationFrame(loop);
    return () => { cancelAnimationFrame(raf); lenis.destroy(); };
  }, []);
  return null;
}

export default function Providers({ children }: { children: ReactNode }) {
  useEffect(() => {
    try { const th = localStorage.getItem("sn-th"); if (th) document.documentElement.dataset.th = th; } catch {}
  }, []);
  return (
    <I18nProvider>
      <AuthProvider>
        <SmoothScroll />
        <Chrome />
        {children}
      </AuthProvider>
    </I18nProvider>
  );
}
