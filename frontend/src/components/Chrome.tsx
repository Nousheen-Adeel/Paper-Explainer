"use client";
// Fixed UI that appears on every page: language switch (top corner) and the bottom dock. No top navbar.
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import type { Lang } from "@/lib/types";
import Icon from "./Icon";

// Language of the app's buttons and menus. Roman Urdu is offered per paper, in the result's "Read in" picker.
const LANGS: [Lang, string][] = [["ur", "اردو"], ["en", "EN"]];

export default function Chrome() {
  const { lang, setLang, t } = useI18n();
  const { user, logout } = useAuth();
  const path = usePathname();
  const router = useRouter();
  const [big, setBig] = useState(false);

  const toggleTheme = () => {
    const el = document.documentElement;
    const next = el.dataset.th === "dark" ? "light" : "dark";
    el.dataset.th = next;
    try { localStorage.setItem("sn-th", next); } catch {}
  };
  // Text size: normal or large for the WHOLE site (html font-size), remembered on this device.
  const applyBig = (on: boolean) => { document.documentElement.classList.toggle("big", on); setBig(on); };
  useEffect(() => { try { applyBig(localStorage.getItem("sn-big") === "1"); } catch {} }, []);
  const toggleBig = () => { applyBig(!big); try { localStorage.setItem("sn-big", big ? "0" : "1"); } catch {} };
  const on = (p: string) => (p === "/" ? path === "/" : path.startsWith(p));

  return (
    <>
      <div className="gtop">
        <div className="langsw" role="group" aria-label="language">
          {LANGS.map(([l, label]) => <button key={l} className={lang === l ? "on" : ""} onClick={() => setLang(l)}>{label}</button>)}
        </div>
        <button className={"gchip" + (big ? " on" : "")} onClick={toggleBig} aria-label={t("bigtext")}><Icon n="abc" /><span>{t("bigtext")}</span></button>
        {user ? (
          <>
            {user.role === "admin" && <Link className="gchip" href="/admin" aria-label={t("admin")}><Icon n="shield" /><span>{t("admin")}</span></Link>}
            <button className="gchip" onClick={async () => { await logout(); router.push("/"); }} aria-label={t("logout")}><Icon n="user" /><span>{t("logout")}</span></button>
          </>
        ) : (
          <Link className="gchip" href="/login" aria-label={t("login")}><Icon n="user" /><span>{t("login")}</span></Link>
        )}
      </div>

      <nav className="dock" aria-label="main">
        <Link className={"dk" + (on("/") && path === "/" ? " on" : "")} href="/"><Icon n="home" />{t("nav_home")}</Link>
        <Link className={"dk" + (on("/try/book") ? " on" : "")} href="/try/book"><Icon n="book" />{t("nav_student")}</Link>
        <Link className="dk mid" href="/app"><span className="ball"><Icon n="camera" /></span>{t("nav_show")}</Link>
        <Link className="dk" href="/#plans"><Icon n="tag" />{t("nav_plans")}</Link>
        <button className="dk" onClick={toggleTheme}><Icon n="moon" />{t("theme")}</button>
      </nav>
    </>
  );
}
