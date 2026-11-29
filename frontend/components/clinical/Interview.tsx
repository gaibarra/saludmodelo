"use client";

import { FormEvent, useState } from "react";
import { api } from "../../lib/api";
import { EpisodeDetails, episodePath } from "./types";

const historyFields = {
  complaint: "¿Qué le trae hoy?",
  functional_goal: "¿Qué actividad le gustaría recuperar?",
  onset: "Inicio, evolución y mecanismo",
  family_history: "Antecedentes heredofamiliares",
  medical_history: "Antecedentes personales y padecimientos",
  habits: "Hábitos, sueño y actividad",
  treatments: "Tratamientos previos y actuales",
  medications: "Medicamentos",
  allergies: "Alergias y precauciones",
  systems: "Interrogatorio por aparatos y sistemas",
  diagnostic_source: "Diagnóstico documentado o referido y su fuente",
  other_reported_services:
    "Otros servicios referidos por el paciente, pendientes de verificar",
};
const socioeconomicFields = {
  group: "Grupo familiar y dependientes",
  contributors: "Personas económicamente productivas",
  home: "Vivienda y cuartos",
  services: "Servicios de la vivienda",
  mobility: "Transporte",
  occupation: "Ocupación",
  income: "Ingresos",
  coverage: "Cobertura de salud",
  result: "Puntaje, decisión vigente y observaciones",
};
const authorizationLabels: Record<string, string> = {
  rules: "Reglamento interno",
  privacy: "Aviso de privacidad",
  treatment: "Atención y tratamiento",
  media: "Fotos y videos clínicos",
  teaching: "Uso docente",
  research: "Investigación",
  publication: "Publicación o difusión",
};
function fields(data: FormData, keys: string[]) {
  return Object.fromEntries(
    keys.map((name) => [name, String(data.get(name) || "").trim()]),
  );
}

export function Interview({
  episode,
  onChanged,
}: {
  episode: EpisodeDetails;
  onChanged: () => Promise<void>;
}) {
  const [step, setStep] = useState(episode.identity.sex ? 1 : 0);
  const [pain, setPain] = useState(String(episode.intake.pain || "unknown"));
  const [swelling, setSwelling] = useState(
    String(episode.intake.swelling || "unknown"),
  );
  const [screening, setScreening] = useState(
    String(episode.intake.screening || "pending"),
  );
  const [purpose, setPurpose] = useState("rules");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const archive = episode.role === "archive" || episode.role === "reviewer";
  const edit = episode.enabled && episode.role !== "reviewer";
  const intake = episode.intake;
  const socio =
    typeof intake.socioeconomic === "object" ? intake.socioeconomic : {};
  const base = episodePath(episode.id);
  const active = ["draft", "active"].includes(episode.status);

  async function save(event: FormEvent<HTMLFormElement>, part: number) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    setMessage("");
    try {
      if (part === 0) {
        if (!data.get("birth_date") && !data.get("age"))
          throw Error("Indique fecha de nacimiento o edad comprobada.");
        await api(base, "PATCH", {
          revision: episode.revision,
          identity_revision: episode.identity_revision,
          identity: {
            ...fields(data, [
              "sex",
              "address",
              "informant",
              "representative",
              "representation_evidence",
              "accommodations",
            ]),
            ...(data.get("birth_date")
              ? { birth_date: data.get("birth_date") }
              : { age: Number(data.get("age")) }),
          },
        });
        if (!archive && active) setStep(1);
      } else if (part === 1) {
        const socioeconomic = fields(
          data,
          Object.keys(socioeconomicFields).map((key) => "socio_" + key),
        );
        await api(base, "PATCH", {
          revision: episode.revision,
          intake: {
            ...fields(data, [
              ...Object.keys(historyFields),
              "pain_details",
              "swelling_details",
              "screening_note",
            ]),
            pain,
            swelling,
            screening,
            ...(episode.role === "professional" &&
            episode.rules.socioeconomic_required &&
            Object.values(socioeconomic).some(Boolean)
              ? {
                  socioeconomic: Object.fromEntries(
                    Object.entries(socioeconomic).map(([key, value]) => [
                      key.slice(6),
                      value,
                    ]),
                  ),
                }
              : {}),
          },
        });
        setStep(2);
      } else {
        await api(base + "authorizations/", "POST", {
          ...fields(data, ["decision", "signed_by", "capacity", "evidence"]),
          purpose,
          document_version: episode.documents[purpose].version,
          revision: episode.revision,
        });
      }
      setMessage("Datos guardados.");
      await onChanged();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-label="Entrevista y autorizaciones">
      <h2>{archive ? "Identidad del legajo" : "Primera valoración"}</h2>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {message && <p role="status">{message}</p>}
      {!archive && (
        <div className="clinical-actions" aria-label="Pasos de la valoración">
          {["Identidad", "Entrevista", "Autorizaciones"].map((label, index) => (
            <button
              key={label}
              type="button"
              aria-pressed={step === index}
              onClick={() => setStep(index)}
            >
              {index + 1}. {label}
            </button>
          ))}
        </div>
      )}
      {(step === 0 || archive) && (
        <form
          key={"identity-" + episode.revision}
          className="clinical-fields"
          onSubmit={(event) => void save(event, 0)}
        >
          {!archive && episode.documents.privacy && (
            <details open>
              <summary>Consultar aviso de privacidad</summary>
              <p className="clinical-document">
                {episode.documents.privacy.text}
              </p>
            </details>
          )}
          <fieldset
            disabled={
              busy || !edit || (archive ? episode.status !== "import" : !active)
            }
          >
            <legend>Confirmar con el paciente o el expediente fuente</legend>
            <div className="clinical-grid">
              <label>
                Fecha de nacimiento
                <input
                  name="birth_date"
                  type="date"
                  defaultValue={episode.identity.birth_date}
                />
              </label>
              <label>
                Edad si se desconoce la fecha
                <input
                  name="age"
                  type="number"
                  min={0}
                  max={130}
                  defaultValue={episode.identity.age}
                />
              </label>
              <label>
                Sexo registrado
                <input
                  name="sex"
                  required
                  maxLength={40}
                  defaultValue={episode.identity.sex}
                />
              </label>
              <label>
                Domicilio
                <input
                  name="address"
                  required
                  maxLength={500}
                  defaultValue={episode.identity.address}
                />
              </label>
              <label>
                Quién aporta la información
                <input
                  name="informant"
                  required
                  maxLength={200}
                  defaultValue={episode.identity.informant}
                />
              </label>
              <label>
                Representante, si procede
                <input
                  name="representative"
                  maxLength={200}
                  defaultValue={episode.identity.representative}
                />
              </label>
              <label>
                Constancia de representación
                <input
                  name="representation_evidence"
                  maxLength={500}
                  defaultValue={episode.identity.representation_evidence}
                />
              </label>
              <label>
                Apoyos de comunicación o accesibilidad
                <input
                  name="accommodations"
                  maxLength={400}
                  defaultValue={episode.identity.accommodations}
                />
              </label>
            </div>
            <button>
              {archive ? "Guardar identidad" : "Guardar y continuar"}
            </button>
          </fieldset>
        </form>
      )}
      {step === 1 && !archive && (
        <form
          key={"intake-" + episode.revision}
          className="clinical-fields"
          onSubmit={(event) => void save(event, 1)}
        >
          <fieldset disabled={busy || !edit || !active}>
            <legend>Motivo, antecedentes y función</legend>
            <div className="clinical-grid">
              {Object.entries(historyFields).map(([key, label]) => (
                <label key={key}>
                  {label}
                  <textarea
                    name={key}
                    defaultValue={String(intake[key] || "")}
                    required={key === "complaint"}
                    rows={2}
                    maxLength={
                      key === "complaint"
                        ? 1000
                        : key === "functional_goal" || key === "onset"
                          ? 500
                          : key === "other_reported_services"
                            ? 600
                            : [
                                  "medications",
                                  "allergies",
                                  "diagnostic_source",
                                ].includes(key)
                              ? 1000
                              : 1500
                    }
                  />
                </label>
              ))}
            </div>
            <label>
              ¿Refiere dolor?
              <select
                value={pain}
                onChange={(event) => setPain(event.target.value)}
              >
                <option value="unknown">Por determinar</option>
                <option value="no">No</option>
                <option value="yes">Sí</option>
              </select>
            </label>
            {pain === "yes" && (
              <label>
                Zona, irradiación, sensaciones, agravantes y alivio
                <textarea
                  name="pain_details"
                  rows={3}
                  maxLength={1500}
                  defaultValue={String(intake.pain_details || "")}
                />
              </label>
            )}
            <label>
              ¿Hay aumento de volumen?
              <select
                value={swelling}
                onChange={(event) => setSwelling(event.target.value)}
              >
                <option value="unknown">Por determinar</option>
                <option value="no">No</option>
                <option value="yes">Sí</option>
              </select>
            </label>
            {swelling === "yes" && (
              <label>
                Zona, lateralidad, perímetros y observaciones
                <textarea
                  name="swelling_details"
                  rows={3}
                  maxLength={1500}
                  defaultValue={String(intake.swelling_details || "")}
                />
              </label>
            )}
            <label>
              Revisión profesional de alertas
              <select
                value={screening}
                disabled={episode.role !== "professional"}
                onChange={(event) => setScreening(event.target.value)}
              >
                <option value="pending">Pendiente</option>
                <option value="continue">Continuar valoración</option>
                <option value="defer">Aplazar y orientar</option>
                <option value="refer">Referir</option>
              </select>
            </label>
            <label>
              Motivo u observación
              <textarea
                name="screening_note"
                rows={2}
                maxLength={1000}
                defaultValue={String(intake.screening_note || "")}
                required={screening === "defer" || screening === "refer"}
              />
            </label>
            {episode.role === "professional" &&
              episode.rules.socioeconomic_required && (
                <details>
                  <summary>Estudio socioeconómico de primera cita</summary>
                  <div className="clinical-grid">
                    {Object.entries(socioeconomicFields).map(([key, label]) => (
                      <label key={key}>
                        {label}
                        <input
                          name={"socio_" + key}
                          defaultValue={socio[key]}
                          maxLength={400}
                        />
                      </label>
                    ))}
                  </div>
                </details>
              )}
            <button>Guardar y continuar</button>
          </fieldset>
        </form>
      )}
      {step === 2 && !archive && (
        <section aria-label="Autorizaciones por finalidad">
          <ul>
            {episode.authorizations.map((row) => (
              <li key={row.purpose}>
                {authorizationLabels[row.purpose] || row.purpose} ·{" "}
                {row.decision === "accepted"
                  ? "Registrada"
                  : row.decision === "revoked"
                    ? "Revocada"
                    : "Rechazada"}{" "}
                · {row.document_version} · {row.signed_by}
              </li>
            ))}
          </ul>
          {episode.role === "professional" && (
            <form
              className="clinical-fields"
              onSubmit={(event) => void save(event, 2)}
            >
              <label>
                Documento y finalidad
                <select
                  value={purpose}
                  onChange={(e) => setPurpose(e.target.value)}
                >
                  {Object.keys(episode.documents)
                    .filter((key) => authorizationLabels[key])
                    .map((key) => (
                      <option key={key} value={key}>
                        {authorizationLabels[key]}
                      </option>
                    ))}
                </select>
              </label>
              {episode.documents[purpose] && (
                <details>
                  <summary>
                    Leer versión {episode.documents[purpose].version}
                  </summary>
                  <p className="clinical-document">
                    {episode.documents[purpose].text}
                  </p>
                </details>
              )}
              <fieldset
                disabled={
                  busy || !episode.enabled || !episode.documents[purpose]
                }
              >
                <legend>Registrar decisión y evidencia</legend>
                <label>
                  Decisión
                  <select
                    key={purpose}
                    name="decision"
                    defaultValue=""
                    required
                  >
                    <option value="" disabled>
                      Seleccione
                    </option>
                    <option value="accepted">
                      {["rules", "privacy"].includes(purpose)
                        ? "Acuse o entrega registrada"
                        : "Autoriza"}
                    </option>
                    <option value="declined">Rechaza</option>
                    <option value="revoked">Revoca</option>
                  </select>
                </label>
                <label>
                  Nombre completo del firmante
                  <input name="signed_by" required maxLength={200} />
                </label>
                <label>
                  Carácter
                  <select name="capacity">
                    <option value="patient">Paciente</option>
                    <option value="representative">Representante</option>
                  </select>
                </label>
                <label>
                  Referencia de la constancia firmada
                  <textarea name="evidence" required maxLength={500} rows={2} />
                </label>
                <button>Guardar decisión</button>
              </fieldset>
            </form>
          )}
        </section>
      )}
    </section>
  );
}
