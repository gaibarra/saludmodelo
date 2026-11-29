"use client";
import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api";
type Session = {
  id: string;
  service_name: string;
  school_name: string;
  site_name: string;
  starts: string;
  ends: string;
  timezone: string;
  status: string;
  revision: number;
  instructions: string;
  expires_at: string | null;
  replaces: string | null;
};
const names: Record<string, string> = {
  held: "Propuesta pendiente de tu aceptación",
  review: "El servicio revisará otra opción",
  confirmed: "Cita confirmada",
  cancelled: "Cancelada",
  attended: "Asistió",
  absent: "No asistió",
  expired: "Propuesta vencida",
};
export function CalendarLink() {
  const [code, setCode] = useState(""),
    [error, setError] = useState("");
  return (
    <section className="portal-box">
      <h3>Vincular citas registradas por la clínica</h3>
      <p>
        Si te agendaron por teléfono o presencialmente sin cuenta, genera un
        código y compártelo con el responsable de agenda. Él comprobará tu ficha
        antes de vincularla. El código vence en diez minutos.
      </p>
      <button
        onClick={async () => {
          try {
            const r = await api<{ code: string }>(
              "public/calendar/link-code/",
              "POST",
            );
            setCode(r.code);
            setError("");
          } catch (e) {
            setError(String(e));
          }
        }}
      >
        Generar código de vinculación
      </button>
      {code && (
        <p role="status">
          Código: <strong>{code}</strong>
        </p>
      )}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
export default function PatientCalendar() {
  const [data, setData] = useState<{ results: Session[]; count: number }>(),
    [error, setError] = useState(""),
    [offset, setOffset] = useState(0),
    [busy, setBusy] = useState(false);
  const refresh = useCallback(async () => {
    try {
      setData(await api("public/calendar/?offset=" + offset));
      setError("");
    } catch (e) {
      setError(String(e));
    }
  }, [offset]);
  useEffect(() => {
    refresh();
    const listener = () => {
      if (document.visibilityState === "visible") refresh();
    };
    const t = setInterval(listener, 60000);
    window.addEventListener("focus", listener);
    return () => {
      clearInterval(t);
      window.removeEventListener("focus", listener);
    };
  }, [refresh]);
  async function action(s: Session, a: string) {
    const reason =
      a === "accept"
        ? "Aceptación desde mi cuenta."
        : window.prompt("Indica el motivo");
    if (!reason) return;
    if (
      a === "accept" &&
      !window.confirm("¿Aceptas la fecha, hora y sede de esta propuesta?")
    )
      return;
    setBusy(true);
    try {
      await api("public/calendar/" + s.id + "/", "POST", {
        action: a,
        revision: s.revision,
        client_key: crypto.randomUUID(),
        channel: "account",
        reason,
      });
      await refresh();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="portal-box">
      <h2>Mis sesiones agendadas</h2>
      <p>
        También puedes llamar o acudir a la clínica para solicitar cambios. No
        necesitas realizarlos desde el móvil.
      </p>
      {error && (
        <p role="alert">
          {error}
          <button onClick={refresh}>Reintentar</button>
        </p>
      )}
      {data?.count === 0 && !error && (
        <p>No tienes sesiones registradas en el calendario.</p>
      )}
      {data?.results.map((s) => (
        <article className="portal-request" key={s.id}>
          <h3>{s.service_name}</h3>
          <p>
            {s.school_name} · {names[s.status]}
          </p>
          <p>
            {new Date(s.starts).toLocaleString("es-MX", {
              timeZone: s.timezone,
            })}{" "}
            —{" "}
            {new Date(s.ends).toLocaleTimeString("es-MX", {
              timeZone: s.timezone,
            })}
            <br />
            {s.site_name}
          </p>
          <p>{s.instructions}</p>
          {s.replaces && (
            <p>
              Es una alternativa: la cita original se conserva hasta que aceptes
              este cambio.
            </p>
          )}
          {s.status === "held" && new Date(s.expires_at!) > new Date() && (
            <>
              <button disabled={busy} onClick={() => action(s, "accept")}>
                Aceptar horario
              </button>
              <button disabled={busy} onClick={() => action(s, "decline")}>
                Solicitar otra opción
              </button>
            </>
          )}
          {s.status === "confirmed" && new Date(s.starts) > new Date() && (
            <button disabled={busy} onClick={() => action(s, "cancel")}>
              Cancelar cita
            </button>
          )}
        </article>
      ))}
      {data && data.count > 30 && (
        <div>
          <button
            disabled={!offset}
            onClick={() => setOffset(Math.max(0, offset - 30))}
          >
            Anterior
          </button>
          <button
            disabled={offset + 30 >= data.count}
            onClick={() => setOffset(offset + 30)}
          >
            Siguiente
          </button>
        </div>
      )}
    </section>
  );
}
