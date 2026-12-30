"use client";
// "Bring your own key": paste a free Gemini key to skip the shared monthly limit. Kept in this browser only.
// The key is tested once (cheap call, no tokens) before it is saved, so a typo is caught right away.
import { useEffect, useState } from "react";
import { api, getOwnKey, setOwnKey } from "@/lib/api";
import { errText } from "@/lib/errors";
import { useI18n } from "@/lib/i18n";
import Icon from "./Icon";

export default function OwnKey({ id }: { id?: string }) {
  const { t } = useI18n();
  const [saved, setSaved] = useState("");
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  useEffect(() => { setSaved(getOwnKey()); }, []);

  const save = async () => {
    const k = draft.trim();
    if (k.length < 20 || /\s/.test(k)) { setMsg({ ok: false, text: t("e_own_key_format") }); return; }
    setBusy(true); setMsg(null);
    try {
      await api("/documents/check-key", { method: "POST", headers: { "X-Gemini-Key": k } });
      setOwnKey(k); setSaved(k); setDraft(""); setMsg({ ok: true, text: t("ok_works") });
    } catch (e) { setMsg({ ok: false, text: errText(t, e) }); }
    finally { setBusy(false); }
  };
  const remove = () => { setOwnKey(""); setSaved(""); setMsg({ ok: true, text: t("ok_removed") }); };

  return (
    <div className="ownkey" id={id}>
      <b><Icon n="shield" />{t("ok_t")}</b>
      {saved ? (
        <p className="on">✓ {t("ok_on")} <code>{saved.slice(0, 4)}…{saved.slice(-4)}</code>
          <button className="btn ghost sm" onClick={remove}>{t("ok_remove")}</button></p>
      ) : (
        <>
          <p className="tiny">{t("ok_s")} <a href="https://aistudio.google.com/apikey" target="_blank" rel="noreferrer">{t("ok_get")} ↗</a></p>
          <form onSubmit={(e) => { e.preventDefault(); save(); }}>
            <input type="password" autoComplete="off" spellCheck={false} placeholder={t("ok_ph")} value={draft}
              onChange={(e) => { setDraft(e.target.value); setMsg(null); }} aria-label={t("ok_t")} />
            <button className="btn sm" disabled={!draft.trim() || busy}>{busy ? t("ok_checking") : t("ok_save")}</button>
          </form>
        </>
      )}
      {msg && <p className={"tiny " + (msg.ok ? "okm" : "err")} role="status">{msg.text}</p>}
    </div>
  );
}
