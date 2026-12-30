"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import ResultView from "@/components/ResultView";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import type { DocOut } from "@/lib/types";

export default function DocPage() {
  const { id } = useParams<{ id: string }>();
  const { t, pick } = useI18n();
  const { user, ready } = useAuth();
  const router = useRouter();
  const [doc, setDoc] = useState<DocOut | null>(null);
  const [bad, setBad] = useState(false);

  useEffect(() => {
    if (ready && !user) { router.replace("/login"); return; }
    if (user) api<DocOut>(`/documents/${id}`).then(setDoc).catch(() => setBad(true));
  }, [ready, user, id, router]);

  return (
    <main className="wrap page-in" style={{ paddingTop: 20 }}>
      <div className="top"><Link className="back" aria-label={t("back")} href="/app"><Icon n="back" /></Link><h1 className="pgt">{doc ? pick(doc.result.title) : t("loading")}</h1></div>
      {bad && <p className="err">{t("e_error")}</p>}
      {doc && <ResultView doc={doc.result} demo={doc.is_demo} docId={doc.id} />}
    </main>
  );
}
