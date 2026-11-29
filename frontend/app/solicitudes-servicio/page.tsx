"use client";
import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { api, setCsrf } from "../../lib/api";
import {
  AppointmentCard,
  Appointment,
  Resource,
} from "../../components/AppointmentCards";
import "../portal/portal.css";
type Board = {
  results: Appointment[];
  services: {
    id: number;
    name: string;
    school: number;
    coverage_issue: string;
    can_operate: boolean;
  }[];
  resources: Resource[];
};
export default function StaffRequests() {
  const [board, setBoard] = useState<Board>();
  const [error, setError] = useState("");
  const [target, setTarget] = useState<string | null>(null);
  const [filter, setFilter] = useState("");
  const [onlyMessages, setOnlyMessages] = useState(false);
  const [search, setSearch] = useState("");
  const refresh = useCallback(async () => {
    const s = await api<{ authenticated: boolean; csrf: string }>("session/");
    setCsrf(s.csrf);
    if (!s.authenticated) throw Error("Ingresa con tu cuenta del personal.");
    const selected=new URLSearchParams(window.location.search).get("request");
    setTarget(selected);
    try {setBoard(await api<Board>("staff/appointments/"+(selected?`?request=${encodeURIComponent(selected)}`:"")));setError("");}
    catch {setBoard(undefined);throw new Error("La solicitud no está disponible o ya no tienes acceso. Vuelve a Mis pendientes.");}
  }, []);
  useEffect(() => {
    refresh().catch((e) => setError((e as Error).message));
  }, [refresh]);
  useEffect(() => {
    const t = setInterval(() => {
      if (document.visibilityState === "visible")
        refresh().catch((e) => setError(e.message));
    }, 60000);
    return () => clearInterval(t);
  }, [refresh]);
  return (
    <main className="salud-portal portal-staff">
      <Link href="/personal">← Personal</Link>
      <p><Link href="/calendario">Abrir calendario de citas →</Link></p><h1>Atención y agenda</h1>
      <p><Link href="/personal?seccion=pendientes&espacio=personal">Mis pendientes</Link>{target&&<> · <Link href="/solicitudes-servicio">Ver todas las solicitudes autorizadas</Link></>}</p>
      <p>
        La Dirección consulta la operación. Sólo el responsable de atención y
        agenda o su suplente vigente puede gestionar citas. Una cuenta creada no
        equivale a una cita.
      </p>
      {error && <p role="alert">{error}</p>}
      {board && (
        <>
          <section>
            <h2>Cobertura de servicios</h2>
            {board.services.map((s) => (
              <p key={s.id}>
                {s.name}: {s.coverage_issue || "Recibe solicitudes"} ·{" "}
                {s.can_operate ? "Puedes gestionar" : "Sólo consulta"}
              </p>
            ))}
          </section>
          <label>
            Servicio
            <select value={filter} onChange={(e) => setFilter(e.target.value)}>
              <option value="">Todos los autorizados</option>
              {board.services.map((s) => (
                <option value={s.id} key={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Buscar persona
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </label>
          <p>
            {
              board.results.filter((r) =>
                ["pending", "information", "proposed"].includes(r.status),
              ).length
            }{" "}
            solicitudes pendientes de resolución.
          </p>
          <label>
            <input
              type="checkbox"
              checked={onlyMessages}
              onChange={(e) => setOnlyMessages(e.target.checked)}
            />{" "}
            Sólo aclaraciones pendientes de respuesta
          </label>
          <div className="portal-request-list">
            {board.results
              .filter(
                (r) =>
                  (!onlyMessages || Boolean(r.pending_reply)) &&
                  (!filter || r.service_id === Number(filter)) &&
                  (!search ||
                    (r.patient_name || "")
                      .normalize("NFD")
                      .replace(/[\u0300-\u036f]/g, "")
                      .toLowerCase()
                      .includes(
                        search
                          .normalize("NFD")
                          .replace(/[\u0300-\u036f]/g, "")
                          .toLowerCase(),
                      )),
              )
              .map((row) => (
                <AppointmentCard
                  key={row.id}
                  row={row}
                  staff
                  resources={board.resources}
                  refresh={refresh}
                />
              ))}
          </div>
          {board.results.length === 0 && (
            <p>No hay solicitudes para tus servicios.</p>
          )}
        </>
      )}
    </main>
  );
}
