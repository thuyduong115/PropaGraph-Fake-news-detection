import { Play, RotateCcw } from "lucide-react";
import { useId, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

import { apiPost } from "../../api/client";
import type { RunRequest, RunResponse, Scenario, Topic } from "../../api/types";
import { useLive } from "../../api/useLive";
import { StateView } from "../../components/StateView";
import SandboxNav from "../../components/sim/SandboxNav";
import { labelText } from "../../lib/format";

const SCENARIOS: { id: Scenario; label: "fake" | "real"; hard: boolean }[] = [
  { id: "bot_burst", label: "fake", hard: false },
  { id: "influencer_organic", label: "fake", hard: true },
  { id: "ordinary_slow", label: "fake", hard: true },
  { id: "outlet", label: "real", hard: false },
  { id: "bot_amplified_real", label: "real", hard: true },
  { id: "influencer_real", label: "real", hard: true },
];
const SPEEDS = [5, 10, 30, 60];

/** Chạy một kịch bản: sinh câu chuyện mới (vi + en) rồi phát lại lượt chia sẻ theo đồng hồ. */
export default function Simulator() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const ids = { topic: useId(), bots: useId(), seed: useId(), speed: useId() };
  const topics = useLive<Topic[]>("/sim/topics");
  const [scenario, setScenario] = useState<Scenario>("bot_burst");
  const [pairId, setPairId] = useState("");
  const [customBots, setCustomBots] = useState(false);
  const [bots, setBots] = useState(18);
  const [seed, setSeed] = useState("");
  const [speed, setSpeed] = useState(10);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string }>();

  async function run(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setMessage(undefined);
    const body: RunRequest = {
      scenario,
      n_bots: customBots ? bots : null,
      seed: seed === "" ? null : Number(seed),
      sec_per_sim_hour: speed,
      pair_id: pairId || null,
    };
    try {
      const res = await apiPost<RunResponse>("/sim/run", body);
      navigate(`/sandbox/news/${res.news_ids[0]}`);
    } catch (err) {
      setMessage({ ok: false, text: t("sandbox.runFailed", { message: (err as Error).message }) });
      setBusy(false);
    }
  }

  async function reset() {
    if (!window.confirm(t("sandbox.resetConfirm"))) return;
    setBusy(true);
    try {
      const res = await apiPost<{ removed: number }>("/sim/reset");
      setMessage({ ok: true, text: t("sandbox.resetDone", { count: res.removed }) });
    } catch (err) {
      setMessage({ ok: false, text: t("sandbox.runFailed", { message: (err as Error).message }) });
    } finally {
      setBusy(false);
    }
  }

  const titleOf = (tp: Topic) =>
    (i18n.language === "en" ? tp.title_en : tp.title_vi) ?? tp.title_vi ?? tp.pair_id;

  return (
    <section>
      <header className="page-head">
        <h1>{t("sandbox.simTitle")}</h1>
        <p className="muted lead">{t("sandbox.simLead")}</p>
      </header>
      <SandboxNav />
      <form className="sim-form" onSubmit={run}>
        <fieldset className="scenarios">
          <legend>{t("sandbox.scenario")}</legend>
          {SCENARIOS.map((s) => (
            <label key={s.id} className={scenario === s.id ? "scenario is-active" : "scenario"}>
              <input
                type="radio"
                name="scenario"
                value={s.id}
                checked={scenario === s.id}
                onChange={() => setScenario(s.id)}
              />
              <span className="scenario-head">
                <strong>{t(`sim.scenarios.${s.id}.name`)}</strong>
                <span className={`badge badge-${s.label}`}>{labelText(s.label, t)}</span>
                {s.hard && <span className="badge">{t("sandbox.hard")}</span>}
              </span>
              <span className="muted">{t(`sim.scenarios.${s.id}.desc`)}</span>
            </label>
          ))}
        </fieldset>

        <div className="sim-fields">
          <div className="field">
            <label htmlFor={ids.topic}>{t("sandbox.topic")}</label>
            <StateView loading={topics.loading} error={topics.error} onRetry={topics.reload}>
              <select id={ids.topic} value={pairId} onChange={(e) => setPairId(e.target.value)}>
                <option value="">{t("sandbox.topicRandom")}</option>
                {topics.data?.map((tp) => (
                  <option key={tp.pair_id} value={tp.pair_id}>
                    {titleOf(tp)}
                  </option>
                ))}
              </select>
            </StateView>
            <span className="muted small">{t("sandbox.topicHint")}</span>
          </div>

          <div className="field">
            <label className="check">
              <input
                type="checkbox"
                checked={customBots}
                onChange={(e) => setCustomBots(e.target.checked)}
              />
              {t("sandbox.customBots")}
            </label>
            <label htmlFor={ids.bots} className={customBots ? undefined : "muted"}>
              {customBots ? t("sandbox.bots", { count: bots }) : t("sandbox.botsDefault")}
            </label>
            <input
              id={ids.bots}
              type="range"
              min={0}
              max={24}
              value={bots}
              disabled={!customBots}
              onChange={(e) => setBots(Number(e.target.value))}
            />
            <span className="muted small">{t("sandbox.botsHint")}</span>
          </div>

          <div className="field">
            <label htmlFor={ids.speed}>{t("sandbox.speed")}</label>
            <select id={ids.speed} value={speed} onChange={(e) => setSpeed(Number(e.target.value))}>
              {SPEEDS.map((s) => (
                <option key={s} value={s}>
                  {t("sandbox.speedOption", { seconds: s })}
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label htmlFor={ids.seed}>{t("sandbox.seed")}</label>
            <input
              id={ids.seed}
              type="number"
              min={0}
              inputMode="numeric"
              placeholder={t("sandbox.seedPlaceholder")}
              value={seed}
              onChange={(e) => setSeed(e.target.value)}
            />
          </div>
        </div>

        <div className="actions">
          <button type="submit" className="btn btn-primary" disabled={busy}>
            <Play size={16} aria-hidden="true" />
            {busy ? t("sandbox.running") : t("sandbox.run")}
          </button>
          <button type="button" className="btn" onClick={reset} disabled={busy}>
            <RotateCcw size={16} aria-hidden="true" />
            {t("sandbox.reset")}
          </button>
        </div>
        {message && (
          <p className={message.ok ? "note" : "state state-error"} role="status">
            {message.text}
          </p>
        )}
      </form>
    </section>
  );
}
