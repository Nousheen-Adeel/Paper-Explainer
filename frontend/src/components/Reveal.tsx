"use client";
import { useEffect, useRef, type ReactNode } from "react";

/** Fades a section in when it scrolls into view. Content is always in the HTML (nothing is lazy-loaded). */
export default function Reveal({ children, id, className = "" }: { children: ReactNode; id?: string; className?: string }) {
  const ref = useRef<HTMLElement>(null);
  useEffect(() => {
    const el = ref.current!;
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { el.classList.add("in"); io.disconnect(); } }, { threshold: 0.1 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return <section ref={ref} id={id} className={"reveal " + className}>{children}</section>;
}
