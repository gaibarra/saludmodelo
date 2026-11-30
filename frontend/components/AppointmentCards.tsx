"use client";
import { FormEvent, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { api } from "../lib/api";
import { friendlyError } from "../lib/portal";
import { statusName } from "../app/portal/data";
import StatusBadge, { appointmentTone } from "./StatusBadge";
export type Resource = {
  id: number;
  name: string;
  site: number;
  site_name: string;
  school: number;
  kind: string;
  professional: number | null;
  services: number[];
  active: boolean;
  etag: number;
};
export type Proposal = {
  id: number;
  previous: number | null;
  status: string;
  site: number;
  site_name: string;
  timezone: string;
  starts: string;
  ends: string;
  expires_at: string;
  instructions: string;
  acceptance_channel: string;
  accepted_at: string | null;
};
export type Appointment = {
  id: string;
  school_name?: string;
  server_time?: string;
  allowed_actions?: string[];
  pending_reply?: boolean;
  latest_message?: {
    sender: string;
    message: string;
    created_at: string;
  } | null;
  schedule_finished?: boolean;
  service_id: number | null;
  service_name: string;
  preferred_site?: number | null;
  preferred_site_name: string;
  preferred_day: string | null;
  preferred_time?: string | null;
  status: string;
  reason: string;
  availability: string;
  etag: number;
  created_at: string;
  first_response_at: string | null;
  confirmed_start?: string | null;
  patient_name?: string;
  patient_phone?: string;
  patient_email?: string;
  can_operate?: boolean;
  coverage_issue?: string;
  legacy_review: boolean;
  proposals: Proposal[];
  events: {
    sender?: string;
    action: string;
    message: string;
    internal_note?: string;
    actor?: string;
    created_at: string;
    channel: string;
  }[];
};
const proposalNames: Record<string, string> = {
  held: "Reservada",
  accepted: "Aceptada",
  expired: "Vencida",
  released: "Liberada",
  cancelled: "Cancelada",
  completed: "Asistencia registrada",
};
const titles: Record<string, string> = {
  request_information: "Pedir información",
  respond: "Enviar información",
  propose: "Proponer cita",
  accept: "Aceptar propuesta",
  accept_phone: "Confirmar aceptación por teléfono",
  another_option: "Solicitar otra opción",
  decline: "No disponible",
  withdraw: "Retirar solicitud",
  cancel: "Cancelar cita",
  reopen: "Solicitar reprogramación",
  attended: "Registrar asistencia",
  absent: "Registrar inasistencia",
  contact: "Registrar llamada",
  note: "Nota interna",
  message: "Enviar aclaración",
  reply: "Responder aclaración",
};
export function AppointmentCard({
  row,
  staff = false,
  resources = [],
  refresh,
  onOpenRequest,
}: {
  row: Appointment;
  staff?: boolean;
  resources?: Resource[];
  refresh: () => Promise<void>;
  onOpenRequest?: (id: string) => void;
}) {
  const [action, setAction] = useState("");
  const [actionVersion, setActionVersion] = useState(row.etag);
  const [clock, setClock] = useState(Date.now());
  const received = useRef({ time: Date.now(), server: row.server_time });
  useEffect(() => {
    received.current = { time: Date.now(), server: row.server_time };
    setClock(Date.now());
  }, [row.server_time]);
  useEffect(() => {
    const t = setInterval(() => setClock(Date.now()), 15000);
    return () => clearInterval(t);
  }, []);
  const now = received.current.server
    ? new Date(received.current.server).getTime() +
      clock -
      received.current.time
    : clock;
  const changed = Boolean(action && actionVersion !== row.etag);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [conflict, setConflict] = useState("");
  const [site, setSite] = useState("");
  const key = useRef<{ body: string; key: string } | null>(null);
  const p = row.proposals.at(-1);
  const workable = !staff || row.can_operate;
  const canBook = staff && row.can_operate && row.service_id !== null &&
    ["pending", "information"].includes(row.status);
  let choices = staff
    ? ["pending", "information", "proposed"].includes(row.status)
      ? [
          ...(row.status === "pending"
            ? ["propose", "request_information"]
            : []),
          "decline",
          "contact",
          "note",
        ]
      : row.status === "confirmed"
        ? ["cancel", "attended", "absent", "contact", "note"]
        : row.status === "cancelled"
          ? ["reopen", "contact", "note"]
          : ["attended", "absent"].includes(row.status)
            ? ["attended", "absent", "note"]
            : ["note"]
    : row.status === "pending"
      ? ["withdraw"]
      : row.status === "information"
        ? ["respond", "withdraw"]
        : row.status === "proposed"
          ? ["accept", "another_option", "withdraw"]
          : row.status === "confirmed"
            ? ["cancel"]
            : row.status === "cancelled"
              ? ["reopen"]
              : [];
  if (staff && row.status === "proposed") choices.unshift("accept_phone");
  if (!staff && row.allowed_actions) choices = row.allowed_actions;
  if (
    staff &&
    row.can_operate &&
    ["pending", "information", "proposed", "confirmed"].includes(row.status)
  )
    choices.push("reply");
  choices = choices.filter((a) => {
    if (["accept", "accept_phone", "another_option"].includes(a))
      return Boolean(p && p.status === "held" && +new Date(p.expires_at) > now);
    if (a === "cancel")
      return Boolean(
        (p?.starts || row.confirmed_start) &&
        +new Date((p?.starts || row.confirmed_start)!) > now,
      );
    if (a === "attended") return Boolean(p && +new Date(p.starts) <= now);
    if (a === "absent") return Boolean(p && +new Date(p.ends) <= now);
    return true;
  });
  const offered = resources.filter(
    (r) => r.active && r.services.includes(row.service_id || 0),
  );
  const sites = [...new Set(offered.map((r) => r.site))];
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy || changed || !choices.includes(action)) return;
    setBusy(true);
    setError("");
    setConflict("");
    const f = new FormData(e.currentTarget);
    const v: Record<string, unknown> = {
      version: actionVersion,
      action,
    };
    if (action !== "accept_phone") v.message = f.get("message") || "";
    if (action === "propose")
      Object.assign(v, {
        starts: new Date(String(f.get("starts"))).toISOString(),
        ends: new Date(String(f.get("ends"))).toISOString(),
        site: Number(f.get("site")),
        resources: f.getAll("resource").map(Number),
        instructions: f.get("instructions") || "",
      });
    if (action === "accept" || action === "accept_phone") v.proposal = p?.id;
    if (action === "accept_phone")
      Object.assign(v, {
        contact_person: f.get("contact_person"),
        contact_result: f.get("contact_result"),
      });
    if (action === "contact")
      Object.assign(v, {
        contact_at: new Date(String(f.get("contact_at"))).toISOString(),
        contact_person: f.get("contact_person"),
        contact_result: f.get("contact_result"),
      });
    const body = JSON.stringify(v);
    if (key.current?.body !== body)
      key.current = { body, key: crypto.randomUUID() };
    v.client_key = key.current.key;
    try {
      await api(
        `${staff ? "staff" : "public"}/appointments/${row.id}/${staff ? "decision" : "actions"}/`,
        "POST",
        v,
      );
      key.current = null;
      setAction("");
      await refresh();
    } catch (e) {
      setError((e as Error).message);
      try {
        const data = JSON.parse((e as Error).message);
        if (!staff && typeof data.conflicting_request === "string")
          setConflict(data.conflicting_request);
      } catch {}
      try {
        await refresh();
      } catch {
        /* Preserve the form and original error when offline. */
      }
    } finally {
      setBusy(false);
    }
  }
  return (
    <article className="portal-request">
      <h3>{row.service_name}</h3>
      {row.school_name && <p>{row.school_name}</p>}
      {staff && row.pending_reply && (
        <p role="status">
          <strong>Aclaración pendiente de respuesta</strong>
        </p>
      )}
      {row.schedule_finished && (
        <p>Horario concluido; asistencia pendiente de registrar.</p>
      )}
      <strong>
        {staff ? (
          <StatusBadge tone={appointmentTone(row.status)}>{statusName[row.status] || row.status}</StatusBadge>
        ) : statusName[row.status] || row.status}
      </strong>
      {staff && (
        <p>
          {row.patient_name}
          <br />
          {row.patient_email} · {row.patient_phone}
        </p>
      )}
      <p>
        Solicitud: {new Date(row.created_at).toLocaleString("es-MX")}
        {staff &&
          row.first_response_at &&
          ` · Primera respuesta: ${Math.max(0, Math.round((+new Date(row.first_response_at) - +new Date(row.created_at)) / 60000))} minutos`}
      </p>
      <p>
        Sede preferida: {row.preferred_site_name}
        {row.preferred_day ? ` · Día preferido: ${row.preferred_day}` : ""}
        {row.preferred_time ? ` · Hora preferida: ${row.preferred_time.slice(0, 5)}` : ""}
      </p>
      {row.reason && <p>Motivo general: {row.reason}</p>}
      {row.availability && <p>Disponibilidad: {row.availability}</p>}
      {staff && row.coverage_issue && <p role="status">{row.coverage_issue}</p>}
      {row.legacy_review && (
        <p>
          Registro histórico pendiente de revisión. No se ha inferido
          aceptación.
        </p>
      )}
      {p && (
        <section>
          <h4>Última propuesta</h4>
          <p>
            {new Date(p.starts).toLocaleString("es-MX", {
              timeZone: p.timezone,
            })}{" "}
            a{" "}
            {new Date(p.ends).toLocaleString("es-MX", { timeZone: p.timezone })}{" "}
            · {p.site_name} (hora local de la sede)
          </p>
          <p>{p.instructions}</p>
          {p.status === "held" && (
            <p>
              {+new Date(p.expires_at) <= now
                ? "Propuesta vencida desde "
                : "Acepta antes de "}
              {new Date(p.expires_at).toLocaleString("es-MX", {
                timeZone: p.timezone,
              })}
              .
            </p>
          )}
          {p.accepted_at && (
            <p>
              Aceptación:{" "}
              {p.acceptance_channel === "phone"
                ? "por teléfono"
                : p.acceptance_channel === "in_person"
                  ? "en persona"
                : "desde la cuenta"}{" "}
              · {new Date(p.accepted_at).toLocaleString("es-MX")}
            </p>
          )}
        </section>
      )}
      {row.latest_message && (
        <section>
          <h4>Último mensaje</h4>
          <p>
            <strong>{row.latest_message.sender}</strong>:{" "}
            {row.latest_message.message}
          </p>
        </section>
      )}
      <details>
        <summary>Historial de solicitudes y citas</summary>
        {row.proposals.map((proposal) => (
          <p key={proposal.id}>
            Propuesta {proposal.id}:{" "}
            {new Date(proposal.starts).toLocaleString("es-MX", {
              timeZone: proposal.timezone,
            })}{" "}
            · {proposal.site_name} ·{" "}
            {staff ? (
              <StatusBadge tone={appointmentTone(proposal.status)}>
                {proposalNames[proposal.status] || proposal.status}
              </StatusBadge>
            ) : proposalNames[proposal.status] || proposal.status}
            {proposal.previous
              ? ` · Sustituye propuesta ${proposal.previous}`
              : ""}
          </p>
        ))}
        {row.events.map((event, i) => (
          <p key={i}>
            {new Date(event.created_at).toLocaleString("es-MX")} ·{" "}
            {staff ? event.actor || "" : event.sender || "Sistema"}:{" "}
            {event.message}
            {event.internal_note && (
              <strong> · Interno: {event.internal_note}</strong>
            )}
          </p>
        ))}
      </details>
      {changed && (
        <p role="alert">
          La solicitud cambió. Tu texto se conserva. Revisa el estado y la
          propuesta antes de continuar.{" "}
          <button
            type="button"
            onClick={() => {
              setActionVersion(row.etag);
              if (!choices.includes(action)) setAction("");
            }}
          >
            Ya revisé los cambios
          </button>
        </p>
      )}
      {canBook && (
        <p>
          <Link className="portal-button" href={`/calendario?solicitud=${row.id}`}>
            Agendar y confirmar cita
          </Link>
        </p>
      )}
      {workable && (choices.length > 0 || action) && (
        <form onSubmit={submit}>
          <fieldset
            disabled={busy}
            style={{ border: 0, padding: 0, margin: 0 }}
          >
            {canBook && (
              <p>
                Si la persona está presente o al teléfono, puedes acordar el horario
                y confirmar la cita en ese momento.
              </p>
            )}
            {staff &&
              choices.includes("accept_phone") &&
              action !== "accept_phone" && (
                <section>
                  <p>
                    El usuario puede aceptar desde su cuenta. Si ya aceptó por
                    teléfono, registra su aceptación para confirmar la cita.
                  </p>
                  <button
                    type="button"
                    className="portal-button"
                    disabled={busy || changed}
                    onClick={() => {
                      setAction("accept_phone");
                      setActionVersion(row.etag);
                      setError("");
                    }}
                  >
                    Confirmar aceptación por teléfono
                  </button>
                </section>
              )}
            <label>
              Acción
              <select
                aria-label={`Acción ${row.id}`}
                value={action}
                onChange={(e) => {
                  setAction(e.target.value);
                  setActionVersion(row.etag);
                  setError("");
                }}
                required
              >
                <option value="">Seleccionar</option>
                {choices.map((a) => (
                  <option key={a} value={a}>
                    {titles[a]}
                  </option>
                ))}
              </select>
            </label>
            {action && (
              <>
                {["message", "reply"].includes(action) && (
                  <p>
                    Escribe una aclaración sobre esta solicitud, sin historia
                    clínica ni documentos. No es un chat de respuesta inmediata.
                  </p>
                )}
                {action === "accept" && p && (
                  <label>
                    <input type="checkbox" required /> Confirmo que acepto la
                    fecha, hora, duración y sede de esta propuesta.
                  </label>
                )}
                {action !== "accept_phone" && (
                  <label>
                    {action === "note" ? "Nota interna" : "Motivo o mensaje"}
                    <textarea
                      name="message"
                      maxLength={2000}
                      required={
                        !["accept", "propose", "attended", "absent"].includes(
                          action,
                        ) || ["attended", "absent"].includes(row.status)
                      }
                    />
                  </label>
                )}
                {action === "propose" && (
                  <>
                    <p>
                      Capture las horas en la zona de este dispositivo:{" "}
                      {Intl.DateTimeFormat().resolvedOptions().timeZone}.
                    </p>
                    <label>
                      Inicio
                      <input name="starts" type="datetime-local" required />
                    </label>
                    <label>
                      Fin
                      <input name="ends" type="datetime-local" required />
                    </label>
                    <label>
                      Sede
                      <select
                        aria-label="Sede"
                        name="site"
                        value={site}
                        onChange={(e) => setSite(e.target.value)}
                        required
                      >
                        <option value="">Seleccionar</option>
                        {sites.map((id) => (
                          <option key={id} value={id}>
                            {offered.find((r) => r.site === id)?.site_name}
                          </option>
                        ))}
                      </select>
                    </label>
                    <fieldset>
                      <legend>Recursos a reservar</legend>
                      {offered
                        .filter((r) => r.site === Number(site))
                        .map((r) => (
                          <label key={r.id}>
                            <input
                              type="checkbox"
                              name="resource"
                              value={r.id}
                            />
                            {r.name}
                          </label>
                        ))}
                    </fieldset>
                    <label>
                      Instrucciones
                      <textarea name="instructions" maxLength={2000} />
                    </label>
                  </>
                )}
                {action === "accept_phone" && (
                  <>
                    <p>
                      La fecha y hora de la llamada se registran al confirmar.
                    </p>
                    <label>
                      Persona que aceptó la cita
                      <input name="contact_person" maxLength={150} required />
                    </label>
                    <label>
                      <input
                        type="checkbox"
                        name="contact_result"
                        value="accepted"
                        required
                      />
                      Hablé con el usuario y aceptó expresamente esta fecha,
                      hora y sede.
                    </label>
                  </>
                )}
                {action === "contact" && (
                  <>
                    <p>
                      Registrar una llamada no confirma la cita. Si el usuario
                      aceptó una propuesta vigente, utiliza «Confirmar
                      aceptación por teléfono».
                    </p>
                    <label>
                      Fecha y hora de llamada
                      <input
                        name="contact_at"
                        type="datetime-local"
                        step="1"
                        required
                      />
                    </label>
                    <label>
                      Persona contactada (o destinatario si no respondió)
                      <input name="contact_person" maxLength={150} required />
                    </label>
                    <label>
                      Resultado
                      <select aria-label="Resultado" name="contact_result">
                        <option value="no_answer">No respondió</option>
                        <option value="contacted">
                          Contacto realizado, sin aceptación
                        </option>
                      </select>
                    </label>
                  </>
                )}
                {action === "cancel" && (
                  <p>
                    Se liberará el horario. Para reprogramar deberás solicitar
                    una nueva propuesta y aceptarla.
                  </p>
                )}
                <button
                  className="portal-button"
                  disabled={busy || changed || !choices.includes(action)}
                >
                  {busy ? "Guardando…" : titles[action]}
                </button>
              </>
            )}
          </fieldset>
        </form>
      )}
      {error && (
        <p role="alert">
          {friendlyError(error)}{" "}
          {conflict && onOpenRequest && (
            <button type="button" onClick={() => onOpenRequest(conflict)}>
              Ver mi cita incompatible
            </button>
          )}
        </p>
      )}
    </article>
  );
}
