"use client";
// Admin panel (EN / اردو / Roman, like the rest of the site). Access is enforced by the API (403 for non-admins);
// the checks here only decide what to SHOW.
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { errText } from "@/lib/errors";
import type { AdminDoc, Audit, Page, Stats, User } from "@/lib/types";
import type { DICT } from "@/lib/dictionary";

type Tab = "over" | "users" | "docs" | "audit";

function Pager({ page, total, size, set }: { page: number; total: number; size: number; set: (n: number) => void }) {
  const { t } = useI18n();
  const last = Math.max(1, Math.ceil(total / size));
  return (
    <div className="pager">
      <button className="btn ghost sm" disabled={page <= 1} onClick={() => set(page - 1)}>{t("prev")}</button>
      <span>{page} / {last}</span>
      <button className="btn ghost sm" disabled={page >= last} onClick={() => set(page + 1)}>{t("next")}</button>
    </div>
  );
}

const fmt = (s: string, lang: string) => new Date(s).toLocaleString(lang === "ur" ? "ur-PK" : "en-GB");

function Overview() {
  const { t } = useI18n();
  const [s, setS] = useState<Stats | null>(null);
  useEffect(() => { api<Stats>("/admin/stats").then(setS).catch(() => {}); }, []);
  if (!s) return <p>{t("loading")}</p>;
  const max = Math.max(1, ...s.daily.map((d) => d.count));
  const cards: [keyof typeof DICT, number][] = [["st_users", s.users_total], ["st_active", s.users_active], ["st_admins", s.admins], ["st_docs", s.documents_total], ["st_7d", s.documents_7d], ["st_demo", s.demo_documents]];
  return (
    <>
      <div className="stats">{cards.map(([k, v]) => <div className="stat" key={k}><small>{t(k)}</small><b>{v}</b></div>)}</div>
      <div className="chart"><h3>{t("chart_t")}</h3>
        <div className="bars">{s.daily.map((d) => <div key={d.day} title={d.day}>{d.count > 0 && <span>{d.count}</span>}<i style={{ height: (d.count / max) * 100 + "%" }} /></div>)}</div>
      </div>
      <div className="chart"><h3>{t("type_t")}</h3>
        <p>{(["bill", "lab", "book", "other"] as const).map((k) => <span className="pill" key={k} style={{ marginInlineEnd: 8 }}>{t(("t_" + k) as keyof typeof DICT)}: {s.by_type[k] ?? 0}</span>)}</p>
      </div>
      <p className="tiny">{t("a_privacy")}</p>
    </>
  );
}

function Users({ me }: { me: User }) {
  const { t, lang } = useI18n();
  const [q, setQ] = useState(""); const [page, setPage] = useState(1);
  const [data, setData] = useState<Page<User> | null>(null); const [err, setErr] = useState("");
  const load = useCallback(() => api<Page<User>>(`/admin/users?q=${encodeURIComponent(q)}&page=${page}&page_size=10`).then(setData).catch(() => {}), [q, page]);
  useEffect(() => { const h = setTimeout(load, 250); return () => clearTimeout(h); }, [load]);   // debounce typing
  const patch = async (id: number, body: object) => {
    setErr("");
    try { await api(`/admin/users/${id}`, { method: "PATCH", body: JSON.stringify(body) }); load(); } catch (x) { setErr(errText(t, x)); }
  };
  const del = async (id: number) => {
    if (!confirm(t("confirm_del"))) return;
    setErr(""); try { await api(`/admin/users/${id}`, { method: "DELETE" }); load(); } catch (x) { setErr(errText(t, x)); }
  };
  return (
    <>
      <input className="srch" placeholder={t("search")} value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} maxLength={80} />
      {err && <p className="err">{err}</p>}
      <div className="tw"><table>
        <thead><tr><th>{t("c_user")}</th><th>{t("c_role")}</th><th>{t("c_status")}</th><th>{t("c_quota")}</th><th>{t("c_joined")}</th><th>{t("c_actions")}</th></tr></thead>
        <tbody>
          {data?.items.map((u) => (
            <tr key={u.id}>
              <td>{u.name}<br /><small style={{ color: "var(--mute)", fontFamily: "var(--f-sans), 'Noto Sans', sans-serif" }}>{u.email}</small></td>
              <td>{t(u.role === "admin" ? "r_admin" : "r_user")}</td>
              <td><span className={"pill " + (u.is_active ? "ok" : "no")}>{t(u.is_active ? "s_active" : "s_disabled")}</span></td>
              <td><input className="qin" type="number" min={0} max={10000} defaultValue={u.monthly_quota}
                onBlur={(e) => Number(e.target.value) !== u.monthly_quota && patch(u.id, { monthly_quota: Number(e.target.value) })} /></td>
              <td>{fmt(u.created_at, lang)}</td>
              <td>{u.id !== me.id && <>
                <button className="mini" onClick={() => patch(u.id, { is_active: !u.is_active })}>{t(u.is_active ? "b_disable" : "b_enable")}</button>
                <button className="mini" onClick={() => patch(u.id, { role: u.role === "admin" ? "user" : "admin" })}>{t(u.role === "admin" ? "b_mkuser" : "b_mkadmin")}</button>
                <button className="mini dng" onClick={() => del(u.id)}>{t("b_delete")}</button></>}</td>
            </tr>
          ))}
          {data?.items.length === 0 && <tr><td colSpan={6}>{t("none")}</td></tr>}
        </tbody>
      </table></div>
      {data && <Pager page={page} total={data.total} size={10} set={setPage} />}
    </>
  );
}

function Docs() {
  const { t, lang } = useI18n();
  const [page, setPage] = useState(1); const [d, setD] = useState<Page<AdminDoc> | null>(null);
  useEffect(() => { api<Page<AdminDoc>>(`/admin/documents?page=${page}&page_size=10`).then(setD).catch(() => {}); }, [page]);
  return (
    <>
      <div className="tw"><table>
        <thead><tr><th>#</th><th>{t("c_user")}</th><th>{t("c_type")}</th><th>{t("c_when")}</th></tr></thead>
        <tbody>{d?.items.map((x) => <tr key={x.id}><td>{x.id}</td><td style={{ fontFamily: "var(--f-sans), 'Noto Sans', sans-serif" }}>{x.user_email}</td><td>{t(("t_" + x.doc_type) as keyof typeof DICT) || x.doc_type}{x.is_demo ? " · " + t("demo_badge") : ""}</td><td>{fmt(x.created_at, lang)}</td></tr>)}</tbody>
      </table></div>
      {d && <Pager page={page} total={d.total} size={10} set={setPage} />}
      <p className="tiny">{t("a_privacy")}</p>
    </>
  );
}

function AuditLog() {
  const { t, lang } = useI18n();
  const [page, setPage] = useState(1); const [d, setD] = useState<Page<Audit> | null>(null);
  useEffect(() => { api<Page<Audit>>(`/admin/audit?page=${page}&page_size=15`).then(setD).catch(() => {}); }, [page]);
  return (
    <>
      <div className="tw"><table>
        <thead><tr><th>{t("c_when")}</th><th>{t("c_action")}</th><th>{t("c_target")}</th><th>IP</th></tr></thead>
        <tbody>{d?.items.map((x) => <tr key={x.id}><td>{fmt(x.created_at, lang)}</td><td style={{ fontFamily: "var(--f-sans), 'Noto Sans', sans-serif" }}>{x.action}</td><td style={{ fontFamily: "var(--f-sans), 'Noto Sans', sans-serif" }}>{x.target}</td><td style={{ fontFamily: "var(--f-sans), 'Noto Sans', sans-serif" }}>{x.ip}</td></tr>)}</tbody>
      </table></div>
      {d && <Pager page={page} total={d.total} size={15} set={setPage} />}
    </>
  );
}

export default function Admin() {
  const { t } = useI18n();
  const { user, ready } = useAuth();
  const router = useRouter();
  const [tab, setTab] = useState<Tab>("over");
  useEffect(() => { if (ready && !user) router.replace("/login"); }, [ready, user, router]);
  if (!ready || !user) return <main className="wrap" style={{ paddingTop: 90 }}><p className="center">{t("loading")}</p></main>;
  if (user.role !== "admin") return <main className="wrap" style={{ paddingTop: 90 }}><p className="center err">{t("a_denied")}</p></main>;
  const tabs: [Tab, keyof typeof DICT][] = [["over", "a_over"], ["users", "a_users"], ["docs", "a_docs"], ["audit", "a_audit"]];
  return (
    <main className="wrap page-in adm" style={{ paddingTop: 60 }}>
      <h1 className="pgt">{t("a_title")}</h1>
      <div className="tabs">{tabs.map(([k, l]) => <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{t(l)}</button>)}</div>
      {tab === "over" && <Overview />}{tab === "users" && <Users me={user} />}{tab === "docs" && <Docs />}{tab === "audit" && <AuditLog />}
    </main>
  );
}
