"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { api } from "../lib/api";
import {
  friendlyError,
  RealService,
  PortalSession,
  loadPortalSession,
} from "../lib/portal";
import { Appointment, AppointmentCard } from "./AppointmentCards";
import PatientCalendar, { CalendarLink } from "./PatientCalendar";
import PasswordChange from "./PasswordChange";
import ServiceRequestWizard from "./ServiceRequestWizard";
import { statusName } from "../app/portal/data";
type Summary = {
  results: Appointment[];
  count: number;
  page: number;
  pages: number;
  counts: Record<string, number>;
  open_requests: { service_id: number; public_id: string }[];
};
type Contact = { name: string; email: string; phone: string; version: string };
function ContactForm() {
  const [contact, setContact] = useState<Contact>(),
    [phone, setPhone] = useState(""),
    [message, setMessage] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [latest, setLatest] = useState<Contact>();
  useEffect(() => {
    api<Contact>("public/profile/")
      .then((p) => {
        setContact(p);
        setPhone(p.phone);
      })
      .catch((e) => setError(friendlyError(e)));
  }, []);
  return (
    <section className="portal-box">
      <h2>Mis datos</h2>
      {error && <p role="alert">{error}</p>}
      {message && <p role="status">{message}</p>}
      {contact && (
        <>
          <p>
            <strong>{contact.name}</strong>
            <br />
            Correo de ingreso: {contact.email}
          </p>
          <p>
            El nombre y correo requieren revisión del servicio si necesitan
            corregirse. No crees otra cuenta.
          </p>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (busy) return;
              setBusy(true);
              setError("");
              setMessage("");
              try {
                const p = await api<Contact>("public/profile/", "PATCH", {
                  phone,
                  version: contact.version,
                });
                setContact(p);
                setPhone(p.phone);
                setLatest(undefined);
                setMessage("Teléfono actualizado.");
              } catch (err) {
                setError(friendlyError(err));
                try {
                  const p = await api<Contact>("public/profile/");
                  if (p.version !== contact.version) setLatest(p);
                } catch {
                  /* preserve draft */
                }
              } finally {
                setBusy(false);
              }
            }}
          >
            <label>
              Teléfono de contacto
              <input
                type="tel"
                autoComplete="tel"
                required
                maxLength={40}
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
              />
            </label>
            <p>
              Diez dígitos de México o número internacional con + y código de
              país.
            </p>
            {latest && (
              <p role="alert">
                El teléfono guardado ahora es {latest.phone}. Tu texto se
                conserva.{" "}
                <button
                  type="button"
                  onClick={() => {
                    setContact(latest);
                    setLatest(undefined);
                    setError("");
                  }}
                >
                  Revisé el cambio; conservar mi texto
                </button>
              </p>
            )}
            <button disabled={busy || !!latest}>Guardar teléfono</button>
          </form>
          <PasswordChange />
        </>
      )}
    </section>
  );
}
const groups: Record<string, string> = {
  attention: "Necesita tu respuesta",
  upcoming: "Próximas citas",
  tracking: "Solicitudes en seguimiento",
  history: "Historial",
};
export default function PatientDashboard({
  session,
  initial,
  onExpired,
  onLogout,
}: {
  session: PortalSession;
  initial: string;
  onExpired: () => Promise<void>;
  onLogout: () => Promise<void>;
}) {
  const [catalogue, setCatalogue] = useState<RealService[]>([]),
    [board, setBoard] = useState<Summary>(),
    [group, setGroup] = useState("attention"),
    [page, setPage] = useState(1),
    [school, setSchool] = useState(""),
    [service, setService] = useState(""),
    [status, setStatus] = useState(""),
    [view, setView] = useState(initial ? "new" : "requests");
  const [detail, setDetail] = useState<Appointment>(),
    [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [loading, setLoading] = useState(false);
  const detailId = useRef(""),
    sequence = useRef(0),
    heading = useRef<HTMLHeadingElement>(null);
  const refresh = useCallback(async () => {
    const seq = ++sequence.current;
    const sessionNow = await loadPortalSession();
    if (!sessionNow.authenticated) {
      setBoard(undefined);
      setDetail(undefined);
      detailId.current = "";
      await onExpired();
      return;
    }
    const q = new URLSearchParams({
      view: "summary",
      group,
      page: String(page),
      school,
      service,
      status,
    });
    const [b, c] = await Promise.all([
      api<Summary>("public/appointments/?" + q),
      api<{ real_services: RealService[] }>("public/services/"),
    ]);
    if (seq !== sequence.current) return;
    setBoard(b);
    setCatalogue(c.real_services);
    setError("");
    if (detailId.current) {
      const id = detailId.current;
      const d = await api<Appointment>(`public/appointments/${id}/`);
      if (seq === sequence.current && id === detailId.current) setDetail(d);
    }
  }, [group, page, school, service, status, onExpired]);
  useEffect(() => {
    setLoading(true);
    refresh()
      .catch((e) => setError(friendlyError(e)))
      .finally(() => setLoading(false));
  }, [refresh]);
  useEffect(() => {
    const update = () => {
      if (document.visibilityState === "visible")
        refresh().catch((e) => setError(friendlyError(e)));
    };
    const timer = setInterval(update, 60000);
    document.addEventListener("visibilitychange", update);
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", update);
    };
  }, [refresh]);
  async function open(id: string) {
    detailId.current = id;
    setView("requests");
    setError("");
    try {
      const d = await api<Appointment>(`public/appointments/${id}/`);
      if (detailId.current === id) {
        setDetail(d);
        setTimeout(() => heading.current?.focus(), 0);
      }
    } catch (e) {
      setError(friendlyError(e));
    }
  }
  return (
    <>
      <div className="portal-account-toolbar">
        <p>
          Hola, <strong>{session.name}</strong>.
        </p>
        <button
          onClick={async () => {
            try {
              await onLogout();
            } catch (e) {
              setError(friendlyError(e));
            }
          }}
        >
          Cerrar sesión
        </button>
      </div>
      <nav className="portal-account-nav" aria-label="Mi cuenta">
        {[
          ["requests", "Mis solicitudes y citas"],
          ["new", "Solicitar servicios"],
          ["profile", "Mis datos y contraseña"],
        ].map(([key, title]) => (
          <button
            key={key}
            aria-pressed={view === key}
            onClick={() => {
              setView(key);
              setNotice("");
            }}
          >
            {title}
          </button>
        ))}
      </nav>
      {error && (
        <p role="alert" className="portal-alert error">
          {error}{" "}
          <button
            onClick={() => refresh().catch((e) => setError(friendlyError(e)))}
          >
            Actualizar
          </button>
        </p>
      )}
      {notice && <p role="status">{notice}</p>}
      {view === "profile" && (
        <>
          <ContactForm />
          <CalendarLink />
        </>
      )}
      {/* Keep the wizard mounted when opening an existing request; drafts stay in memory only. */}
      {board && (
        <div hidden={view !== "new"}>
          <ServiceRequestWizard
            catalogue={catalogue}
            initial={initial}
            open={board.open_requests}
            onSaved={refresh}
            onOpen={open}
          />
        </div>
      )}
      {view === "requests" && <PatientCalendar />}
      {view === "requests" && (
        <>
          {detail && (
            <section className="portal-detail">
              <h2 tabIndex={-1} ref={heading}>
                Detalle de mi solicitud
              </h2>
              <button
                onClick={() => {
                  detailId.current = "";
                  setDetail(undefined);
                }}
              >
                Cerrar detalle
              </button>
              <AppointmentCard
                key={detail.id}
                row={detail}
                refresh={refresh}
                onOpenRequest={open}
              />
            </section>
          )}
          <h2>Mis solicitudes y citas</h2>
          <p>
            Crear tu cuenta o enviar una solicitud no confirma una cita. Cada
            servicio mantiene su propio seguimiento.
          </p>
          <div
            className="portal-account-nav"
            aria-label="Estados de mis solicitudes"
          >
            {Object.entries(groups).map(([key, label]) => (
              <button
                key={key}
                aria-pressed={group === key}
                onClick={() => {
                  setGroup(key);
                  setPage(1);
                }}
              >
                {label} ({board?.counts[key] || 0})
              </button>
            ))}
          </div>
          <div className="portal-filters">
            <label>
              Escuela
              <select
                value={school}
                onChange={(e) => {
                  setSchool(e.target.value);
                  setService("");
                  setPage(1);
                }}
              >
                <option value="">Ambas escuelas</option>
                {[
                  ...new Map(
                    catalogue.map((s) => [s.school, s.school_name]),
                  ).entries(),
                ].map(([id, name]) => (
                  <option key={id} value={id}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Servicio
              <select
                value={service}
                onChange={(e) => {
                  setService(e.target.value);
                  setPage(1);
                }}
              >
                <option value="">Todos</option>
                {catalogue
                  .filter((s) => !school || s.school === Number(school))
                  .map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
              </select>
            </label>
            <label>
              Estado
              <select
                value={status}
                onChange={(e) => {
                  setStatus(e.target.value);
                  setPage(1);
                }}
              >
                <option value="">Todos</option>
                {Object.entries(statusName).map(([key, label]) => (
                  <option key={key} value={key}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
          </div>
          {loading && <p role="status">Actualizando solicitudes…</p>}
          {board && !board.results.length && (
            <p>
              No hay solicitudes en esta sección con los filtros elegidos.
              Puedes consultar las otras secciones o{" "}
              <button onClick={() => setView("new")}>
                solicitar servicios
              </button>
              .
            </p>
          )}
          <div className="portal-request-list">
            {board?.results.map((row) => {
              const p = row.proposals.at(-1);
              return (
                <article className="portal-request" key={row.id}>
                  <p>{row.school_name}</p>
                  <h3>{row.service_name}</h3>
                  <strong>{statusName[row.status]}</strong>
                  {row.latest_message && (
                    <p>
                      <strong>{row.latest_message.sender}</strong>:{" "}
                      {row.latest_message.message}
                    </p>
                  )}
                  {row.schedule_finished && (
                    <p>Horario concluido; asistencia pendiente de registrar.</p>
                  )}
                  {p && (
                    <p>
                      {new Date(p.starts).toLocaleString("es-MX", {
                        timeZone: p.timezone,
                      })}{" "}
                      · {p.site_name} · hora local de la sede
                    </p>
                  )}
                  {row.status === "information" && (
                    <p>El servicio necesita información tuya.</p>
                  )}
                  {row.status === "proposed" && (
                    <p>Revisa y acepta la propuesta antes de su vencimiento.</p>
                  )}
                  <button onClick={() => open(row.id)}>
                    Ver detalle y acciones
                  </button>
                </article>
              );
            })}
          </div>
          {board && board.pages > 1 && (
            <nav aria-label="Páginas de solicitudes">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
              >
                Anterior
              </button>{" "}
              Página {page} de {board.pages}{" "}
              <button
                disabled={page >= board.pages}
                onClick={() => setPage((p) => p + 1)}
              >
                Siguiente
              </button>
            </nav>
          )}
          <p>
            <Link href="/portal/directorio">
              Consultar contactos de los servicios
            </Link>
            . Las novedades se consultan aquí; no se envían avisos automáticos
            por correo o WhatsApp.
          </p>
        </>
      )}
    </>
  );
}
