"use client";
import Link from "next/link";
import Icon from "@/components/Icon";
import Paper from "@/components/Paper";
import Reveal from "@/components/Reveal";
import { useI18n } from "@/lib/i18n";
import sample from "@/lib/sample-bill.json";
import type { Explain } from "@/lib/types";
import type { DICT } from "@/lib/dictionary";

type K = keyof typeof DICT;
const KINDS: [string, K, K, string][] = [
  ["bolt", "k1", "k1b", "/try/bill"], ["flask", "k2", "k2b", "/try/lab"], ["bank", "k3", "k3b", "/app"], ["pct", "k4", "k4b", "/app"],
  ["letter", "k5", "k5b", "/app"], ["pill", "k6", "k6b", "/app"], ["school", "k7", "k7b", "/app"], ["book", "k8", "k8b", "/try/book"],
];
const WHO: [string, K, K][] = [["elder", "w1", "w1b"], ["student", "w2", "w2b"], ["family", "w3", "w3b"], ["papers", "w4", "w4b"]];
const DIFF: [K, boolean, "yes" | "no" | "part", "yes" | "no" | "part"][] = [
  ["f_layout", true, "no", "no"], ["f_summary", true, "no", "part"], ["f_terms", true, "no", "part"],
  ["f_roman", true, "no", "no"], ["f_med", true, "no", "no"], ["f_student", true, "no", "part"], ["f_privacy", true, "part", "no"],
];

export default function Landing() {
  const { t } = useI18n();
  const mark = (v: string) => <span className={v === "yes" ? "ok" : v === "no" ? "no" : ""}>{v === "yes" ? "✓" : v === "no" ? "✗" : "~"}</span>;
  return (
    <main className="page-in">
      <header className="hero">
        <img className="ph" src="/images/hero.jpg" alt="" width={1600} height={1067} fetchPriority="high" decoding="async" />
        <div className="wrap"><div className="hgrid">
          <div>
            <span className="brand"><Icon n="lens" />{t("pill")}</span>
            <h1 className="name">{t("brand")}</h1>
            <p className="tagl">{t("tagline")}</p>
            <p className="subl">{t("hero_sub")}</p>
            <div className="cta">
              <Link className="btn" href="/app"><Icon n="camera" />{t("cta_try")}</Link>
              <Link className="btn ghost" href="/try/book"><Icon n="book" />{t("cta_book")}</Link>
            </div>
            <p className="subl anyl"><Link href="/try/ar">{t("any_lang")} →</Link></p>
          </div>
          <div>
            <div className="hint"><i />{t("torch_hint")}</div>
            <div className="float"><Paper doc={sample as unknown as Explain} mode="torch" /></div>
          </div>
        </div></div>
      </header>

      <Reveal className="sec"><div className="wrap">
        <h2 className="sh">{t("steps_title")}</h2>
        <div className="steps">
          {([["camera", "s1", "s1b"], ["lens", "s2", "s2b"], ["play", "s3", "s3b"]] as [string, K, K][]).map(([ic, a, b], i) => (
            <div className="step" key={a}><span className="no">{i + 1}</span><div className="ic"><Icon n={ic} /></div><b>{t(a)}</b><p>{t(b)}</p></div>
          ))}
        </div>
      </div></Reveal>

      <Reveal className="sec"><div className="wrap">
        <h2 className="sh">{t("kinds_title")}</h2>
        <p className="lead">{t("kinds_lead")}</p>
        <div className="kinds">
          {KINDS.map(([ic, a, b, href]) => <Link className="kind" href={href} key={a}><Icon n={ic} /><b>{t(a)}</b><span>{t(b)}</span></Link>)}
        </div>
      </div></Reveal>

      <Reveal className="sec"><div className="wrap">
        <h2 className="sh">{t("who_title")}</h2>
        <div className="who">
          {/* eager: photos are part of the first paint path, nothing is lazy-loaded */}
          {WHO.map(([img, a, b]) => <div className="pc" key={img}><img src={`/images/${img}.jpg`} alt="" loading="eager" decoding="sync" /><div><b>{t(a)}</b><span>{t(b)}</span></div></div>)}
        </div>
      </div></Reveal>

      <Reveal className="sec"><div className="wrap">
        <h2 className="sh">{t("diff_title")}</h2>
        <p className="lead">{t("diff_lead")}</p>
        <div className="cmp">
          <div className="r h"><span /><span className="us">{t("col_us")}</span><span className="o">{t("col_tr")}</span><span className="o">{t("col_ai")}</span></div>
          {DIFF.map(([k, , tr, ai]) => <div className="r" key={k}><span>{t(k)}</span><span className="us ok">✓</span><span className="o">{mark(tr)}</span><span className="o">{mark(ai)}</span></div>)}
        </div>
      </div></Reveal>

      <section className="band">
        <div className="bg"><img src="/images/lamp.jpg" alt="" loading="eager" /></div>
        <div className="wrap">
          <h2 className="sh">{t("promise_title")}</h2>
          <div className="promise">{(["p1", "p2", "p3"] as K[]).map((k) => <div key={k}><Icon n="check" /><p>{t(k)}</p></div>)}</div>
          <div className="cta"><Link className="btn" href="/app"><Icon n="camera" />{t("cta_try")}</Link></div>
        </div>
      </section>

      <Reveal className="sec" id="plans"><div className="wrap">
        <h2 className="sh">{t("plans_title")}</h2>
        <p className="lead">{t("plans_note")}</p>
        <div className="plans">
          <div className="plan"><h3>{t("pl_free")}</h3><div className="pr">{t("pl_free_p")}</div><ul><li>{t("pl_free_1")}</li><li>{t("pl_free_2")}</li></ul><Link className="btn ghost" href="/register">{t("register")}</Link></div>
          <div className="plan hot"><span className="tag">{t("pl_hot")}</span><h3>{t("pl_home")}</h3><div className="pr">{t("pl_home_p")}</div><ul><li>{t("pl_home_1")}</li><li>{t("pl_home_2")}</li></ul><Link className="btn" href="/register">{t("register")}</Link></div>
          <div className="plan"><h3>{t("pl_stu")}</h3><div className="pr">{t("pl_stu_p")}</div><ul><li>{t("pl_stu_1")}</li><li>{t("pl_stu_2")}</li></ul><Link className="btn ghost" href="/try/book">{t("cta_book")}</Link></div>
        </div>
      </div></Reveal>

      <p className="foot">{t("demo_note")}<br />{t("credit")}</p>
    </main>
  );
}
