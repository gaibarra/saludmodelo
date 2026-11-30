"use client";

import { FormEvent, useRef, useState } from "react";
import Link from "next/link";
import { api } from "../lib/api";
import { friendlyError, RealService } from "../lib/portal";

export default function ServiceRequestWizard({
  catalogue,
  initial,
  open,
  onSaved,
  onOpen,
}: {
  catalogue: RealService[];
  initial: string;
  open: { service_id: number; public_id: string }[];
  onSaved: () => Promise<void>;
  onOpen: (id: string) => void;
}) {
  const matching = catalogue.filter((service) => service.area === initial);
  const [serviceId, setServiceId] = useState(matching.length === 1 ? String(matching[0].id) : "");
  const [day, setDay] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState("");
  const key = useRef<{ body: string; id: string } | null>(null);
  const running = useRef(false);
  const service = catalogue.find((item) => String(item.id) === serviceId);
  const existing = open.find((item) => item.service_id === service?.id);

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (running.current || !service?.request_enabled || existing || saved) return;
    const fields = new FormData(event.currentTarget);
    const payload = {
      service_id: service.id,
      preferred_site: Number(fields.get("site")) || null,
      preferred_day: day || null,
      preferred_time: day ? fields.get("time") || null : null,
      reason: String(fields.get("reason") || "").trim(),
    };
    const body = JSON.stringify(payload);
    if (key.current?.body !== body) key.current = { body, id: crypto.randomUUID() };
    running.current = true;
    setBusy(true);
    setError("");
    try {
      const result = await api<{ id: string }>("public/appointments/", "POST", {
        ...payload, client_key: key.current.id,
      });
      setSaved(result.id);
      try {
        await onSaved();
      } catch {
        setError("La solicitud quedó guardada. Puedes abrirla desde este formulario.");
      }
    } catch (failure) {
      setError(friendlyError(failure));
    } finally {
      running.current = false;
      setBusy(false);
    }
  }

  const today = new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Merida" }).format(new Date());
  return (
    <section className="portal-box" aria-labelledby="request-heading">
      <h2 id="request-heading">Solicitar cita</h2>
      <form onSubmit={send}>
        <fieldset disabled={busy}>
          <label>
            Servicio
            <select required value={serviceId} onChange={(event) => {
              setServiceId(event.target.value);
              setSaved("");
              setError("");
              setDay("");
            }}>
              <option value="">Elegir servicio</option>
              {[...new Set(catalogue.map((item) => item.school_name))].map((school) => (
                <optgroup key={school} label={school}>
                  {catalogue.filter((item) => item.school_name === school).map((item) => (
                    <option key={item.id} value={item.id}>{item.name}</option>
                  ))}
                </optgroup>
              ))}
            </select>
          </label>
          {service && !service.request_enabled && (
            <p>Aún no recibe solicitudes. <Link href="/portal/directorio">Ver contacto del servicio</Link></p>
          )}
          {service?.request_enabled && !existing && !saved && (
            <div key={service.id}>
              <label>
                Fecha preferida
                <input type="date" min={today} value={day} onChange={(event) => setDay(event.target.value)} />
              </label>
              {day ? (
                <button type="button" onClick={() => setDay("")}>Cualquier horario</button>
              ) : <p>Cualquier horario</p>}
              {day && <label>Hora preferida (opcional)<input name="time" type="time" /></label>}
              {service.sites.length > 1 && (
                <label>
                  Sede preferida
                  <select name="site">
                    <option value="">Cualquiera</option>
                    {service.sites.map((site) => <option key={site.id} value={site.id}>{site.name}</option>)}
                  </select>
                </label>
              )}
              {service.sites.length === 1 && <input type="hidden" name="site" value={service.sites[0].id} />}
              <details>
                <summary>Agregar nota opcional</summary>
                <label>Nota para agenda<textarea name="reason" maxLength={500} /></label>
              </details>
            </div>
          )}
          {saved ? (
            <p role="status">Solicitud recibida. Agenda te responderá aquí.</p>
          ) : !existing && (
            <button className="portal-button" disabled={busy || !service?.request_enabled}>
              {busy ? "Enviando…" : "Enviar solicitud"}
            </button>
          )}
          {(saved || existing) && (
            <button type="button" onClick={() => onOpen(saved || existing!.public_id)}>
              Ver solicitud
            </button>
          )}
        </fieldset>
      </form>
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
