"use client";
import { FormEvent, useRef, useState } from "react";
import Link from "next/link";
import { api } from "../lib/api";
import { friendlyError, RealService } from "../lib/portal";
type Draft = {
  site: string;
  day: string;
  reason: string;
  availability: string;
};
type Outcome = { id?: string; error?: string };
const empty = (): Draft => ({
  site: "",
  day: "",
  reason: "",
  availability: "",
});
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
  const matching = catalogue.filter((s) => s.area === initial);
  const [selected, setSelected] = useState<number[]>(
    matching.length === 1 &&
      matching[0].request_enabled &&
      !open.some((r) => r.service_id === matching[0].id)
      ? [matching[0].id]
      : [],
  );
  const [drafts, setDrafts] = useState<Record<number, Draft>>({});
  const [outcomes, setOutcomes] = useState<Record<number, Outcome>>({});
  const [review, setReview] = useState(false),
    [busy, setBusy] = useState(false),
    [query, setQuery] = useState(""),
    [notice, setNotice] = useState("");
  const keys = useRef<Record<number, { body: string; key: string }>>({});
  const running = useRef(false);
  const fold = (v: string) =>
    v
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
  const chosen = catalogue.filter((s) => selected.includes(s.id));
  function change(id: number, field: keyof Draft, value: string) {
    setDrafts((old) => ({
      ...old,
      [id]: { ...(old[id] || empty()), [field]: value },
    }));
    setOutcomes((old) => ({ ...old, [id]: {} }));
  }
  async function send() {
    if (running.current) return;
    running.current = true;
    setBusy(true);
    setNotice("");
    try {
      for (const service of chosen) {
        if (outcomes[service.id]?.id) continue;
        const d = drafts[service.id] || empty();
        const payload = {
          service_id: service.id,
          preferred_site: d.site ? Number(d.site) : null,
          preferred_day: d.day || null,
          reason: d.reason,
          availability: d.availability,
        };
        const body = JSON.stringify(payload);
        if (keys.current[service.id]?.body !== body)
          keys.current[service.id] = { body, key: crypto.randomUUID() };
        try {
          const result = await api<{ id: string }>(
            "public/appointments/",
            "POST",
            { ...payload, client_key: keys.current[service.id].key },
          );
          setOutcomes((old) => ({ ...old, [service.id]: { id: result.id } }));
        } catch (e) {
          setOutcomes((old) => ({
            ...old,
            [service.id]: { error: friendlyError(e) },
          }));
        }
      }
      try {
        await onSaved();
      } catch {
        setNotice(
          "El resultado de cada envío aparece abajo. No vuelvas a enviar los que ya se guardaron; actualiza Mis solicitudes.",
        );
      }
    } finally {
      running.current = false;
      setBusy(false);
    }
  }
  function reset() {
    setSelected([]);
    setDrafts({});
    setOutcomes({});
    setReview(false);
    keys.current = {};
    setNotice("");
  }
  return (
    <section className="portal-box" aria-labelledby="request-heading">
      <h2 id="request-heading">Solicitar servicios</h2>
      <p>
        Puedes elegir varios. Cada servicio revisará su propia solicitud. Crear
        tu cuenta o enviar una solicitud no confirma una cita.
      </p>
      {!review ? (
        <form
          onSubmit={(e: FormEvent) => {
            e.preventDefault();
            setReview(true);
          }}
        >
          <fieldset disabled={busy}>
            <legend>1. Elige los servicios</legend>
            <label>
              Buscar servicio
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
            </label>
            {[...new Set(catalogue.map((s) => s.school_name))].map((school) => (
              <section key={school}>
                <h3>{school}</h3>
                {catalogue
                  .filter(
                    (s) =>
                      s.school_name === school &&
                      fold(s.name).includes(fold(query)),
                  )
                  .map((s) => {
                    const existing = open.find((r) => r.service_id === s.id);
                    return (
                      <div className="portal-service-choice" key={s.id}>
                        <label>
                          <input
                            type="checkbox"
                            checked={selected.includes(s.id)}
                            disabled={
                              (!s.request_enabled || !!existing) &&
                              !selected.includes(s.id)
                            }
                            onChange={(e) => {
                              setSelected((v) =>
                                e.target.checked
                                  ? [...v, s.id]
                                  : v.filter((id) => id !== s.id),
                              );
                              setDrafts((v) => ({ ...v, [s.id]: empty() }));
                              setOutcomes((v) => ({ ...v, [s.id]: {} }));
                            }}
                          />
                          {s.name}
                        </label>
                        {existing ? (
                          <button
                            type="button"
                            onClick={() => onOpen(existing.public_id)}
                          >
                            Ver mi solicitud
                          </button>
                        ) : !s.request_enabled ? (
                          <p>
                            Aún no recibe solicitudes.{" "}
                            <Link href="/portal/directorio">
                              Consultar contacto publicado
                            </Link>
                          </p>
                        ) : null}
                      </div>
                    );
                  })}
              </section>
            ))}
            {!catalogue.some((s) => fold(s.name).includes(fold(query))) && (
              <p>No se encontraron servicios.</p>
            )}
            {!catalogue.some((s) => s.request_enabled) && (
              <p>
                Por ahora no hay servicios habilitados para recibir solicitudes.
                Puedes conservar tu cuenta y consultar el directorio.
              </p>
            )}
          </fieldset>
          {chosen.map((s) => {
            const d = drafts[s.id] || empty();
            return (
              <fieldset key={s.id}>
                <legend>2. Preferencias · {s.name}</legend>
                <label>
                  Sede preferida
                  <select
                    value={d.site}
                    onChange={(e) => change(s.id, "site", e.target.value)}
                  >
                    <option value="">Cualquiera</option>
                    {s.sites.map((site) => (
                      <option key={site.id} value={site.id}>
                        {site.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Día preferido (opcional)
                  <input
                    type="date"
                    value={d.day}
                    min={new Date(
                      Date.now() - new Date().getTimezoneOffset() * 60000,
                    )
                      .toISOString()
                      .slice(0, 10)}
                    onChange={(e) => change(s.id, "day", e.target.value)}
                  />
                </label>
                <label>
                  Motivo general, sin historia clínica
                  <textarea
                    required
                    maxLength={500}
                    value={d.reason}
                    onChange={(e) => change(s.id, "reason", e.target.value)}
                  />
                </label>
                <label>
                  Disponibilidad preferida
                  <textarea
                    required
                    maxLength={500}
                    value={d.availability}
                    onChange={(e) =>
                      change(s.id, "availability", e.target.value)
                    }
                  />
                </label>
              </fieldset>
            );
          })}
          <button className="portal-button" disabled={!selected.length}>
            Revisar solicitudes
          </button>
        </form>
      ) : (
        <div>
          <h3>3. Revisa antes de enviar</h3>
          {chosen.map((s) => {
            const d = drafts[s.id] || empty(),
              result = outcomes[s.id];
            return (
              <article key={s.id} className="portal-request">
                <h4>
                  {s.school_name} · {s.name}
                </h4>
                <p>
                  Sede:{" "}
                  {s.sites.find((site) => String(site.id) === d.site)?.name ||
                    "Cualquiera"}{" "}
                  · Día: {d.day || "Sin preferencia"}
                </p>
                <p>Motivo: {d.reason}</p>
                <p>Disponibilidad: {d.availability}</p>
                {result?.id ? (
                  <p role="status">
                    Solicitud guardada; aún no hay cita confirmada.{" "}
                    <button onClick={() => onOpen(result.id!)}>
                      Ver solicitud
                    </button>
                  </p>
                ) : result?.error ? (
                  <p role="alert">
                    No guardada: {result.error}{" "}
                    {open.some((r) => r.service_id === s.id) && (
                      <button
                        onClick={() =>
                          onOpen(
                            open.find((r) => r.service_id === s.id)!.public_id,
                          )
                        }
                      >
                        Ver solicitud existente
                      </button>
                    )}
                  </p>
                ) : null}
              </article>
            );
          })}
          <p role="status">{notice}</p>
          {!chosen.every((s) => outcomes[s.id]?.id) && (
            <>
              <button className="portal-button" disabled={busy} onClick={send}>
                {busy
                  ? "Enviando…"
                  : Object.values(outcomes).some((o) => o.id || o.error)
                    ? "Reintentar pendientes"
                    : "Enviar solicitudes"}
              </button>
              <button
                disabled={busy}
                onClick={() => {
                  setReview(false);
                  setSelected((v) => v.filter((id) => !outcomes[id]?.id));
                }}
              >
                Corregir pendientes
              </button>
            </>
          )}
          {chosen.every((s) => outcomes[s.id]?.id) && (
            <button onClick={reset}>Solicitar otros servicios</button>
          )}
        </div>
      )}
    </section>
  );
}
