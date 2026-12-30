"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { errText } from "@/lib/errors";

export default function Login() {
  const { t } = useI18n();
  const { login } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState(""); const [pw, setPw] = useState("");
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setErr("");
    try { const u = await login(email, pw); router.push(u.role === "admin" ? "/admin" : "/app"); }
    catch (x) { setErr(errText(t, x)); } finally { setBusy(false); }
  };
  return (
    <main className="wrap page-in" style={{ paddingTop: 70 }}>
      <form className="formbox" onSubmit={submit}>
        <h1>{t("login_title")}</h1>
        <label className="fld"><span>{t("email")}</span><input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label className="fld"><span>{t("password")}</span><input type="password" required autoComplete="current-password" value={pw} onChange={(e) => setPw(e.target.value)} /></label>
        {err && <p className="err" role="alert">{err}</p>}
        <p style={{ marginTop: 16 }}><button className="btn" disabled={busy}>{t("login")}</button></p>
        <p className="hintt" style={{ marginTop: 12 }}>{t("no_account")} <Link href="/register" style={{ color: "var(--acc)" }}>{t("register")}</Link></p>
      </form>
    </main>
  );
}
