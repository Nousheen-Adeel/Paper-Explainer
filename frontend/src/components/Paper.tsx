"use client";
// Draws a scanned paper from the API's `lines`. Every text cell holds TWO layers (original + translation).
// Mode decides what shows: "torch" reveals the translation under a moving light, "ur" shows only the translation,
// "en" only the original. The layout is identical in all modes because both layers share one grid cell.
import { createContext, useContext, useRef } from "react";
import { useI18n } from "@/lib/i18n";
import { useTorch } from "@/lib/useTorch";
import type { XLang } from "@/lib/languages";
import type { Cell, Explain, Lang, Line } from "@/lib/types";

export type Mode = "torch" | "ur" | "en";

// Papers printed in another language (Arabic, French...) carry the printed text in `o` and an English translation in `en`.
// Then the translation layer follows the reading language `read` (Urdu / Roman / English). For English papers `en` is
// the print and the translation layer is Urdu or Roman (or the same English text when the reader picked English).
// `x` = an extra language picked by the reader (Arabic, Chinese...): then the translation layer is always the `ur` slot,
// which the backend filled with that language.
const SrcCtx = createContext<{ src: string; foreign: boolean; rtl: boolean; read: Lang; x?: XLang }>({ src: "en", foreign: false, rtl: false, read: "ur" });
const RTL = ["ar", "ur", "fa", "he"];

function Tx({ o, en, ur, ro }: { o?: string | null; en: string; ur: string; ro: string }) {
  const { src, foreign, rtl, read, x } = useContext(SrcCtx);
  const orig = foreign ? (o ?? en) : en;
  const tr = x ? ur : read === "en" ? en : read === "ro" ? ro || ur : ur;
  const kind = x ? "x" : read;
  return (
    <span className="tx">
      <span className="en" dir={foreign && rtl ? "rtl" : "ltr"} lang={src}>{orig}</span>
      <span className="ur" data-tr={kind} {...(x && { dir: x.rtl ? "rtl" : "ltr", lang: x.code })}>{tr}</span>
    </span>
  );
}
const C = ({ c }: { c: Cell }) => <Tx o={c.o} en={c.en} ur={c.ur} ro={c.ro} />;

function Row({ l }: { l: Line }) {
  switch (l.t) {
    case "head":
      return <div className="ph1"><div className="big"><Tx o={l.o} en={l.en!} ur={l.ur!} ro={l.ro!} /></div><span className="stamp">SAMPLE</span></div>;
    case "kv":
    case "total":
      return (
        <div className={"kv " + (l.t === "total" ? "tt" : "")}>
          <div className="k"><Tx o={l.o} en={l.en!} ur={l.ur!} ro={l.ro!} /></div>
          <div className="v"><Tx o={l.vo} en={l.ven ?? ""} ur={l.vur ?? l.ven ?? ""} ro={l.vro ?? l.ven ?? ""} /></div>
        </div>
      );
    case "para":
      return <div className="para"><Tx o={l.o} en={l.en!} ur={l.ur!} ro={l.ro!} /></div>;
    case "eq":
      return <div className="eq"><Tx o={l.o} en={l.en!} ur={l.ur!} ro={l.ro!} /></div>;
    case "th":
    case "row":
      return (
        <div className={"lab " + (l.t === "th" ? "h" : "") + (l.flag ? " flag" : "")} style={{ gridTemplateColumns: `repeat(${l.cols!.length}, 1fr)` }}>
          {l.cols!.map((c, i) => <div key={i}><C c={c} /></div>)}
        </div>
      );
  }
}

export default function Paper({ doc, mode, serif, read, x }: { doc: Explain; mode: Mode; serif?: boolean; read?: Lang; x?: XLang }) {
  const { lang } = useI18n();   // no reading language given (landing demo): the torch reveals Urdu, as before
  const ref = useRef<HTMLDivElement>(null);
  useTorch(ref, mode === "torch");
  const src = doc.src ?? "en";
  return (
    <SrcCtx.Provider value={{ src, foreign: src !== "en", rtl: RTL.includes(src), read: read ?? (lang === "en" ? "ur" : lang), x }}>
    <div ref={ref} className={"paper" + (serif || doc.doc_type === "book" ? " serif" : "")} data-m={mode}>
      <div className="beam" />
      {doc.lines.map((l, i) => <Row key={i} l={l} />)}
    </div>
    </SrcCtx.Provider>
  );
}
