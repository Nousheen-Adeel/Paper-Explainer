"use client";
// Public demo (no login): shows one of the 3 bundled sample papers, fetched from the API.
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import ResultView from "@/components/ResultView";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import type { Explain } from "@/lib/types";
import bill from "@/lib/sample-bill.json";

export default function Try() {
  const { kind } = useParams<{ kind: string }>();
  const { t, pick } = useI18n();
  const { user } = useAuth();
  const [doc, setDoc] = useState<Explain | null>(null);
  const [fail, setFail] = useState(false);

  useEffect(() => {
    setDoc(null); setFail(false);
    api<Explain>(`/samples/${kind}`).then(setDoc).catch(() => {
      // API offline: the bill sample is bundled so the page never looks broken
      if (kind === "bill") setDoc(bill as unknown as Explain); else setFail(true);
    });
  }, [kind]);

  return (
    <main className="wrap page-in" style={{ paddingTop: 20 }}>
      <div className="top"><Link className="back" aria-label={t("back")} href="/"><Icon n="back" /></Link><h1 className="pgt">{doc ? pick(doc.title) : t("loading")}</h1></div>
      {fail && <p className="err">{t("e_error")}</p>}
      {doc && <ResultView doc={doc} demo />}
      {!user && <p className="center" style={{ marginTop: 20 }}><Link className="btn" href="/register">{t("try_login")}</Link></p>}
    </main>
  );
}
