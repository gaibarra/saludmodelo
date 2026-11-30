"use client";

import Link from "next/link";
import { DateTime } from "luxon";
import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { api, setCsrf } from "../../lib/api";
import { friendlyError } from "../../lib/portal";
import "../calendario/calendar.css";

type Visit = {
  id: string;
  name: string;
  service_name: string;
  site_name: string;
  starts: string;
  timezone: string;
};

export default function RoomAgenda() {
  const [visits, setVisits] = useState<Visit[]>();
  const [selected, setSelected] = useState<Visit>();
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const sending = useRef(false);
  const retry = useRef<{ body: string; key: string } | null>(null);
  const refresh = useCallback(async () => {
    try {
      const result = await api<{ results: Visit[] }>("staff/calendar/room/");
      setVisits(result.results);
    } catch (failure) {
      setError(friendlyError(failure));
    }
  }, []);

  useEffect(() => {
    api<{ csrf: string }>("session/").then((response) => {
      setCsrf(response.csrf);
      return refresh();
    }).catch((failure) => setError(friendlyError(failure)));
  }, [refresh]);

  async function suggest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected || sending.current) return;
    const fields = new FormData(event.currentTarget);
    const starts = DateTime.fromISO(String(fields.get("starts")), { zone: selected.timezone });
    if (!starts.isValid) {
      setError("Indique una fecha y hora válidas.");
      return;
    }
    const payload = {
      source: selected.id, starts: starts.toISO(),
      duration: Number(fields.get("duration")), agreed: fields.has("agreed"),
    };
    const body = JSON.stringify(payload);
    if (retry.current?.body !== body) retry.current = { body, key: crypto.randomUUID() };
    sending.current = true;
    setBusy(true);
    setError("");
    try {
      await api("staff/calendar/room/", "POST", { ...payload, client_key: retry.current.key });
      setSelected(undefined);
      setNotice("Sugerencia enviada a agenda. Pendiente de confirmación.");
      retry.current = null;
      await refresh();
    } catch (failure) {
      setError(friendlyError(failure));
    } finally {
      sending.current = false;
      setBusy(false);
    }
  }

  return (
    <main className="cal-shell">
      <header className="cal-header">
        <div><Link href="/personal?seccion=pendientes&espacio=personal">← Mi espacio</Link><h1>Citas desde sala</h1></div>
        <button onClick={refresh} disabled={busy}>Actualizar sesiones</button>
      </header>
      <section className="cal-sidebar" style={{ maxWidth: 640, margin: "auto" }}>
        {error && <p role="alert" className="cal-error">{error}</p>}
        {notice && <p role="status" className="cal-notice">{notice}</p>}
        {selected ? (
          <form onSubmit={suggest}>
            <h2>Sugerir próxima cita</h2>
            <p>{selected.name} · {selected.service_name} · {selected.site_name}</p>
            <fieldset disabled={busy}>
              <label>Fecha y hora en la sede<input type="datetime-local" name="starts" required /></label>
              <label>Duración en minutos<input type="number" name="duration" defaultValue={60} min={1} max={480} required /></label>
              <label className="cal-check"><input type="checkbox" name="agreed" />La persona aceptó este horario en sala</label>
              <button>Enviar a agenda</button>
              <button type="button" onClick={() => setSelected(undefined)}>Volver a sesiones</button>
            </fieldset>
          </form>
        ) : (
          <>
            <h2>Sesiones de hoy</h2>
            {visits?.map((visit) => (
              <button className="cal-pending" key={visit.id} onClick={() => {
                setSelected(visit);
                setNotice("");
                setError("");
              }}>
                {visit.name}
                <small>{DateTime.fromISO(visit.starts).setZone(visit.timezone).toFormat("HH:mm")} · {visit.service_name} · {visit.site_name}</small>
              </button>
            ))}
            {visits?.length === 0 && <p>Sin sesiones del día pendientes de sugerencia.</p>}
            {!visits && !error && <p role="status">Cargando sesiones…</p>}
          </>
        )}
      </section>
    </main>
  );
}
