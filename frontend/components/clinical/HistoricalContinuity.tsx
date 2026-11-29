"use client";

import { FormEvent, useState } from "react";
import { api } from "../../lib/api";
import { dateLabel, EpisodeDetails, episodePath } from "./types";

export function HistoricalContinuity({
  episode,
  onChanged,
}: {
  episode: EpisodeDetails;
  onChanged: () => Promise<void>;
}) {
  const [error, setError] = useState("");
  const [selected, setSelected] = useState("");
  const [busy, setBusy] = useState(false);
  const path = episodePath(episode.id);
  const selectedFile = episode.historical_files.find(
    (file) => file.id === selected,
  );
  const active = ["draft", "active"].includes(episode.status);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const form = new FormData(event.currentTarget);
    try {
      await api(path + "historical-continuity/", "POST", {
        revision: episode.revision,
        document: selected,
        page: Number(form.get("page")),
        ...Object.fromEntries(
          ["assessment", "precautions", "plan", "progress", "scope"].map(
            (key) => [key, form.get(key)],
          ),
        ),
      });
      setSelected("");
      await onChanged();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  if (!episode.historical_files.length) return null;
  return (
    <section aria-label="Expedientes anteriores">
      <h3>Legajos anteriores cotejados</h3>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {episode.historical_files.map((file) => (
        <div className="clinical-summary" key={file.id}>
          <p>
            {file.description} · Folio original {String(file.meta.legacy_folio)}{" "}
            · Volumen {String(file.meta.volume)}
          </p>
          <a href={"/api/v1/" + path + `files/${file.id}/content/`}>
            Consultar legajo
          </a>
          {episode.role === "professional" &&
            active &&
            file.meta.active_case === true && (
              <button onClick={() => setSelected(file.id)}>
                Registrar datos de continuidad
              </button>
            )}
        </div>
      ))}
      {!!episode.historical_continuity.length && (
        <details>
          <summary>Datos clínicos ya cotejados</summary>
          {episode.historical_continuity.map((row) => (
            <div className="clinical-summary" key={row.verified_at}>
              <strong>
                Página {row.page} ·{" "}
                {dateLabel(row.verified_at, episode.timezone)}
              </strong>
              <dl className="clinical-document">
                <dt>Valoración</dt>
                <dd>{row.assessment}</dd>
                <dt>Alergias y precauciones</dt>
                <dd>{row.precautions}</dd>
                <dt>Plan</dt>
                <dd>{row.plan}</dd>
                <dt>Último progreso</dt>
                <dd>{row.progress}</dd>
                <dt>Alcance de las firmas</dt>
                <dd>{row.scope}</dd>
              </dl>
            </div>
          ))}
        </details>
      )}
      {selectedFile && (
        <form className="clinical-fields" onSubmit={submit}>
          <label>
            Página de referencia
            <input
              type="number"
              name="page"
              min={1}
              max={selectedFile.pages || 1}
              required
            />
          </label>
          <label>
            Valoración inicial y mediciones de referencia
            <textarea name="assessment" maxLength={1500} required />
          </label>
          <label>
            Alergias y precauciones documentadas
            <textarea name="precautions" maxLength={1500} required />
          </label>
          <label>
            Plan vigente
            <textarea name="plan" maxLength={1500} required />
          </label>
          <label>
            Último progreso documentado
            <textarea name="progress" maxLength={1500} required />
          </label>
          <label>
            Alcance documentado de los consentimientos
            <textarea name="scope" maxLength={1000} required />
          </label>
          <button disabled={busy}>Guardar cotejo clínico</button>
        </form>
      )}
    </section>
  );
}

export function ReviewAttendance({
  episode,
  onChanged,
}: {
  episode: EpisodeDetails;
  onChanged: () => Promise<void>;
}) {
  const [error, setError] = useState("");
  if (!episode.attendance_review || episode.role !== "professional")
    return null;
  return (
    <form
      className="clinical-fields"
      onSubmit={async (event) => {
        event.preventDefault();
        const data = new FormData(event.currentTarget);
        setError("");
        try {
          await api(episodePath(episode.id) + "attendance-review/", "POST", {
            revision: episode.revision,
            restore: data.get("decision") === "restore",
            reason: data.get("reason"),
          });
          await onChanged();
        } catch (e) {
          setError((e as Error).message);
        }
      }}
    >
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <label>
        Revisión de baja por corrección de asistencia
        <select name="decision">
          <option value="keep">Confirmar la baja</option>
          <option value="restore">Restablecer el episodio</option>
        </select>
      </label>
      <label>
        Motivo y medidas de continuidad
        <input name="reason" maxLength={500} required />
      </label>
      <button>Registrar revisión de baja</button>
    </form>
  );
}
