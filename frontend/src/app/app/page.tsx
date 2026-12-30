"use client";
// The signed-in home: upload a paper, see this month's quota, open earlier papers.
import { shrinkImage } from "@/lib/shrink";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import Icon from "@/components/Icon";
import OwnKey from "@/components/OwnKey";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import type { DocItem, DocOut } from "@/lib/types";
import { errText } from "@/lib/errors";

export default function Dashboard() {
  const { t, lang } = useI18n();
  const { user, ready } = useAuth();
  const router = useRouter();
  const input = useRef<HTMLInputElement>(null);
  const [docs, setDocs] = useState<DocItem[]>([]);
  const [quota, setQuota] = useState({ used: 0, limit: 0 });
  const [over, setOver] = useState(false);
  const [step, setStep] = useState(0);        // 0 = idle, 1..3 = processing animation
  const [err, setErr] = useState("");

  const load = useCallback(async () => {
    const [d, q] = await Promise.all([api<DocItem[]>("/documents"), api<{ used: number; limit: number }>("/documents/quota")]);
    setDocs(d); setQuota(q);
  }, []);
  useEffect(() => { if (ready && !user) router.replace("/login"); else if (user) load().catch(() => {}); }, [ready, user, router, load]);

  const send = async (file: File) => {
    setErr(""); setStep(1);
    const timers = [setTimeout(() => setStep(2), 1500), setTimeout(() => setStep(3), 3500)];   // purely cosmetic progress
    try {
      const small = await shrinkImage(file);
      const fd = new FormData(); fd.append("file", small);
      const doc = await api<DocOut>("/documents", { method: "POST", body: fd });
      router.push(`/app/doc/${doc.id}`);
    } catch (x) {
      setErr(errText(t, x)); setStep(0);
      // limit reached / AI busy / bad own key: bring the "use your own key" card into view
      if (x instanceof ApiError && ["quota_exceeded", "ai_busy", "own_key_invalid"].includes(x.code))
        document.getElementById("ownkey")?.scrollIntoView({ behavior: "smooth", block: "center" });
    } finally { timers.forEach(clearTimeout); }
  };
  const remove = async (id: number) => { try { await api(`/documents/${id}`, { method: "DELETE" }); await load(); } catch (x) { setErr(errText(t, x)); } };

  if (!user) return <main className="wrap" style={{ paddingTop: 90 }}><p className="center">{t("loading")}</p></main>;
  const pct = quota.limit ? Math.min(100, (quota.used / quota.limit) * 100) : 0;

  return (
    <main className="wrap page-in" style={{ maxWidth: 760 }}>
      <div className="top"><h1 className="pgt">{t("up_title")}</h1></div>
      <div className={"drop" + (over ? " over" : "")} role="button" tabIndex={0}
        onClick={() => input.current?.click()} onKeyDown={(e) => e.key === "Enter" && input.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); const f = e.dataTransfer.files[0]; if (f) send(f); }}>
        {/* capture="environment" opens the phone's back camera directly */}
        <input ref={input} type="file" accept="image/jpeg,image/png,image/webp" capture="environment" hidden onChange={(e) => e.target.files?.[0] && send(e.target.files[0])} />
        <div className="ic"><Icon n="up" /></div>
        <b>{t("drop_t")}</b><span>{t("drop_s")}</span>
      </div>
      {err && <p className="err" role="alert">{err}</p>}

      <div className="quota"><span>{t("quota_t")}: {quota.used} / {quota.limit}</span><div className="bar"><i style={{ width: pct + "%" }} /></div></div>
      <OwnKey id="ownkey" />

      <div className="or">{t("or_samples")}</div>
      <div className="samples">
        <Link className="sm" href="/try/bill"><Icon n="bolt" />{t("sm_bill")}</Link>
        <Link className="sm" href="/try/lab"><Icon n="flask" />{t("sm_lab")}</Link>
        <Link className="sm" href="/try/book"><Icon n="book" />{t("sm_book")}</Link>
        <Link className="sm" href="/try/ar"><Icon n="letter" />{t("sm_ar")}</Link>
        <Link className="sm" href="/try/fr"><Icon n="letter" />{t("sm_fr")}</Link>
      </div>

      <h2 className="sh" style={{ fontSize: "1.3rem", marginTop: 34 }}>{t("hist_t")}</h2>
      <div className="hist">
        {docs.length === 0 && <p className="tiny">{t("hist_empty")}</p>}
        {docs.map((d) => (
          <div className="hi" key={d.id}>
            <Link href={`/app/doc/${d.id}`}>{d.title}<small>{new Date(d.created_at).toLocaleString(lang === "ur" ? "ur-PK" : "en-GB")}{d.is_demo ? " · " + t("demo_badge") : ""}</small></Link>
            <button onClick={() => remove(d.id)} aria-label={t("del")}><Icon n="trash" /></button>
          </div>
        ))}
      </div>

      {step > 0 && (
        <div className="proc"><div className="pbox">
          <div className="scanpaper">{Array.from({ length: 12 }).map((_, i) => <u key={i} />)}</div>
          {(["proc1", "proc2", "proc3"] as const).map((k, i) => <p key={k} className={"ps" + (step >= i + 1 ? " on" : "")}>{step > i + 1 ? "✓ " : ""}{t(k)}</p>)}
        </div></div>
      )}
    </main>
  );
}
