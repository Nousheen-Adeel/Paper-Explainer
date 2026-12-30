"use client";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { errText } from "@/lib/errors";
import { useI18n } from "@/lib/i18n";
import { XLANGS } from "@/lib/languages";
import type { Explain, Lang, Tri } from "@/lib/types";
import Icon from "./Icon";
import Paper, { type Mode } from "./Paper";

// Languages every result already carries. Roman Urdu lives only here (the top switch is just Urdu / English).
const BASE: [Lang, string][] = [["ur", "اردو"], ["ro", "Roman Urdu"], ["en", "English"]];

/** Everything shown after a paper is explained: paper, summary, key words, todo, listen button.
 *  The top switch is the language of the app's buttons; the "Read in" picker here is the language of the PAPER.
 *  It follows the top switch until the reader picks one (remembered on this device). Extra languages (Arabic,
 *  Chinese...) need `docId`: the backend translates the stored paper once. */
export default function ResultView({ doc: base, demo, docId }: { doc: Explain; demo?: boolean; docId?: number }) {
  const { t, lang } = useI18n();
  const [chosen, setChosen] = useState("");     // "" = follow the top switch
  const [xdoc, setXdoc] = useState<{ code: string; doc: Explain } | null>(null);
  const [busy, setBusy] = useState(false);
  const rl = chosen || lang;
  const x = xdoc?.code === rl ? XLANGS.find((l) => l.code === rl) : undefined;
  const read: Lang = BASE.some(([c]) => c === rl) ? (rl as Lang) : lang;   // base language while a translation loads
  const doc = x ? xdoc!.doc : base;
  const pick = (v: Tri) => (x ? v.ur : v[read] || v.en || v.ur);          // translations sit in the `ur` slot
  const readName = x ? x.label.replace(/ \(.*\)$/, "") : BASE.find(([c]) => c === read)![1];
  const [mode, setMode] = useState<Mode>("torch");
  const [open, setOpen] = useState<number | null>(null);
  const [say, setSay] = useState(-1);          // index of the sentence being read aloud
  const [msg, setMsg] = useState("");
  const speaking = say >= 0;
  const stopRef = useRef(false);

  const chooseLang = async (code: string, save = true) => {
    setMsg("");
    const extra = !BASE.some(([c]) => c === code);
    if (extra && !docId) return;                // samples have no stored copy to translate
    setChosen(code);
    if (save) try { localStorage.setItem("sn-read", code); } catch {}
    if (!extra || xdoc?.code === code) return;
    setBusy(true);
    try { setXdoc({ code, doc: await api<Explain>(`/documents/${docId}/translate`, { method: "POST", body: JSON.stringify({ lang: code }) }) }); }
    catch (e) { setChosen(""); setMsg(errText(t, e)); }
    finally { setBusy(false); }
  };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { try { const s = localStorage.getItem("sn-read"); if (s) chooseLang(s, false); } catch {} }, [docId]);

  // --- Listen: the browser's own free text-to-speech reads each summary sentence in turn.
  const speakAll = async () => {
    if (speaking) { stopRef.current = true; speechSynthesis.cancel(); setSay(-1); return; }
    if (!("speechSynthesis" in window)) { setMsg(t("no_voice")); return; }
    const code = x ? x.voice : read === "ur" ? "ur-PK" : read === "ro" ? "en-IN" : "en-US";
    // Chrome loads its (online) voices late: getVoices() is empty until "voiceschanged" fires, so wait for it.
    const all = await new Promise<SpeechSynthesisVoice[]>((ok) => {
      const now = speechSynthesis.getVoices();
      if (now.length) return ok(now);
      const done = () => ok(speechSynthesis.getVoices());
      speechSynthesis.addEventListener("voiceschanged", done, { once: true });
      setTimeout(done, 2000);
    });
    const norm = (v: SpeechSynthesisVoice) => v.lang.replace("_", "-").toLowerCase();   // Android says "ur_PK"
    const voice = all.find((v) => norm(v) === code.toLowerCase()) ?? all.find((v) => norm(v).startsWith(code.slice(0, 2).toLowerCase()));
    if ((x || read === "ur") && !voice) { setMsg(t("no_voice")); return; }
    setMsg(""); stopRef.current = false;
    const sentences = [...doc.summary.map(pick), pick(doc.todo.text)];
    const next = (i: number) => {
      if (stopRef.current || i >= sentences.length) { setSay(-1); return; }
      setSay(i);
      const u = new SpeechSynthesisUtterance(sentences[i]);
      u.lang = code; if (voice) u.voice = voice; u.rate = 0.9;
      u.onend = () => next(i + 1); u.onerror = () => setSay(-1);
      speechSynthesis.speak(u);
    };
    next(0);
  };
  useEffect(() => () => { stopRef.current = true; if (typeof speechSynthesis !== "undefined") speechSynthesis.cancel(); }, []);
  useEffect(() => { stopRef.current = true; if (typeof speechSynthesis !== "undefined") speechSynthesis.cancel(); setSay(-1); }, [rl, x]);

  const share = async () => {
    const text = `${pick(doc.title)}\n\n${doc.summary.map((s) => "• " + pick(s)).join("\n")}\n\n${pick(doc.todo.label)}: ${pick(doc.todo.text)}`;
    try { await navigator.clipboard.writeText(text); setMsg(t("copied")); } catch { setMsg(text); }
  };

  return (
    <div>
      <label className="xlang"><Icon n="letter" /><span>{t("read_in")}</span>
        <select value={busy ? read : rl} disabled={busy} onChange={(e) => chooseLang(e.target.value)}>
          {BASE.map(([c, label]) => <option key={c} value={c}>{label}</option>)}
          {docId !== undefined && XLANGS.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
        </select>
        {busy && <small>{t("translating")}</small>}
      </label>
      <div className="seg" role="tablist">
        {(["torch", "ur", "en"] as Mode[]).map((m) => (
          <button key={m} role="tab" aria-selected={mode === m} className={mode === m ? "on" : ""} onClick={() => setMode(m)}>{m === "ur" ? readName : t(m === "torch" ? "m_torch" : "m_en")}</button>
        ))}
      </div>
      {demo && <p className="badge">{t("demo_badge")}</p>}
      <div className="rgrid">
        <div>
          <Paper doc={doc} mode={mode} read={read} x={x} />
          <p className="tiny center">{t("torch_tip")}</p>
        </div>
        <div className="rcol" dir={(x ? x.rtl : read === "ur") ? "rtl" : "ltr"} lang={x ? x.code : read === "ro" ? "ur-Latn" : read}>
          <div className="card"><h2>{doc.doc_type === "book" ? (lang === "ur" ? "آسان لفظوں میں" : "In simple words") : t("summary")}</h2>
            <ul>{doc.summary.map((s, i) => <li key={i} className={say === i ? "say" : ""}>{pick(s)}</li>)}</ul>
          </div>
          {doc.terms.length > 0 && (
            <div className="card"><h2>{t("terms_t")}</h2>
              <div className="terms">{doc.terms.map((x, i) => <button key={i} className={"term" + (open === i ? " on" : "")} onClick={() => setOpen(open === i ? null : i)}>{pick(x.term)}</button>)}</div>
              {open !== null && <p className="tdef">{pick(doc.terms[open].meaning)}</p>}
            </div>
          )}
          <div className={"card todo" + (say === doc.summary.length ? " sayc" : "")}><h2>{pick(doc.todo.label)}</h2><p>{pick(doc.todo.text)}</p></div>
          {doc.caution && <div className="card caution"><p>{pick(doc.caution)}</p></div>}
          <div className="card lis">
            <button className="pl" onClick={speakAll} aria-label={t("listen")}><Icon n={speaking ? "pause" : "play"} fill /></button>
            <b>{speaking ? t("stop") : t("listen")}</b>
            <button className="btn ghost sm" onClick={share}><Icon n="letter" />{t("share")}</button>
          </div>
          {msg && <p className="tiny">{msg}</p>}
        </div>
      </div>
    </div>
  );
}
