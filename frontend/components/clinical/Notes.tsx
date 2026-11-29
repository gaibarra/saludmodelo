"use client";

import { FormEvent, useState } from "react";
import { DateTime } from "luxon";
import { api } from "../../lib/api";
import { UploadForm } from "./Files";
import {
  ClinicalField,
  ClinicalEpisode,
  EpisodeDetails,
  episodePath,
  dateLabel,
  Measurement,
  Note,
  NoteData,
  noteLabels,
  clinicalStatus,
} from "./types";

const labels: Record<string, string> = {
  subjective: "Subjetivo",
  objective: "Objetivo y exploración",
  analysis: "Análisis",
  plan: "Plan e indicaciones",
  prognosis: "Pronóstico",
  intervention: "Intervención, parámetros, tolerancia y recursos",
  safety: "Precauciones e incidentes",
  goals: "Objetivos medibles",
  phase: "Fase de protección",
  frequency: "Frecuencia",
  progression: "Progresión o retorno",
  protocol: "Protocolo de pruebas",
  destination: "Destino de referencia",
};
const careFields = ["subjective", "objective", "analysis", "plan", "prognosis"];
const outcomeLabels = {
  discharged: "Alta por conclusión de tratamiento",
  abandoned: "Abandono",
  administrative: "Baja administrativa",
  suspended: "Suspensión",
  declined: "Rechazo del tratamiento",
  referred: "Derivación",
};
function visibleFields(kind: string, episode: ClinicalEpisode) {
  const extra =
    episode.specialty === "readaptation" ? ["protocol", "progression"] : [];
  switch (kind) {
    case "assessment":
      return [...careFields, "goals", "phase", "frequency", "safety", ...extra];
    case "evolution":
      return [...careFields, "intervention", "safety"];
    case "reassessment":
      return [...careFields, "goals", ...extra];
    case "home_program":
      return ["plan", "frequency", "safety"];
    case "referral":
      return ["analysis", "destination", "plan"];
    case "closure":
      return ["subjective", "objective", "analysis", "plan", "goals"];
    case "amendment":
      return ["analysis", "plan"];
    default:
      return careFields;
  }
}

const freshMeasurement = (): Measurement => ({
  scale: "",
  version: "",
  unit: "",
  value: "",
  location: "",
});
const measurementLabels: Record<keyof Measurement, string> = {
  scale: "Instrumento o escala",
  version: "Versión o método",
  unit: "Unidad",
  value: "Resultado",
  location: "Zona y lado",
};

export function Notes({
  episode,
  self,
  onChanged,
}: {
  episode: EpisodeDetails;
  self: number;
  onChanged: () => Promise<void>;
}) {
  const [selected, setSelected] = useState("");
  const [creating, setCreating] = useState(false);
  const [kind, setKind] = useState("assessment");
  const [measurements, setMeasurements] = useState<Measurement[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [requestKey, setRequestKey] = useState("");
  const base = episodePath(episode.id);
  const current = episode.notes.find((note) => note.id === selected);
  const newKind = current?.kind || kind;
  const canEdit =
    episode.enabled &&
    (current
      ? self === current.author_id &&
        ["draft", "returned"].includes(current.status)
      : creating);
  const canReview =
    episode.enabled &&
    current?.status === "review" &&
    episode.role === "professional";
  const sessions = [
    ...(episode.initial_session
      ? [{ id: episode.initial_session, status: "attended", starts: "" }]
      : []),
    ...episode.attendance.filter((x) => x.status === "attended"),
  ];

  async function run(work: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    try {
      await work();
      await onChanged();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  function open(note?: Note) {
    setSelected(note?.id || "");
    setCreating(!note);
    setRequestKey(crypto.randomUUID());
    setMeasurements(
      note?.data.measurements instanceof Array ? note.data.measurements : [],
    );
    setError("");
  }
  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const data: NoteData = Object.fromEntries(
      visibleFields(newKind, episode).map((key) => [
        key,
        String(form.get(key) || ""),
      ]),
    );
    if (measurements.length) data.measurements = measurements;
    for (const key of ["session_count", "session_duration"])
      if (form.get(key)) data[key] = Number(form.get(key));
    if (form.get("outcome")) data.outcome = String(form.get("outcome"));
    void run(async () => {
      if (current) {
        await api(base + `notes/${current.id}/`, "PATCH", {
          revision: current.revision,
          data,
        });
      } else {
        const raw = form.get("care_at");
        const when = raw
          ? DateTime.fromISO(String(raw), { zone: episode.timezone }).toISO()
          : new Date().toISOString();
        if (!when) throw Error("Fecha u hora inválidas para la sede.");
        const created = await api<Note>(base + "notes/", "POST", {
          kind: newKind,
          request_key: requestKey,
          care_at: when,
          ...(form.get("session") ? { session: form.get("session") } : {}),
          ...(form.get("amendment_of")
            ? { amendment_of: form.get("amendment_of") }
            : {}),
          data,
        });
        setSelected(created.id);
        setCreating(false);
      }
    });
  }
  const paperOriginal = episode.rules.signature === "paper_original";
  function review(
    action: string,
    message = "",
    evidence: Record<string, FormDataEntryValue | boolean | null> = {},
  ) {
    if (current)
      void run(() =>
        api(base + `notes/${current.id}/review/`, "POST", {
          revision: current.revision,
          action,
          message,
          ...evidence,
        }),
      );
  }

  return (
    <section aria-label="Notas de atención">
      <h2>Atención y seguimiento</h2>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {episode.enabled && (
        <button type="button" onClick={() => open()}>
          Nueva nota
        </button>
      )}
      {episode.role === "professional" && episode.status === "active" && (
        <form
          onSubmit={(event) => {
            event.preventDefault();
            const session = new FormData(event.currentTarget).get("session");
            void run(() => api(base + "sessions/", "POST", { session }));
          }}
          className="clinical-inline"
        >
          <label>
            Folio de cita de seguimiento
            <input
              name="session"
              required
              placeholder="Identificador de la cita"
            />
          </label>
          <button disabled={busy}>Vincular cita</button>
        </form>
      )}
      {!!episode.attendance.length && (
        <details>
          <summary>Citas vinculadas</summary>
          <ul>
            {episode.attendance.map((session) => (
              <li key={session.id}>
                {dateLabel(session.starts, episode.timezone)} ·{" "}
                {clinicalStatus[session.status] || session.status}
              </li>
            ))}
          </ul>
        </details>
      )}
      {!!episode.notes.length && (
        <ol className="clinical-timeline">
          {episode.notes.map((note) => (
            <li key={note.id}>
              <button
                type="button"
                aria-pressed={selected === note.id}
                onClick={() => open(note)}
              >
                {noteLabels[note.kind]} ·{" "}
                {dateLabel(note.care_at, episode.timezone)}
              </button>
              <span>
                {" "}
                {clinicalStatus[note.status]} · {note.author}
                {note.signer ? " · " + note.signer : ""}
              </span>
            </li>
          ))}
        </ol>
      )}
      {(current || creating) && (
        <article className="clinical-summary">
          <h3>{current ? noteLabels[current.kind] : "Redactar nota"}</h3>
          {current?.review_message && (
            <p role="status">Observación: {current.review_message}</p>
          )}
          {canEdit ? (
            <form
              key={(current?.id || "new") + newKind + (current?.revision || 0)}
              className="clinical-fields"
              onSubmit={save}
            >
              {!current && (
                <>
                  <label>
                    Tipo de nota
                    <select
                      value={kind}
                      onChange={(event) => {
                        setKind(event.target.value);
                        setMeasurements([]);
                      }}
                    >
                      {Object.entries(noteLabels).map(([key, value]) => (
                        <option key={key} value={key}>
                          {value}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Fecha y hora del acto (en blanco para ahora)
                    <input type="datetime-local" name="care_at" />
                  </label>
                  {newKind !== "amendment" && (
                    <label>
                      Cita atendida
                      <select
                        name="session"
                        required={newKind === "evolution"}
                        defaultValue={
                          newKind === "assessment"
                            ? episode.initial_session || ""
                            : ""
                        }
                      >
                        <option value="">Sin vínculo de cita</option>
                        {sessions.map((item) => (
                          <option key={item.id} value={item.id}>
                            {item.starts
                              ? dateLabel(item.starts, episode.timezone)
                              : "Cita de primera valoración"}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}
                  {newKind === "amendment" && (
                    <label>
                      Nota firmada a la que se agrega
                      <select name="amendment_of" required>
                        <option value="">Seleccione</option>
                        {episode.notes
                          .filter((n) => n.status === "signed")
                          .map((n) => (
                            <option key={n.id} value={n.id}>
                              {noteLabels[n.kind]} ·{" "}
                              {dateLabel(n.care_at, episode.timezone)}
                            </option>
                          ))}
                      </select>
                    </label>
                  )}
                </>
              )}
              <div className="clinical-grid">
                {visibleFields(newKind, episode).map((key) => (
                  <label key={key}>
                    {labels[key]}
                    <textarea
                      name={key}
                      rows={3}
                      defaultValue={String(current?.data[key] || "")}
                    />
                  </label>
                ))}
                {newKind === "assessment" && (
                  <>
                    <label>
                      Sesiones indicadas
                      <input
                        type="number"
                        min={1}
                        max={1000}
                        name="session_count"
                        defaultValue={
                          current?.data.session_count as ClinicalField
                        }
                      />
                    </label>
                    <label>
                      Duración por sesión, en minutos
                      <input
                        type="number"
                        min={1}
                        max={480}
                        name="session_duration"
                        defaultValue={
                          current?.data.session_duration as ClinicalField
                        }
                      />
                    </label>
                  </>
                )}
              </div>
              {newKind === "closure" && (
                <label>
                  Resultado de cierre
                  <select
                    name="outcome"
                    required
                    defaultValue={String(current?.data.outcome || "")}
                  >
                    <option value="">Seleccione</option>
                    {Object.entries(outcomeLabels).map(([key, label]) => (
                      <option key={key} value={key}>
                        {label}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              {["assessment", "evolution", "reassessment", "closure"].includes(
                newKind,
              ) && (
                <fieldset>
                  <legend>Mediciones y pruebas</legend>
                  {measurements.map((row, index) => (
                    <div className="clinical-grid" key={index}>
                      {Object.keys(measurementLabels).map((key) => {
                        const name = key as keyof Measurement;
                        return (
                          <label key={key}>
                            {measurementLabels[name]}
                            <input
                              value={row[name]}
                              required={name !== "location"}
                              onChange={(event) =>
                                setMeasurements((previous) =>
                                  previous.map((m, i) =>
                                    i === index
                                      ? { ...m, [name]: event.target.value }
                                      : m,
                                  ),
                                )
                              }
                            />
                          </label>
                        );
                      })}
                      <button
                        type="button"
                        onClick={() =>
                          setMeasurements((old) =>
                            old.filter((_, i) => i !== index),
                          )
                        }
                      >
                        Quitar medición
                      </button>
                    </div>
                  ))}
                  <button
                    type="button"
                    onClick={() =>
                      setMeasurements((old) => [...old, freshMeasurement()])
                    }
                  >
                    Agregar medición
                  </button>
                </fieldset>
              )}
              <button disabled={busy}>Guardar borrador</button>
            </form>
          ) : (
            current && (
              <dl className="clinical-document">
                {Object.entries(current.data)
                  .filter(([, value]) => value && !Array.isArray(value))
                  .map(([key, value]) => (
                    <div key={key}>
                      <dt>{labels[key] || key}</dt>
                      <dd>{String(value)}</dd>
                    </div>
                  ))}
                {Array.isArray(current.data.measurements) &&
                  current.data.measurements.map((m, i) => (
                    <div key={i}>
                      <dt>
                        {m.scale} ({m.version})
                      </dt>
                      <dd>
                        {m.value} {m.unit} · {m.location}
                      </dd>
                    </div>
                  ))}
              </dl>
            )
          )}
          {current && canEdit && (
            <>
              {episode.rules.mobile_capture !== false && (
                <UploadForm
                  key={current.id}
                  episode={episode}
                  note={current}
                  onChanged={onChanged}
                />
              )}
              <button
                disabled={busy}
                type="button"
                onClick={() => review("submit")}
              >
                Enviar borrador a revisión
              </button>
            </>
          )}
          {canReview && (
            <form
              className="clinical-fields"
              onSubmit={(event) => {
                event.preventDefault();
                const f = new FormData(event.currentTarget);
                const action = String(f.get("decision"));
                const evidence: Record<
                  string,
                  FormDataEntryValue | boolean | null
                > =
                  paperOriginal && action === "sign"
                    ? {
                        paper_code: f.get("paper_code"),
                        paper_reference: f.get("paper_reference"),
                        paper_signed_on: f.get("paper_signed_on"),
                        paper_compared: f.has("paper_compared"),
                      }
                    : {};
                review(action, String(f.get("message") || ""), evidence);
              }}
            >
              <label>
                Decisión
                <select name="decision">
                  <option value="sign">
                    {paperOriginal
                      ? "Confirmar cotejo del original firmado"
                      : "Firmar revisión del ensayo"}
                  </option>
                  <option value="return">Devolver al autor</option>
                </select>
              </label>
              <label>
                Motivo si devuelve
                <textarea name="message" rows={2} maxLength={500} />
              </label>
              {paperOriginal && (
                <fieldset>
                  <legend>Original firmado en papel</legend>
                  <a
                    href={`/api/v1/${base}notes/${current.id}/paper/`}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    Abrir hoja para imprimir y firmar
                  </a>
                  <label>
                    Código de cotejo
                    <input
                      name="paper_code"
                      minLength={12}
                      maxLength={12}
                      autoComplete="off"
                    />
                  </label>
                  <label>
                    Referencia y ubicación del original
                    <input name="paper_reference" maxLength={400} />
                  </label>
                  <label>
                    Fecha de firma
                    <input type="date" name="paper_signed_on" />
                  </label>
                  <label className="checkrow">
                    <input type="checkbox" name="paper_compared" />
                    Cotejé esta versión y sus firmas con el original
                    resguardado.
                  </label>
                </fieldset>
              )}
              <button disabled={busy}>Registrar revisión</button>
            </form>
          )}
          {current?.signed_at && (
            <p>
              {paperOriginal ? "Cotejó" : "Revisó"} {current.signer} ·{" "}
              {dateLabel(current.signed_at, episode.timezone)}
            </p>
          )}
        </article>
      )}
    </section>
  );
}
