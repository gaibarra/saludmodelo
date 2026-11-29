"use client";

import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { dateLabel, Timeline } from "./types";

export function coordinationPath(
  person: number,
  service: number,
  site: number,
) {
  return `clinical/coordination/people/${person}/services/${service}/sites/${site}/`;
}

export function OtherServices({ path, zone }: { path: string; zone: string }) {
  const [result, setResult] = useState<Timeline>();
  const [problem, setProblem] = useState(false);
  useEffect(() => {
    let live = true;
    setResult(undefined);
    setProblem(false);
    api<Timeline>(path)
      .then((value) => {
        if (live) setResult(value);
      })
      .catch(() => {
        if (live) setProblem(true);
      });
    return () => {
      live = false;
    };
  }, [path]);
  if (problem)
    return (
      <p>La coordinación identificada no está disponible para esta ficha.</p>
    );
  if (!result)
    return <p role="status">Consultando otros servicios de Salud…</p>;
  return (
    <section aria-label="Otros servicios de Salud">
      <h3>Otros servicios de Salud</h3>
      {!result.services.length && !result.busy.length && (
        <p>Sin otras atenciones o citas visibles en esta consulta.</p>
      )}
      {result.services.map((service) => (
        <div className="clinical-summary" key={service.service}>
          <strong>{service.service}</strong>
          <p>{service.active ? "En atención" : "Cita programada"}</p>
          {service.appointments.length ? (
            <ul>
              {service.appointments.map((slot) => (
                <li key={slot.starts}>
                  {dateLabel(slot.starts, slot.timezone)} · {slot.site}
                </li>
              ))}
            </ul>
          ) : (
            <p>Sin próxima cita registrada.</p>
          )}
        </div>
      ))}
      {!!result.busy.length && (
        <details>
          <summary>Horarios ocupados</summary>
          <ul>
            {result.busy.map((slot, i) => (
              <li key={i}>
                {dateLabel(slot.starts, zone)} a {dateLabel(slot.ends, zone)}
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}

export type SuggestedSlot = {
  starts: string;
  ends: string;
  shared_day: boolean;
};

export async function suggest(
  person: number,
  service: number,
  site: number,
  resources: number[],
  startingOn: string,
  duration: number,
  sameDay: boolean,
  replacing?: string,
  order?: { before?: string; after?: string },
) {
  return api<{ results: SuggestedSlot[] }>(
    coordinationPath(person, service, site) + "suggestions/",
    "POST",
    {
      resources,
      starting_on: startingOn,
      duration,
      same_day_requested: sameDay,
      ...order,
      ...(replacing ? { replacing } : {}),
    },
  );
}

export function AppointmentOrderFields({ path }: { path: string }) {
  const [slots, setSlots] = useState<{ id: string; label: string }[]>([]);
  useEffect(() => {
    let live = true;
    setSlots([]);
    api<Timeline>(path)
      .then(({ services }) => {
        if (live)
          setSlots(
            services.flatMap((service) =>
              service.appointments.flatMap((slot) =>
                slot.id
                  ? [
                      {
                        id: slot.id,
                        label:
                          service.service +
                          " · " +
                          dateLabel(slot.starts, slot.timezone),
                      },
                    ]
                  : [],
              ),
            ),
          );
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [path]);
  if (!slots.length) return null;
  return (
    <details>
      <summary>Indicar orden de atención</summary>
      <label>
        Esta cita debe ser posterior a
        <select name="clinical_after">
          <option value="">Sin cita de referencia</option>
          {slots.map((slot) => (
            <option key={slot.id} value={slot.id}>
              {slot.label}
            </option>
          ))}
        </select>
      </label>
      <label>
        Esta cita debe ser anterior a
        <select name="clinical_before">
          <option value="">Sin cita de referencia</option>
          {slots.map((slot) => (
            <option key={slot.id} value={slot.id}>
              {slot.label}
            </option>
          ))}
        </select>
      </label>
    </details>
  );
}

export function appointmentOrder(form: FormData) {
  const before = String(form.get("clinical_before") || "");
  const after = String(form.get("clinical_after") || "");
  return before || after
    ? { ...(before ? { before } : {}), ...(after ? { after } : {}) }
    : undefined;
}
