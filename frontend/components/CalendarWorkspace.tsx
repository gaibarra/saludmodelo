"use client";
import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import FullCalendar from "@fullcalendar/react";
import dayGridPlugin from "@fullcalendar/daygrid";
import timeGridPlugin from "@fullcalendar/timegrid";
import listPlugin from "@fullcalendar/list";
import interactionPlugin from "@fullcalendar/interaction";
import luxonPlugin from "@fullcalendar/luxon3";
import es from "@fullcalendar/core/locales/es";
import { DateTime } from "luxon";
import { api, setCsrf } from "../lib/api";
import { friendlyError } from "../lib/portal";
import "../app/calendario/calendar.css";
import { appointmentOrder, AppointmentOrderFields, coordinationPath, OtherServices, suggest, SuggestedSlot } from "./clinical/Coordination";
import type { Appointment } from "./AppointmentCards";
type Person = {
  id: number;
  name: string;
  folio: string;
  phone: string;
  email: string;
  linked: boolean;
};
type Service = {
  id: number;
  name: string;
  school: number;
  can_operate: boolean;
  can_configure: boolean;
  issue: string;
  clinical_coordination_sites?: number[];
};
type Resource = {
  id: number;
  name: string;
  site: number;
  site_name: string;
  timezone: string;
  kind: string;
  professional: number | null;
  services: number[];
  configured: boolean;
  active: boolean;
};
type Entry = {
  id: string;
  legacy: boolean;
  request?: string;
  title: string;
  service: number;
  service_name: string;
  site: number;
  site_name: string;
  timezone: string;
  starts: string;
  ends: string;
  status: string;
  revision: number;
  origin?: string;
  person?: Person;
  series?: string;
  resources: number[];
  can_operate: boolean;
  instructions?: string;
  replaces?: string;
};
type Board = {
  openings: {
    resource_id: number;
    weekday: number;
    starts: string;
    ends: string;
  }[];
  blocks: {
    resource_id: number;
    starts: string;
    ends: string;
    available: boolean;
  }[];
  results: Entry[];
  services: Service[];
  resources: Resource[];
  pending: { id: string; name: string; service: number; status: string }[];
  pending_count: number;
};
type BookingDraft = {
  date: string;
  request?: string;
  service?: number;
  confirmation?: { name?: string; preferredSite?: number | null };
};
const names: Record<string, string> = {
  held: "Propuesta pendiente",
  review: "Requiere otra opción",
  confirmed: "Confirmada",
  cancelled: "Cancelada",
  attended: "Asistió",
  absent: "No asistió",
  expired: "Propuesta vencida",
  released: "Liberada",
};
const actions: Record<string, string> = {
  created: "Cita registrada",
  accept: "Aceptación registrada",
  cancel: "Cancelación",
  cancelled: "Cancelación de alternativa",
  decline: "Solicitud de otra opción",
  attended: "Asistencia registrada",
  absent: "Inasistencia registrada",
  incident: "Incidencia o aviso",
  rescheduled: "Cita reprogramada",
  alternative_proposed: "Alternativa propuesta",
  renewed: "Nueva propuesta",
  expired: "Propuesta vencida",
};
const channels: Record<string, string> = {
  phone: "Teléfono",
  in_person: "Presencial",
  account: "Cuenta del usuario",
  staff: "Personal autorizado",
  system: "Sistema",
};
const weekdays = [
  "Lunes",
  "Martes",
  "Miércoles",
  "Jueves",
  "Viernes",
  "Sábado",
  "Domingo",
];
const uid = () => crypto.randomUUID();
function local(value: string, zone: string) {
  return DateTime.fromISO(value, { zone }).toFormat("yyyy-MM-dd'T'HH:mm");
}
function iso(value: string, zone: string) {
  const d = DateTime.fromISO(value, { zone });
  if (!d.isValid) throw Error("Fecha inválida");
  return d.toISO()!;
}
function nextBookingHour(zone: string) {
  const now = DateTime.now().setZone(zone);
  const hour = now.plus({ hours: 1 }).startOf("hour");
  const start =
    hour.minute !== 0 || hour.getPossibleOffsets().some((time) => time <= now)
      ? now.plus({ hours: 2 }).startOf("hour")
      : hour;
  return start.toFormat("yyyy-MM-dd'T'HH:mm");
}
function singleResource(resources: Resource[]) {
  return resources.length === 1 ? [resources[0].id] : [];
}
function ContactFields({ zone, chooseChannel = false }: { zone: string; chooseChannel?: boolean }) {
  return (
    <fieldset>
      <legend>Quién solicita o acepta</legend>
      <label>
        Canal
        <select name="channel" required={chooseChannel} defaultValue={chooseChannel ? "" : "phone"}>
          {chooseChannel && <option value="">Seleccionar canal</option>}
          <option value="phone">Teléfono</option>
          <option value="in_person">Presencial</option>
        </select>
      </label>
      <label>
        Fecha y hora del contacto
        <input
          type="datetime-local"
          name="contact_at"
          defaultValue={DateTime.now()
            .setZone(zone)
            .toFormat("yyyy-MM-dd'T'HH:mm")}
          required
        />
      </label>
      <label>
        Persona contactada
        <input name="contact_person" maxLength={150} required />
      </label>
      <label className="cal-check">
        <input type="checkbox" name="representative" />
        Es familiar o cuidador
      </label>
      <label>
        Relación (si es representante)
        <input name="relationship" maxLength={100} />
      </label>
      <label>
        Cómo se comprobó su autorización (si es representante)
        <input name="authorization" maxLength={500} />
      </label>
      <label>
        Observación de la gestión
        <textarea name="contact_note" maxLength={500} required />
      </label>
    </fieldset>
  );
}
function contact(f: FormData, zone: string) {
  return {
    channel: String(f.get("channel")),
    contact_at: iso(String(f.get("contact_at")), zone),
    contact_person: String(f.get("contact_person")),
    representative: f.has("representative"),
    relationship: String(f.get("relationship") || ""),
    authorization: String(f.get("authorization") || ""),
    note: String(f.get("contact_note")),
  };
}
export default function CalendarWorkspace() {
  const calendar = useRef<FullCalendar>(null);
  const requestTarget = useSearchParams().get("solicitud");
  const [board, setBoard] = useState<Board>();
  const [range, setRange] = useState({
    start: DateTime.now().startOf("week").toISO()!,
    end: DateTime.now().endOf("week").toISO()!,
  });
  const [service, setService] = useState(""),
    [resource, setResource] = useState(""),
    [site, setSite] = useState(""),
    [query, setQuery] = useState("");
  const [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [busy, setBusy] = useState(false),
    [ready, setReady] = useState(false);
  const [selected, setSelected] = useState<Entry>(),
    [draft, setDraft] = useState<BookingDraft>(),
    [hours, setHours] = useState<Resource>();
  const [requestError, setRequestError] = useState("");
  const [move, setMove] = useState<{ starts: string; ends: string }>();
  const [view, setView] = useState("timeGridWeek");
  const generation = useRef(0);
  const drawerOpen = !!(draft || selected || hours);
  const closeDrawer = useCallback(() => {
    setDraft(undefined);
    setSelected(undefined);
    setHours(undefined);
    setMove(undefined);
    const url = new URL(window.location.href);
    if (url.searchParams.has("solicitud")) {
      url.searchParams.delete("solicitud");
      window.history.replaceState(null, "", url);
    }
  }, []);
  useEffect(() => {
    if (!drawerOpen) return;
    const previous = document.activeElement as HTMLElement | null;
    document.querySelector<HTMLButtonElement>(".cal-close")?.focus();
    const escape = (e: KeyboardEvent) => {
      if (e.key === "Escape") closeDrawer();
    };
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("keydown", escape);
      previous?.focus();
    };
  }, [drawerOpen, closeDrawer]);
  const zone =
    board?.resources.find((r) => String(r.id) === resource)?.timezone ||
    board?.resources.find((r) => String(r.site) === site)?.timezone ||
    "America/Merida";
  const refresh = useCallback(async () => {
    if (!ready) return;
    const token = ++generation.current;
    try {
      const b = await api<Board>(
        "staff/calendar/?" +
          new URLSearchParams({ ...range, service, resource, site, q: query }),
      );
      if (token !== generation.current) return;
      setBoard(b);
      setError("");
      const target = new URLSearchParams(window.location.search).get("session");
      if (target) {
        api<{ session: Entry }>("staff/calendar/sessions/" + target + "/")
          .then((d) => {
            setSelected(d.session);
            calendar.current?.getApi().gotoDate(d.session.starts);
            window.history.replaceState(null, "", "/calendario");
          })
          .catch((e) => setError(String(e)));
      }
    } catch (e) {
      if (token === generation.current) setError(String(e));
    }
  }, [ready, range, service, resource, site, query]);
  useEffect(() => {
    api<{ authenticated: boolean; csrf: string }>("session/")
      .then((s) => {
        if (!s.authenticated)
          throw Error("Ingresa con tu cuenta del personal.");
        setCsrf(s.csrf);
        setReady(true);
        if (window.innerWidth < 700) setView("listDay");
      })
      .catch((e) => setError(String(e)));
  }, []);
  useEffect(() => {
    if (!ready || !requestTarget) return;
    let active = true;
    setRequestError("");
    api<{ results: Appointment[] }>(
      `staff/appointments/?${new URLSearchParams({ request: requestTarget })}`,
    )
      .then(({ results: [row] }) => {
        if (!active) return;
        if (!row?.can_operate || !row.service_id ||
            !["pending", "information"].includes(row.status)) {
          setRequestError("Esta solicitud ya no está disponible para agendar. Revisa su estado en la ficha.");
          return;
        }
        setSelected(undefined);
        setHours(undefined);
        setMove(undefined);
        setDraft({
          request: row.id,
          service: row.service_id,
          date: "",
          confirmation: { name: row.patient_name, preferredSite: row.preferred_site },
        });
      })
      .catch(() => {
        if (active) setRequestError("No se pudo abrir la solicitud. Verifica tu acceso desde la ficha.");
      });
    return () => { active = false; };
  }, [ready, requestTarget]);
  useEffect(() => {
    refresh();
    const listener = () => {
      if (document.visibilityState === "visible") refresh();
    };
    const t = setInterval(listener, 60000);
    document.addEventListener("visibilitychange", listener);
    window.addEventListener("focus", listener);
    return () => {
      clearInterval(t);
      document.removeEventListener("visibilitychange", listener);
      window.removeEventListener("focus", listener);
    };
  }, [refresh]);
  async function saved(confirmedBooking?: Entry) {
    closeDrawer();
    if (confirmedBooking) {
      setSelected(confirmedBooking);
      calendar.current?.getApi().gotoDate(confirmedBooking.starts);
    }
    setNotice(confirmedBooking ? "Cita confirmada." : "Cambio guardado. La agenda está actualizada.");
    await refresh();
  }
  const open = (e: Entry, m?: { starts: string; ends: string }) => {
    setDraft(undefined);
    setHours(undefined);
    setSelected(e);
    setMove(m);
  };
  return (
    <main className="cal-shell">
      <header className="cal-header">
        <div>
          <Link href="/personal">← Mi espacio</Link>
          <p className="cal-eyebrow">UNIVERSIDAD MODELO · ATENCIÓN Y AGENDA</p>
          <h1>Tiempo para cuidar</h1>
          <p>Las citas de tu equipo, en un mismo lugar.</p>
        </div>
        <button
          disabled={!board?.services.some((s) => s.can_operate)}
          onClick={() => {
            setSelected(undefined);
            setHours(undefined);
            setDraft({
              date: DateTime.now().setZone(zone).toFormat("yyyy-MM-dd'T'HH:mm"),
            });
          }}
        >
          ＋ Agendar cita
        </button>
      </header>
      {requestTarget && (requestError ? (
        <p className="cal-error" role="alert">
          {requestError}{" "}
          <Link href={`/solicitudes-servicio?request=${encodeURIComponent(requestTarget)}`}>
            Volver a la solicitud
          </Link>
        </p>
      ) : (!draft || !board) && <p role="status">Abriendo solicitud…</p>)}
      {error && (
        <div role="alert" className="cal-error">
          {error}
          <button onClick={refresh}>Reintentar</button>
          <p>
            La agenda puede estar desactualizada; no interpretes los espacios
            como disponibilidad.
          </p>
        </div>
      )}
      {notice && (
        <p role="status" className="cal-notice">
          {notice}
        </p>
      )}
      <div className="cal-layout">
        <aside className="cal-sidebar">
          <label>
            Ir a fecha
            <input
              type="date"
              onChange={(e) =>
                calendar.current?.getApi().gotoDate(e.target.value)
              }
            />
          </label>
          <label>
            Servicio
            <select
              value={service}
              onChange={(e) => {
                setService(e.target.value);
                setResource("");
                setSite("");
              }}
            >
              <option value="">Mis servicios autorizados</option>
              {board?.services.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Sede
            <select value={site} onChange={(e) => setSite(e.target.value)}>
              <option value="">Todas las sedes</option>
              {Array.from(
                new Map(
                  board?.resources.map((r) => [r.site, r.site_name]),
                ).entries(),
              ).map(([id, name]) => (
                <option key={id} value={id}>
                  {name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Profesional o recurso
            <select
              value={resource}
              onChange={(e) => setResource(e.target.value)}
            >
              <option value="">Todos los recursos</option>
              {board?.resources.map((r) => (
                <option value={r.id} key={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Buscar persona o folio
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Apellidos, nombre o folio"
            />
          </label>
          <h2>
            Por agendar <span>{board?.pending_count ?? "…"}</span>
          </h2>
          {board?.pending.map((p) => (
            <button
              className="cal-pending"
              key={p.id}
              onClick={() => {
                setSelected(undefined);
                setDraft({
                  date: DateTime.now()
                    .setZone(zone)
                    .toFormat("yyyy-MM-dd'T'HH:mm"),
                  request: p.id,
                  service: p.service,
                });
              }}
            >
              {p.name}
              <small>
                {board.services.find((s) => s.id === p.service)?.name}
              </small>
            </button>
          ))}
          {board?.pending_count === 0 && <p>No hay solicitudes pendientes.</p>}
          {!!board && board.pending_count > 100 && (
            <Link href="/solicitudes-servicio">
              Consultar todas las solicitudes
            </Link>
          )}
          <Link href="/solicitudes-servicio">
            Bandeja y mensajes de solicitudes
          </Link>
          <h2>Disponibilidad</h2>
          {board?.resources.map((r) => (
            <div key={r.id}>
              <small>
                {r.name}
                {!r.configured ? " · Sin horario registrado" : ""}
              </small>
              {board.services.some(
                (s) => s.can_configure && r.services.includes(s.id),
              ) && (
                <button
                  className="cal-text"
                  onClick={() => {
                    setHours(r);
                    setSelected(undefined);
                    setDraft(undefined);
                  }}
                >
                  Horarios y bloqueos
                </button>
              )}
            </div>
          ))}
        </aside>
        <section className="cal-main" aria-label="Calendario de citas">
          <div className="cal-toolbar">
            <button onClick={() => calendar.current?.getApi().today()}>
              Hoy
            </button>
            <button
              aria-label="Periodo anterior"
              onClick={() => calendar.current?.getApi().prev()}
            >
              ‹
            </button>
            <button
              aria-label="Periodo siguiente"
              onClick={() => calendar.current?.getApi().next()}
            >
              ›
            </button>
            <select
              aria-label="Vista de calendario"
              value={view}
              onChange={(e) => {
                setView(e.target.value);
                calendar.current?.getApi().changeView(e.target.value);
              }}
            >
              <option value="timeGridDay">Día</option>
              <option value="timeGridWeek">Semana</option>
              <option value="dayGridMonth">Mes</option>
              <option value="listWeek">Lista semanal</option>
              <option value="listDay">Lista del día</option>
            </select>
            <span>{zone}</span>
          </div>
          <FullCalendar
            key={view === "listDay" ? "mobile" : "calendar"}
            ref={calendar}
            plugins={[
              dayGridPlugin,
              timeGridPlugin,
              listPlugin,
              interactionPlugin,
              luxonPlugin,
            ]}
            locale={es}
            timeZone={zone}
            initialView={view}
            firstDay={1}
            allDaySlot={false}
            height="auto"
            headerToolbar={{ left: "", center: "title", right: "" }}
            slotDuration="00:15:00"
            nowIndicator
            eventInteractive={false}
            selectable={!!board?.services.some((s) => s.can_operate) && !error}
            editable={!error}
            businessHours={
              resource
                ? (board?.openings || [])
                    .filter((x) => x.resource_id === Number(resource))
                    .map((x) => ({
                      daysOfWeek: [(x.weekday + 1) % 7],
                      startTime: x.starts,
                      endTime: x.ends,
                    }))
                : false
            }
            events={[
              ...(board?.results || []).map((e) => ({
                id: e.id,
                title: e.title,
                start: e.starts,
                end: e.ends,
                classNames: ["cal-state-" + e.status],
                editable:
                  e.can_operate &&
                  e.status === "confirmed" &&
                  DateTime.fromISO(e.starts) > DateTime.now(),
                extendedProps: { entry: e },
              })),
              ...(board?.blocks || [])
                .filter((x) => String(x.resource_id) === resource)
                .map((x, i) => ({
                  id: "block-" + i,
                  start: x.starts,
                  end: x.ends,
                  display: "background",
                  backgroundColor: x.available ? "#b3e4cc" : "#b9c3cc",
                  editable: false,
                })),
            ]}
            datesSet={(a) => setRange({ start: a.startStr, end: a.endStr })}
            dateClick={(a) => {
              if (error || !board?.services.some((s) => s.can_operate)) return;
              setSelected(undefined);
              setDraft({
                date: local(a.dateStr, zone),
                service: service ? Number(service) : undefined,
              });
            }}
            select={(a) => {
              if (error || !board?.services.some((s) => s.can_operate)) return;
              calendar.current?.getApi().unselect();
              setSelected(undefined);
              setDraft({
                date: local(a.startStr, zone),
                service: service ? Number(service) : undefined,
              });
            }}
            eventClick={(a) => {
              if (a.event.extendedProps.entry)
                open(a.event.extendedProps.entry);
            }}
            eventDrop={(a) => {
              const e = a.event.extendedProps.entry;
              const m = { starts: a.event.startStr, ends: a.event.endStr };
              a.revert();
              open(e, m);
            }}
            eventResize={(a) => {
              const e = a.event.extendedProps.entry;
              const m = { starts: a.event.startStr, ends: a.event.endStr };
              a.revert();
              open(e, m);
            }}
            eventContent={(a) =>
              !a.event.extendedProps.entry ? null : (
                <div
                  className="cal-event"
                  role="button"
                  tabIndex={0}
                  aria-label={`${a.event.title}, ${names[a.event.extendedProps.entry.status] || a.event.extendedProps.entry.status}`}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      e.stopPropagation();
                      open(a.event.extendedProps.entry);
                    }
                  }}
                >
                  <b>
                    {a.timeText} {a.event.title}
                  </b>
                  <small>
                    {names[a.event.extendedProps.entry.status] ||
                      a.event.extendedProps.entry.status}{" "}
                    ·{" "}
                    {a.event.extendedProps.entry.origin === "phone"
                      ? "☎"
                      : a.event.extendedProps.entry.origin === "in_person"
                        ? "Presencial"
                        : "Cuenta"}
                  </small>
                </div>
              )
            }
          />
          <div className="cal-legend">
            <span>● Confirmada</span>
            <span>◌ Propuesta: aún no es cita</span>
            <span>✓ Asistencia registrada</span>
          </div>
        </section>
        {(draft || selected || hours) && (
          <aside
            className="cal-drawer"
            aria-label="Detalle y operación de agenda"
          >
            <button
              className="cal-close"
              onClick={closeDrawer}
            >
              Cerrar panel ×
            </button>
            {draft && board && (
              <BookingForm
                key={draft.confirmation ? `confirm-${draft.request}` : draft.request || draft.date}
                board={board}
                draft={draft}
                zone={zone}
                onSaved={saved}
              />
            )}{" "}
            {selected && board && (
              <SessionDetail
                key={selected.id + JSON.stringify(move)}
                entry={selected}
                board={board}
                move={move}
                zone={zone}
                onSaved={saved}
              />
            )}{" "}
            {hours && (
              <HoursForm key={hours.id} resource={hours} onSaved={saved} />
            )}
          </aside>
        )}
      </div>
    </main>
  );
}
function BookingForm({
  board,
  draft,
  zone,
  onSaved,
}: {
  board: Board;
  draft: BookingDraft;
  zone: string;
  onSaved: (confirmedBooking?: Entry) => Promise<void>;
}) {
  const [service, setService] = useState(String(draft.service || "")),
    [person, setPerson] = useState<Person>(),
    [people, setPeople] = useState<Person[]>([]),
    [search, setSearch] = useState(""),
    [newPerson, setNewPerson] = useState(false);
  const resourceList = board.resources.filter(
    (r) => r.services.includes(Number(service)) && r.active,
  );
  const preferredSite = draft.confirmation?.preferredSite;
  const [site, setSite] = useState(() =>
    resourceList.some((r) => r.site === preferredSite) ? String(preferredSite) : "",
  );
  const siteResources = resourceList.filter((r) => r.site === Number(site));
  const actualZone = siteResources[0]?.timezone || zone;
  const [initialStart] = useState(() =>
    draft.confirmation ? nextBookingHour(actualZone) : draft.date,
  );
  const [resources, setResources] = useState(() =>
    draft.confirmation ? singleResource(siteResources) : [],
  );
  const [confirmed, setConfirmed] = useState(false),
    [repeat, setRepeat] = useState(false),
    [days, setDays] = useState<number[]>([]),
    [error, setError] = useState(""),
    [preview, setPreview] = useState(false),
    [busy, setBusy] = useState(false),
    [review, setReview] = useState<{ starts: string; conflict?: string }[]>([]),
    [excluded, setExcluded] = useState<string[]>([]);
  const [key, setKey] = useState(uid);
  const formRef = useRef<HTMLFormElement>(null);
  const startInput = useRef<HTMLInputElement>(null);
  const startEdited = useRef(false);
  const [suggestions, setSuggestions] = useState<SuggestedSlot[]>([]);
  const [sameDay, setSameDay] = useState(false);
  const current = board.services.find((s) => s.id === Number(service));
  const recordAcceptance = draft.confirmation ? preview : confirmed;
  const coordination = person && current?.clinical_coordination_sites?.includes(Number(site));
  useEffect(() => {
    let live = true;
    if (current && !draft.request)
      api<{ results: Person[] }>(
        "staff/calendar/people/?" +
          new URLSearchParams({ school: String(current.school), q: search }),
      )
        .then((r) => {
          if (live) setPeople(r.results);
        })
        .catch((e) => {
          if (live) setError(String(e));
        });
    return () => {
      live = false;
    };
  }, [current?.school, search, draft.request]);
  useEffect(() => {setSameDay(false); setSuggestions([]);}, [person?.id, service, site]);
  async function createPerson(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!current) return;
    setBusy(true);
    setError("");
    const f = new FormData(e.currentTarget);
    try {
      const p = await api<Person>("staff/calendar/people/", "POST", {
        school: current.school,
        first_name: f.get("first_name"),
        last_name: f.get("last_name"),
        phone: f.get("phone"),
        email: f.get("email"),
        no_contact: f.has("no_contact"),
        client_key: key,
      });
      setPerson(p);
      setNewPerson(false);
      setKey(uid());
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  function buildSlots(f: FormData) {
    const start = DateTime.fromISO(String(f.get("starts")), {
      zone: actualZone,
    });
    const duration = Number(f.get("duration"));
    if (!start.isValid || duration <= 0)
      throw Error("Indique fecha y duración.");
    let slots: { starts: string; ends: string }[] = [];
    if (!repeat)
      slots = [
        {
          starts: start.toISO()!,
          ends: start.plus({ minutes: duration }).toISO()!,
        },
      ];
    else {
      const count = Number(f.get("count")),
        interval = Number(f.get("interval")),
        until = String(f.get("until") || "");
      if (!days.length) throw Error("Seleccione los días de la serie.");
      if (count < 1 || count > 52 || interval < 1)
        throw Error("Máximo 52 sesiones; indique frecuencia.");
      for (let i = 0; i < 366 && slots.length < count; i++) {
        const d = start.plus({ days: i });
        if (until && d.toISODate()! > until) break;
        if (
          Math.floor(
            d.startOf("week").diff(start.startOf("week"), "weeks").weeks,
          ) %
            interval ===
            0 &&
          days.includes(d.weekday - 1)
        )
          slots.push({
            starts: d.toISO()!,
            ends: d.plus({ minutes: duration }).toISO()!,
          });
      }
    }
    return slots.filter((s) => !excluded.includes(s.starts));
  }
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy || !current?.can_operate || (draft.confirmation && preview && !confirmed)) return;
    setBusy(true);
    setError("");
    try {
      const f = new FormData(e.currentTarget);
      const slots = buildSlots(f);
      if (!slots.length) throw Error("No hay fechas seleccionadas.");
      const payload = {
        service: Number(service),
        ...(draft.request
          ? { request: draft.request }
          : { person: person?.id }),
        site: Number(site),
        resources,
        slots,
        origin: f.get("channel") || "phone",
        ...(recordAcceptance ? { acceptance: contact(f, actualZone) } : {}),
        instructions: f.get("instructions"),
        client_key: key,
        preview: !preview,
        ...(coordination && sameDay ? { same_day_requested: true } : {}),
        ...(coordination && appointmentOrder(f) ? { clinical_order: appointmentOrder(f) } : {}),
      };
      const r = await api<{
        conflicts?: { index: number; reason: string[] }[];
        results: Entry[];
      }>("staff/calendar/bookings/", "POST", payload);
      if (!preview) {
        setReview(slots.map(({ starts }, index) => ({
          starts,
          conflict: r.conflicts?.find((c) => c.index === index)?.reason.join(" "),
        })));
        setPreview(!r.conflicts?.length);
        setKey(uid());
        if (r.conflicts?.length)
          setError(
            "Hay fechas incompatibles. Corrígelas o exclúyelas expresamente y vuelve a revisar.",
          );
      } else {
        const booking = draft.confirmation && r.results[0];
        await onSaved(booking ? { ...booking, request: draft.request } : undefined);
      }
    } catch (e) {
      setError(friendlyError(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <h2>{draft.confirmation ? "Agendar y confirmar cita" : draft.request ? "Agendar solicitud" : "Nueva cita"}</h2>
      {draft.confirmation ? (
        <>
          <p><strong>{draft.confirmation.name}</strong></p>
          <Link href={`/solicitudes-servicio?request=${draft.request}`}>Volver a la solicitud</Link>
        </>
      ) : <p>1. Persona · 2. Horario · 3. Aceptación</p>}
      {error && (
        <p role="alert" className="cal-error">
          {error}
        </p>
      )}
      <label>
        Servicio
        <select
          value={service}
          disabled={!!draft.request}
          onChange={(e) => {
            setService(e.target.value);
            setPerson(undefined);
            setSite("");
            setResources([]);
            setPreview(false);
          }}
        >
          <option value="">Seleccionar servicio</option>
          {board.services
            .filter((s) => s.can_operate)
            .map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
        </select>
      </label>
      {current?.issue && <p className="cal-error">{current.issue}</p>}
      {draft.confirmation && !current?.can_operate && (
        <p className="cal-error" role="alert">El servicio requiere un permiso de agenda vigente.</p>
      )}
      {!draft.request && (
        <>
          <label>
            Buscar persona
            <input
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPerson(undefined);
                setPreview(false);
              }}
            />
          </label>
          <label>
            Ficha existente
            <select
              value={person?.id || ""}
              onChange={(e) => {
                setPerson(people.find((p) => p.id === Number(e.target.value)));
                setPreview(false);
              }}
            >
              <option value="">Seleccione una ficha</option>
              {people.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} · {p.phone || p.folio.slice(0, 8)}
                </option>
              ))}
            </select>
          </label>
          <button disabled={!current} onClick={() => setNewPerson(!newPerson)}>
            Registrar persona sin cuenta
          </button>
          {person && (
            <p>
              {person.name} · Folio {person.folio}
            </p>
          )}
        </>
      )}
      {newPerson && (
        <form onSubmit={createPerson}>
          <h3>Ficha administrativa</h3>
          <p>
            Comprueba las coincidencias anteriores. No se requiere cuenta,
            correo ni móvil.
          </p>
          <label>
            Apellidos
            <input name="last_name" required maxLength={150} />
          </label>
          <label>
            Nombres
            <input name="first_name" required maxLength={150} />
          </label>
          <label>
            Teléfono disponible
            <input name="phone" type="tel" />
          </label>
          <label>
            Correo disponible
            <input name="email" type="email" />
          </label>
          <label className="cal-check">
            <input type="checkbox" name="no_contact" />
            Sin contacto disponible
          </label>
          <button disabled={busy}>Guardar ficha</button>
        </form>
      )}
      <form
        ref={formRef}
        onSubmit={submit}
        onChange={() => {
          setPreview(false);
          if (draft.confirmation) setConfirmed(false);
          setKey(uid());
        }}
      >
        <label>
          Sede
          <select
            value={site}
            required
            onChange={(e) => {
              const nextSite = e.target.value;
              const nextResources = resourceList.filter((r) => r.site === Number(nextSite));
              setSite(nextSite);
              setResources(draft.confirmation ? singleResource(nextResources) : []);
              if (draft.confirmation && !startEdited.current && startInput.current) {
                startInput.current.value = nextBookingHour(nextResources[0]?.timezone || zone);
              }
            }}
          >
            <option value="">Seleccionar</option>
            {Array.from(
              new Map(resourceList.map((r) => [r.site, r.site_name])).entries(),
            ).map(([id, name]) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <fieldset>
          <legend>Recursos necesarios</legend>
          {siteResources.map((r) => (
            <label className="cal-check" key={r.id}>
              <input
                type="checkbox"
                checked={resources.includes(r.id)}
                onChange={(e) =>
                  setResources(
                    e.target.checked
                      ? [...resources, r.id]
                      : resources.filter((x) => x !== r.id),
                  )
                }
              />
              {r.name}
              {!r.configured ? " · Falta horario" : ""}
            </label>
          ))}
        </fieldset>
        <label>
          Inicio
          <input
            ref={startInput}
            name="starts"
            type="datetime-local"
            defaultValue={initialStart}
            onChange={() => {
              startEdited.current = true;
            }}
            required
          />
        </label>
        <label>
          Duración en minutos
          <input
            name="duration"
            type="number"
            min={1}
            max={480}
            defaultValue={draft.confirmation ? 60 : undefined}
            required
          />
        </label>
        <p>Hora de la sede: {actualZone}</p>
        <button
          type="button"
          disabled={!person || !resources.length}
          onClick={async () => {
            try {
              const f = new FormData(formRef.current!);
              if (coordination && person) {
                const start = String(f.get("starts") || draft.date).slice(0, 10);
                const result = await suggest(person.id, Number(service), Number(site), resources, start, Number(f.get("duration")), sameDay, undefined, appointmentOrder(f));
                setSuggestions(result.results);
                setReview([]);
                setError(result.results.length ? "" : "Sin opciones coordinadas en los próximos 28 días.");
                return;
              }
              const r = await api<{
                results: { starts: string; ends: string }[];
              }>("staff/calendar/availability/", "POST", {
                service: Number(service),
                person: person?.id,
                site: Number(site),
                resources,
                starts: iso(String(f.get("starts")), actualZone),
                duration: Number(f.get("duration")),
              });
              setReview(r.results);
              setError(
                r.results.length
                  ? "Horarios disponibles sugeridos: elige uno ajustando Inicio."
                  : "No hay horarios disponibles en los próximos siete días.",
              );
            } catch (e) {
              setError(String(e));
            }
          }}
        >
          Buscar horarios disponibles
        </button>
        {coordination && person && <>
          <label className="cal-check"><input type="checkbox" checked={sameDay} onChange={(e) => {
            setSameDay(e.target.checked); setSuggestions([]); setKey(uid());
          }} />El paciente solicitó opciones el mismo día</label>
          {!!suggestions.length && <ul>{suggestions.map((slot) => <li key={slot.starts}>
            <button type="button" onClick={() => {
              const control = formRef.current?.elements.namedItem("starts");
              if (control instanceof HTMLInputElement) control.value = local(slot.starts, actualZone);
              setKey(uid()); setSuggestions([]);
            }}>{DateTime.fromISO(slot.starts).setZone(actualZone).toFormat("dd/MM HH:mm")}{slot.shared_day ? " · mismo día" : " · día distinto"}</button>
          </li>)}</ul>}
          <AppointmentOrderFields path={coordinationPath(person.id, Number(service), Number(site))} />
          <details>
            <summary>Consultar otros servicios de Salud</summary>
            <OtherServices path={coordinationPath(person.id, Number(service), Number(site))} zone={actualZone} />
          </details>
        </>}
        <label className="cal-check">
          <input
            type="checkbox"
            checked={repeat}
            onChange={(e) => setRepeat(e.target.checked)}
          />
          Agendar varias sesiones
        </label>
        {repeat && (
          <fieldset>
            <legend>Serie semanal</legend>
            <label>
              Cada cuántas semanas
              <input
                name="interval"
                type="number"
                min={1}
                max={52}
                defaultValue={1}
              />
            </label>
            <div className="cal-days">
              {weekdays.map((d, i) => (
                <label key={d}>
                  <input
                    type="checkbox"
                    checked={days.includes(i)}
                    onChange={(e) =>
                      setDays(
                        e.target.checked
                          ? [...days, i]
                          : days.filter((x) => x !== i),
                      )
                    }
                  />
                  {d}
                </label>
              ))}
            </div>
            <label>
              Número máximo de sesiones
              <input
                name="count"
                type="number"
                min={1}
                max={52}
                required
                defaultValue={1}
              />
            </label>
            <label>
              Fecha final opcional
              <input name="until" type="date" />
            </label>
          </fieldset>
        )}
        <label>
          Instrucciones para la persona
          <textarea name="instructions" maxLength={2000} />
        </label>
        {!!review.length && (
          <div>
            <h3>Fechas para revisar</h3>
            {review.map((s) => (
              <label className="cal-check" key={s.starts}>
                <input
                  type="checkbox"
                  checked={!excluded.includes(s.starts)}
                  onChange={(e) => {
                    setExcluded(
                      e.target.checked
                        ? excluded.filter((x) => x !== s.starts)
                        : [...excluded, s.starts],
                    );
                    setPreview(false);
                  }}
                />
                {DateTime.fromISO(s.starts)
                  .setZone(actualZone)
                  .toFormat("dd/MM/yyyy HH:mm")}
                {s.conflict && ` · ${s.conflict}`}
              </label>
            ))}
          </div>
        )}
        {(!draft.confirmation || preview) && (
          <div onChange={draft.confirmation ? (e) => {
            e.stopPropagation();
            setKey(uid());
          } : undefined}>
            <label className="cal-check">
              <input
                type="checkbox"
                checked={confirmed}
                required={!!draft.confirmation}
                onChange={(e) => setConfirmed(e.target.checked)}
              />
              La persona aceptó estos horarios; confirmar al guardar
            </label>
            {recordAcceptance ? (
              <ContactFields zone={actualZone} chooseChannel={!!draft.confirmation} />
            ) : (
              <label>
                Origen de la gestión
                <select name="channel">
                  <option value="phone">Teléfono</option>
                  <option value="in_person">Presencial</option>
                  <option value="account">Solicitud desde la cuenta</option>
                </select>
              </label>
            )}
          </div>
        )}
        <button
          disabled={
            busy ||
            (!draft.request && !person) ||
            !resources.length ||
            !current?.can_operate ||
            !!current?.issue
          }
        >
          {busy
            ? "Guardando…"
            : preview
              ? recordAcceptance
                ? "Confirmar las fechas revisadas"
                : "Guardar propuestas revisadas"
              : "Revisar disponibilidad y fechas"}
        </button>
      </form>
    </>
  );
}
function SessionDetail({
  entry,
  board,
  move,
  zone,
  onSaved,
}: {
  entry: Entry;
  board: Board;
  move?: { starts: string; ends: string };
  zone: string;
  onSaved: () => Promise<void>;
}) {
  const [action, setAction] = useState(move ? "reschedule" : "incident"),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [key, setKey] = useState(uid),
    [all, setAll] = useState(false),
    [detail, setDetail] = useState<{
      events: {
        action: string;
        channel: string;
        reason: string;
        created_at: string;
        actor: string;
      }[];
      series_sessions: Entry[];
    }>();
  const [site, setSite] = useState(String(entry.site)),
    [resources, setResources] = useState(entry.resources || []),
    [link, setLink] = useState(false);
  const [clinical, setClinical] = useState<{ can_open: boolean; episode: string | null; can_link: boolean }>();
  const [sameDay, setSameDay] = useState(false);
  const [suggestions, setSuggestions] = useState<SuggestedSlot[]>([]);
  const rescheduleForm = useRef<HTMLFormElement>(null);
  const coordinated = !entry.legacy && !!entry.person && board.services.find((item) => item.id === entry.service)?.clinical_coordination_sites?.includes(Number(site));
  const actualZone =
    board.resources.find((r) => r.site === Number(site))?.timezone ||
    entry.timezone ||
    zone;
  const now = DateTime.now(),
    future = DateTime.fromISO(entry.starts) > now;
  useEffect(() => {
    if (!entry.legacy)
      api<typeof detail>("staff/calendar/sessions/" + entry.id + "/")
        .then(setDetail)
        .catch((e) => setError(String(e)));
  }, [entry.id, entry.legacy]);
  useEffect(() => {
    let live = true;
    setClinical(undefined);
    if (!entry.legacy && entry.person && board.services.find((item) => item.id === entry.service)?.clinical_coordination_sites?.length)
      api<NonNullable<typeof clinical>>(`clinical/appointments/${entry.id}/`).then((value) => {
        if (live) setClinical(value);
      }).catch(() => {});
    return () => { live = false; };
  }, [entry.id, entry.legacy, entry.status, entry.service, entry.person, board.services]);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const f = new FormData(e.currentTarget);
      const payload = {
        action,
        revision: entry.revision,
        client_key: key,
        reason: f.get("reason"),
        channel: f.get("channel") || "in_person",
        ...(["accept", "cancel", "reschedule"].includes(action)
          ? { acceptance: contact(f, actualZone) }
          : {}),
        ...(action === "reschedule"
          ? {
              starts: iso(String(f.get("starts")), actualZone),
              ends: iso(String(f.get("ends")), actualZone),
              site: Number(site),
              resources,
              confirm_change: f.has("confirm_change"),
              ...(coordinated && sameDay ? { same_day_requested: true } : {}),
              ...(coordinated && appointmentOrder(f) ? { clinical_order: appointmentOrder(f) } : {}),
            }
          : {}),
        ...(all && detail
          ? {
              sessions: detail.series_sessions
                .filter(
                  (s) =>
                    (action === "reschedule"
                      ? ["confirmed", "expired", "review"]
                      : ["confirmed", "held", "expired", "review"]
                    ).includes(s.status) &&
                    DateTime.fromISO(s.starts) >=
                      DateTime.fromISO(entry.starts),
                )
                .map((s) => ({ id: s.id, revision: s.revision })),
            }
          : {}),
      };
      if (
        !window.confirm(
          action === "cancel"
            ? "¿Cancelar las citas seleccionadas? Se conservará su historial."
            : "¿Guardar esta gestión con los datos indicados?",
        )
      )
        return;
      await api(
        "staff/calendar/" +
          (entry.legacy
            ? "legacy/" + entry.id.replace("legacy-", "")
            : "sessions/" + entry.id) +
          "/",
        "POST",
        payload,
      );
      await onSaved();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <h2>{entry.title}</h2>
      <p>
        <strong>{names[entry.status] || entry.status}</strong> ·{" "}
        {entry.service_name}
      </p>
      <p>
        {DateTime.fromISO(entry.starts)
          .setZone(actualZone)
          .toFormat("dd/MM/yyyy HH:mm")}{" "}
        — {DateTime.fromISO(entry.ends).setZone(actualZone).toFormat("HH:mm")}
        <br />
        {entry.site_name}
      </p>
      {entry.person && (
        <p>
          Folio: {entry.person.folio}
          <br />
          Contacto:{" "}
          {entry.person.phone ||
            entry.person.email ||
            "Sin contacto disponible"}
        </p>
      )}
      <p>{entry.instructions}</p>
      {clinical?.episode ? <p><Link href={`/expediente?episodio=${clinical.episode}`}>Abrir expediente clínico</Link></p>
        : clinical?.can_open && <p><Link href={`/expediente?cita=${entry.id}`}>Abrir primera valoración</Link></p>}
      {clinical?.can_link && clinical.episode && <button type="button" onClick={async () => {
        try {
          await api(`clinical/episodes/${clinical.episode}/sessions/`, "POST", { session: entry.id });
          setClinical({ ...clinical, can_link: false });
        } catch (e) { setError(String(e)); }
      }}>Vincular al episodio activo</button>}
      {coordinated && entry.person && <details>
        <summary>Consultar otros servicios de Salud</summary>
        <OtherServices path={coordinationPath(entry.person.id, entry.service, Number(site))} zone={actualZone} />
      </details>}
      {entry.replaces && (
        <p>
          Esta alternativa conserva la cita original hasta obtener aceptación.
        </p>
      )}
      <button onClick={() => window.print()}>Imprimir comprobante</button>
      {entry.request && (
        <p>
          <Link href={"/solicitudes-servicio?request=" + entry.request}>
            {entry.legacy ? "Ver solicitud e historial anterior" : "Ver solicitud"}
          </Link>
        </p>
      )}
      {error && (
        <p role="alert" className="cal-error">
          {error}
        </p>
      )}
      {entry.can_operate ? (
        <form ref={rescheduleForm} onSubmit={submit} onChange={() => setKey(uid())}>
          <label>
            Gestión
            <select value={action} onChange={(e) => setAction(e.target.value)}>
              <option value="incident">Registrar incidencia o aviso</option>
              {entry.status === "held" && future && (
                <option value="accept">Registrar aceptación y confirmar</option>
              )}
              {(["expired", "review"].includes(entry.status) ||
                (["confirmed", "held"].includes(entry.status) && future)) && (
                <option value="cancel">Cancelar cita</option>
              )}
              {["confirmed", "expired", "review"].includes(entry.status) && (
                <option value="reschedule">Cambiar horario</option>
              )}
              {["confirmed", "attended", "absent"].includes(entry.status) &&
                !future && (
                  <option value="attended">
                    Registrar o corregir asistencia
                  </option>
                )}
              {["confirmed", "attended", "absent"].includes(entry.status) &&
                DateTime.fromISO(entry.ends) <= now && (
                  <option value="absent">
                    Registrar o corregir inasistencia
                  </option>
                )}
            </select>
          </label>
          {!future && (
            <p>
              Los avisos tardíos se conservan como incidencia, sin cambiar la
              fecha de cancelación.
            </p>
          )}
          {entry.series && ["cancel", "reschedule"].includes(action) && (
            <label className="cal-check">
              <input
                type="checkbox"
                checked={all}
                onChange={(e) => setAll(e.target.checked)}
              />
              Aplicar a esta sesión y las futuras de la serie
            </label>
          )}
          {action === "reschedule" && (
            <fieldset>
              <legend>
                Horario nuevo (el original se conserva hasta aceptar)
              </legend>
              {coordinated && entry.person && <>
                <AppointmentOrderFields path={coordinationPath(entry.person.id, entry.service, Number(site))} />
                <label className="cal-check"><input type="checkbox" checked={sameDay} onChange={(e) => {
                  setSameDay(e.target.checked); setSuggestions([]); setKey(uid());
                }} />El paciente solicitó opciones el mismo día</label>
                <button type="button" disabled={!resources.length} onClick={async () => {
                  try {
                    const form = rescheduleForm.current;
                    if (!form || !entry.person) return;
                    const values = new FormData(form);
                    const start = DateTime.fromISO(String(values.get("starts") || local(entry.starts, actualZone)), { zone: actualZone });
                    const end = DateTime.fromISO(String(values.get("ends") || local(entry.ends, actualZone)), { zone: actualZone });
                    const duration = Math.round(end.diff(start, "minutes").minutes);
                    const result = await suggest(entry.person.id, entry.service, Number(site), resources,
                      start.toISODate() || "", duration, sameDay, entry.status === "confirmed" ? entry.id : undefined, appointmentOrder(values));
                    setSuggestions(result.results);
                    setError(result.results.length ? "" : "Sin opciones coordinadas en los próximos 28 días.");
                  } catch (e) { setError(String(e)); }
                }}>Sugerir otro horario</button>
                {!!suggestions.length && <ul>{suggestions.map((slot) => <li key={slot.starts}>
                  <button type="button" onClick={() => {
                    const form = rescheduleForm.current;
                    const start = form?.elements.namedItem("starts"), end = form?.elements.namedItem("ends");
                    if (start instanceof HTMLInputElement) start.value = local(slot.starts, actualZone);
                    if (end instanceof HTMLInputElement) end.value = local(slot.ends, actualZone);
                    setKey(uid()); setSuggestions([]);
                  }}>{DateTime.fromISO(slot.starts).setZone(actualZone).toFormat("dd/MM HH:mm")}{slot.shared_day ? " · mismo día" : " · día distinto"}</button>
                </li>)}</ul>}
              </>}
              <label>
                Sede
                <select
                  value={site}
                  onChange={(e) => {
                    setSite(e.target.value);
                    setResources([]);
                  }}
                >
                  {Array.from(
                    new Map(
                      board.resources
                        .filter((r) => r.services.includes(entry.service))
                        .map((r) => [r.site, r.site_name]),
                    ).entries(),
                  ).map(([id, name]) => (
                    <option value={id} key={id}>
                      {name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Nuevo inicio
                <input
                  type="datetime-local"
                  name="starts"
                  required
                  defaultValue={local(move?.starts || entry.starts, actualZone)}
                />
              </label>
              <label>
                Nuevo fin
                <input
                  type="datetime-local"
                  name="ends"
                  required
                  defaultValue={local(move?.ends || entry.ends, actualZone)}
                />
              </label>
              {board.resources
                .filter(
                  (r) =>
                    r.site === Number(site) &&
                    r.services.includes(entry.service),
                )
                .map((r) => (
                  <label className="cal-check" key={r.id}>
                    <input
                      type="checkbox"
                      checked={resources.includes(r.id)}
                      onChange={(e) =>
                        setResources(
                          e.target.checked
                            ? [...resources, r.id]
                            : resources.filter((x) => x !== r.id),
                        )
                      }
                    />
                    {r.name}
                  </label>
                ))}
              <label className="cal-check">
                <input name="confirm_change" type="checkbox" />
                La persona aceptó el nuevo horario; sustituir la cita al guardar
              </label>
              <p>Si no ha aceptado, se guardará una alternativa temporal.</p>
            </fieldset>
          )}
          {["accept", "cancel", "reschedule"].includes(action) ? (
            <ContactFields zone={actualZone} />
          ) : (
            <label>
              Canal del aviso
              <select name="channel">
                <option value="in_person">Presencial</option>
                <option value="phone">Teléfono</option>
              </select>
            </label>
          )}
          <label>
            Motivo y observaciones
            <textarea name="reason" required maxLength={2000} />
          </label>
          {all && detail && (
            <ul>
              {detail.series_sessions
                .filter(
                  (s) =>
                    (action === "reschedule"
                      ? ["confirmed", "expired", "review"]
                      : ["confirmed", "held", "expired", "review"]
                    ).includes(s.status) &&
                    DateTime.fromISO(s.starts) >=
                      DateTime.fromISO(entry.starts),
                )
                .map((s) => (
                  <li key={s.id}>
                    {DateTime.fromISO(s.starts)
                      .setZone(actualZone)
                      .toFormat("dd/MM HH:mm")}{" "}
                    · {names[s.status]}
                  </li>
                ))}
            </ul>
          )}
          <button disabled={busy}>Guardar gestión</button>
        </form>
      ) : (
        <p>
          Acceso de consulta. Se requiere nombramiento vigente de atención y
          agenda para operar.
        </p>
      )}
      {entry.can_operate && entry.person && !entry.person.linked && (
        <>
          <button onClick={() => setLink(!link)}>
            Vincular a una cuenta existente
          </button>
          {link && (
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                setBusy(true);
                try {
                  const f = new FormData(e.currentTarget);
                  await api(
                    "staff/calendar/people/" + entry.person!.id + "/link/",
                    "POST",
                    {
                      code: f.get("code"),
                      reason: f.get("reason"),
                      client_key: key,
                    },
                  );
                  await onSaved();
                } catch (e) {
                  setError(String(e));
                } finally {
                  setBusy(false);
                }
              }}
            >
              <p>
                La persona debe iniciar sesión y generar su código de
                vinculación. Comprueba su identidad y este folio; no se fusionan
                fichas automáticamente.
              </p>
              <label>
                Código temporal
                <input name="code" required />
              </label>
              <label>
                Comprobación realizada
                <input name="reason" required maxLength={500} />
              </label>
              <button disabled={busy}>Vincular esta ficha</button>
            </form>
          )}
        </>
      )}
      {detail && (
        <details>
          <summary>Historial de esta cita</summary>
          {detail.events.map((e, i) => (
            <p key={i}>
              {DateTime.fromISO(e.created_at)
                .setZone(actualZone)
                .toFormat("dd/MM/yyyy HH:mm")}{" "}
              · {e.actor} · {channels[e.channel] || "Personal autorizado"}
              <br />
              {actions[e.action] || "Actualización de cita"}: {e.reason}
            </p>
          ))}
        </details>
      )}
    </>
  );
}
type HoursData = {
  revision: number;
  openings: { weekday: number; starts: string; ends: string }[];
  exceptions: {
    starts: string;
    ends: string;
    available: boolean;
    reason: string;
  }[];
};
function HoursForm({
  resource,
  onSaved,
}: {
  resource: Resource;
  onSaved: () => Promise<void>;
}) {
  const [data, setData] = useState<HoursData>(),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [key, setKey] = useState(uid);
  useEffect(() => {
    api<HoursData>("staff/calendar/resources/" + resource.id + "/hours/")
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [resource.id]);
  function update(d: HoursData) {
    setData(d);
    setKey(uid());
  }
  return (
    <>
      <h2>Horarios y bloqueos</h2>
      <p>
        {resource.name} · {resource.site_name}
        <br />
        {resource.timezone}
      </p>
      {error && (
        <p role="alert" className="cal-error">
          {error}
        </p>
      )}
      {data && (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            setBusy(true);
            setError("");
            try {
              await api(
                "staff/calendar/resources/" + resource.id + "/hours/",
                "POST",
                {
                  ...data,
                  client_key: key,
                  reason: new FormData(e.currentTarget).get("reason"),
                  exceptions: data.exceptions.map((x) => ({
                    ...x,
                    starts: iso(x.starts, resource.timezone),
                    ends: iso(x.ends, resource.timezone),
                  })),
                },
              );
              await onSaved();
            } catch (e) {
              setError(String(e));
            } finally {
              setBusy(false);
            }
          }}
        >
          <h3>Apertura semanal</h3>
          <p>Captura horarios reales. No se asumen horarios de atención.</p>
          {data.openings.map((x, i) => (
            <fieldset key={i}>
              <label>
                Día
                <select
                  value={x.weekday}
                  onChange={(e) =>
                    update({
                      ...data,
                      openings: data.openings.map((a, j) =>
                        j === i ? { ...a, weekday: Number(e.target.value) } : a,
                      ),
                    })
                  }
                >
                  {weekdays.map((d, j) => (
                    <option value={j} key={d}>
                      {d}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Abre
                <input
                  type="time"
                  value={x.starts}
                  required
                  onChange={(e) =>
                    update({
                      ...data,
                      openings: data.openings.map((a, j) =>
                        j === i ? { ...a, starts: e.target.value } : a,
                      ),
                    })
                  }
                />
              </label>
              <label>
                Cierra
                <input
                  type="time"
                  value={x.ends}
                  required
                  onChange={(e) =>
                    update({
                      ...data,
                      openings: data.openings.map((a, j) =>
                        j === i ? { ...a, ends: e.target.value } : a,
                      ),
                    })
                  }
                />
              </label>
              <button
                type="button"
                onClick={() =>
                  update({
                    ...data,
                    openings: data.openings.filter((_, j) => j !== i),
                  })
                }
              >
                Quitar intervalo
              </button>
            </fieldset>
          ))}
          <button
            type="button"
            onClick={() =>
              update({
                ...data,
                openings: [
                  ...data.openings,
                  { weekday: 0, starts: "", ends: "" },
                ],
              })
            }
          >
            Añadir horario
          </button>
          <h3>Excepciones y bloqueos</h3>
          {data.exceptions.map((x, i) => (
            <fieldset key={i}>
              <label>
                Tipo
                <select
                  value={String(x.available)}
                  onChange={(e) =>
                    update({
                      ...data,
                      exceptions: data.exceptions.map((a, j) =>
                        j === i
                          ? { ...a, available: e.target.value === "true" }
                          : a,
                      ),
                    })
                  }
                >
                  <option value="false">Bloqueo / ausencia / cierre</option>
                  <option value="true">Apertura excepcional</option>
                </select>
              </label>
              <label>
                Inicio
                <input
                  type="datetime-local"
                  required
                  value={x.starts ? local(x.starts, resource.timezone) : ""}
                  onChange={(e) =>
                    update({
                      ...data,
                      exceptions: data.exceptions.map((a, j) =>
                        j === i ? { ...a, starts: e.target.value } : a,
                      ),
                    })
                  }
                />
              </label>
              <label>
                Fin
                <input
                  type="datetime-local"
                  required
                  value={x.ends ? local(x.ends, resource.timezone) : ""}
                  onChange={(e) =>
                    update({
                      ...data,
                      exceptions: data.exceptions.map((a, j) =>
                        j === i ? { ...a, ends: e.target.value } : a,
                      ),
                    })
                  }
                />
              </label>
              <label>
                Motivo
                <input
                  required
                  value={x.reason}
                  maxLength={500}
                  onChange={(e) =>
                    update({
                      ...data,
                      exceptions: data.exceptions.map((a, j) =>
                        j === i ? { ...a, reason: e.target.value } : a,
                      ),
                    })
                  }
                />
              </label>
              <button
                type="button"
                onClick={() =>
                  update({
                    ...data,
                    exceptions: data.exceptions.filter((_, j) => j !== i),
                  })
                }
              >
                Quitar excepción
              </button>
            </fieldset>
          ))}
          <button
            type="button"
            onClick={() =>
              update({
                ...data,
                exceptions: [
                  ...data.exceptions,
                  { starts: "", ends: "", available: false, reason: "" },
                ],
              })
            }
          >
            Añadir excepción
          </button>
          <label>
            Motivo de la actualización
            <textarea name="reason" required maxLength={500} />
          </label>
          <p>
            Si afecta citas o propuestas vigentes, el cambio no se guardará.
          </p>
          <button disabled={busy}>Guardar disponibilidad</button>
        </form>
      )}
    </>
  );
}
