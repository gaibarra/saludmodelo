"use client";
import { FormEvent, useState } from "react";
import { api, listApi } from "../lib/api";
export type Practice = {
  id: number;
  placement: number;
  etag: number;
  status: string;
  title: string;
  performed_on: string;
  minutes: number;
  competency: string;
  evidence_reference: string;
  activity_reference: string;
  student: number;
  student_name: string;
  enrollment: string;
  program: string;
  group: string;
  service: number;
  service_name: string;
  cycle: number;
  supervisor_name: string;
  can_resubmit: boolean;
  can_review: boolean;
  can_void: boolean;
  feedback?: string;
};
type History = {
  id: number;
  version: number;
  action: string;
  actor: string;
  rationale: string;
  snapshot: Record<string, string | number>;
  created_at: string;
};
export type Summary = {
  as_of: string;
  states: { status: string; participations: number; minutes: number }[];
};
export const labels: Record<string, string> = {
  submitted: "Por revisar",
  returned: "Devuelta",
  validated: "Validada",
  void: "Anulada",
  resubmitted: "Corregida y enviada",
  validate: "Validada",
  return: "Devuelta",
};
export const hours = (minutes: number) =>
  `${Math.floor(minutes / 60)} h ${minutes % 60} min`;
export const today = () =>
  new Date(Date.now() - new Date().getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 10);
export function humanError(e: unknown) {
  let m = (e as Error).message;
  try {
    const value = JSON.parse(m);
    m =
      typeof value === "string"
        ? value
        : Object.entries(value)
            .map(
              ([k, v]) =>
                `${k === "detail" ? "" : k + ": "}${Array.isArray(v) ? v.join(" ") : v}`,
            )
            .join("\n");
  } catch {}
  return m;
}
export function number(f: FormData, key: string) {
  return Number(f.get(key));
}
export function PracticeFields({ row }: { row?: Practice }) {
  return (
    <>
      <label>
        Actividad realizada
        <input
          name="title"
          required
          maxLength={200}
          defaultValue={row?.title}
        />
      </label>
      <div className="academic-two">
        <label>
          Fecha de la práctica
          <input
            name="performed_on"
            type="date"
            required
            max={today()}
            defaultValue={row?.performed_on || today()}
          />
        </label>
        <label>
          Duración de tu participación (minutos)
          <input
            name="minutes"
            type="number"
            required
            min={1}
            max={1440}
            defaultValue={row?.minutes}
          />
        </label>
      </div>
      <label>
        Competencia trabajada
        <input
          name="competency"
          required
          maxLength={300}
          defaultValue={row?.competency}
        />
      </label>
      <label>
        Referencia de evidencia
        <input
          name="evidence_reference"
          required
          maxLength={500}
          defaultValue={row?.evidence_reference}
        />
      </label>
      <small>
        Indica el folio de la bitácora o evidencia que revisará el supervisor.
        No escribas nombres de pacientes ni información clínica.
      </small>
      <label>
        Referencia de actividad compartida (opcional)
        <input
          name="activity_reference"
          maxLength={100}
          defaultValue={row?.activity_reference}
        />
      </label>
    </>
  );
}
export function practicePayload(f: FormData) {
  return {
    title: f.get("title"),
    performed_on: f.get("performed_on"),
    minutes: number(f, "minutes"),
    competency: f.get("competency"),
    evidence_reference: f.get("evidence_reference"),
    activity_reference: f.get("activity_reference") || "",
  };
}
export function PracticeCard({
  row,
  onSaved,
}: {
  row: Practice;
  onSaved: () => Promise<void>;
}) {
  const [history, setHistory] = useState<History[] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function act(
    e: FormEvent<HTMLFormElement>,
    kind: "review" | "resubmit",
  ) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const form = e.currentTarget;
    setBusy(true);
    setError("");
    try {
      await api(
        `academic/practices/${row.id}/${kind}/`,
        "POST",
        kind === "review"
          ? {
              version: row.etag,
              action: f.get("action"),
              rationale: f.get("rationale"),
            }
          : {
              ...practicePayload(f),
              version: row.etag,
              rationale: f.get("rationale"),
            },
      );
      setHistory(null);
      form.reset();
      await onSaved();
    } catch (e) {
      setError(humanError(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <article className="panel academic-practice">
      <div className="academic-card-heading">
        <div>
          <span className={`academic-state state-${row.status}`}>
            {labels[row.status]}
          </span>
          <h3>{row.title}</h3>
        </div>
        <strong>{hours(row.minutes)}</strong>
      </div>
      <p>
        <strong>{row.student_name}</strong> · {row.enrollment} ·{" "}
        {row.service_name}
      </p>
      <p>
        {row.performed_on} · Grupo {row.group} · Supervisor:{" "}
        {row.supervisor_name}
      </p>
      <dl>
        <dt>Competencia</dt>
        <dd>{row.competency}</dd>
        <dt>Evidencia referenciada</dt>
        <dd>{row.evidence_reference}</dd>
        {row.activity_reference && (
          <>
            <dt>Actividad compartida</dt>
            <dd>{row.activity_reference}</dd>
          </>
        )}
      </dl>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {row.feedback && (
        <p className="student-feedback">
          <strong>Observación de tu supervisor:</strong> {row.feedback}
        </p>
      )}
      {row.can_resubmit && (
        <details>
          <summary>Corregir y volver a enviar</summary>
          <form onSubmit={(e) => act(e, "resubmit")}>
            <PracticeFields row={row} />
            <label>
              Qué corregiste
              <textarea
                name="rationale"
                required
                minLength={5}
                maxLength={2000}
              />
            </label>
            <button disabled={busy}>Enviar corrección</button>
          </form>
        </details>
      )}
      {(row.can_review || row.can_void) && (
        <details>
          <summary>Revisar práctica</summary>
          <form onSubmit={(e) => act(e, "review")}>
            <label>
              Decisión
              <select aria-label="Decisión" name="action">
                {row.can_review && (
                  <>
                    <option value="validate">Validar participación</option>
                    <option value="return">Devolver para corrección</option>
                  </>
                )}
                {row.can_void && (
                  <option value="void">Anular registro con motivo</option>
                )}
              </select>
            </label>
            <label>
              Observaciones del revisor
              <textarea
                name="rationale"
                required
                minLength={5}
                maxLength={2000}
              />
            </label>
            <button disabled={busy}>Guardar revisión</button>
          </form>
        </details>
      )}
      <button
        className="academic-link"
        type="button"
        disabled={busy}
        onClick={async () => {
          if (history) {
            setHistory(null);
            return;
          }
          setBusy(true);
          try {
            setHistory(
              await listApi<History>(`academic/practices/${row.id}/history/`),
            );
          } catch (e) {
            setError(humanError(e));
          } finally {
            setBusy(false);
          }
        }}
      >
        {history ? "Ocultar historial" : "Ver historial y observaciones"}
      </button>
      {history && (
        <ol className="academic-history">
          {history.map((h) => (
            <li key={h.id}>
              <strong>
                Versión {h.version} · {labels[h.action] || h.action}
              </strong>
              <p>
                {h.actor} · {new Date(h.created_at).toLocaleString("es-MX")}
              </p>
              <p>{h.rationale || "Entrega inicial del alumno."}</p>
              <details>
                <summary>Datos de esta versión</summary>
                <p>
                  {h.snapshot.title} · {h.snapshot.performed_on} ·{" "}
                  {hours(Number(h.snapshot.minutes))}
                </p>
                <p>Competencia: {h.snapshot.competency}</p>
                <p>Evidencia: {h.snapshot.evidence_reference}</p>
              </details>
            </li>
          ))}
        </ol>
      )}
    </article>
  );
}
