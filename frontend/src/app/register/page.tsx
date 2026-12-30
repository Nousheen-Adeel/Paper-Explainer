"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { errText } from "@/lib/errors";

export default function Register() {
  const { t } = useI18n();
  const { register } = useAuth();
  const router = useRouter();
  const [f, setF] = useState({ name: "", email: "", pw: "" });
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value });

  const submit = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setErr("");
    try { await register(f.email, f.name, f.pw); router.push("/app"); }
    catch (x) { setErr(errText(t, x)); } finally { setBusy(false); }
  };
  return (
    <main className="wrap page-in" style={{ paddingTop: 70 }}>
      <form className="formbox" onSubmit={submit}>
        <h1>{t("register_title")}</h1>
        <label className="fld"><span>{t("pname")}</span><input required minLength={2} maxLength={80} autoComplete="name" value={f.name} onChange={set("name")} /></label>
        <label className="fld"><span>{t("email")}</span><input type="email" required autoComplete="email" value={f.email} onChange={set("email")} /></label>
        <label className="fld"><span>{t("password")}</span><input type="password" required minLength={10} maxLength={128} autoComplete="new-password" value={f.pw} onChange={set("pw")} /></label>
        <p className="hintt">{t("pw_hint")}</p>
        {err && <p className="err" role="alert">{err}</p>}
        <p style={{ marginTop: 16 }}><button className="btn" disabled={busy}>{t("register")}</button></p>
        <p className="hintt" style={{ marginTop: 12 }}>{t("have_account")} <Link href="/login" style={{ color: "var(--acc)" }}>{t("login")}</Link></p>
      </form>
    </main>
  );
}
