"use client";
import { FormEvent, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { createPortal } from "react-dom";
import FullCalendar from "@fullcalendar/react";
import dayGridPlugin from "@fullcalendar/daygrid";
import timeGridPlugin from "@fullcalendar/timegrid";
import listPlugin from "@fullcalendar/list";
import interactionPlugin from "@fullcalendar/interaction";
import luxonPlugin from "@fullcalendar/luxon3";
import es from "@fullcalendar/core/locales/es";
import { DateTime } from "luxon";
import { api, setCsrf } from "../lib/api";
import { calendarTime, scheduleHours, slotMinutes, type TimedInterval, type WeeklyOpening } from "../lib/calendarHours";
import { friendlyError } from "../lib/portal";
import "../app/calendario/calendar.css";
import { appointmentOrder, AppointmentOrderFields, coordinationPath, OtherServices, suggest, SuggestedSlot } from "./clinical/Coordination";
import type { Appointment } from "./AppointmentCards";
import StatusBadge, { appointmentTone, type StatusTone } from "./StatusBadge";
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
  can_manage_hours: boolean;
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
type ResourceBlock = TimedInterval & {
  id: number;
  resource_id: number;
  available: boolean;
  reason?: string;
};
type BlockDraft = { starts: string; ends?: string; block?: ResourceBlock };
type EventPreview = {
  anchor: HTMLElement;
  title: string;
  time: string;
  status: string;
  tone: StatusTone;
  detail?: string;
  site?: string;
};
type Board = {
  openings: WeeklyOpening[];
  blocks: ResourceBlock[];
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
  requestDetails?: { row: Appointment };
  followup?: Followup;
};
type Followup = {
  id: string; name: string; service: number; service_name: string; site: number; site_name: string;
  timezone: string; starts: string; duration: number; accepted: boolean; resources: number[]; person: number;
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
  blocked: "Bloqueado",
};
const legendStatuses = ["confirmed", "held", "review", "attended", "absent", "expired", "cancelled", "blocked"];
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
function eventTime(start: string, end: string, zone: string) {
  const from = DateTime.fromISO(start, { zone, locale: "es-MX" });
  const to = DateTime.fromISO(end, { zone, locale: "es-MX" });
  const fromLabel = from.toFormat("d LLL yyyy · HH:mm");
  return `${fromLabel} – ${to.toFormat(from.hasSame(to, "day") ? "HH:mm" : "d LLL yyyy · HH:mm")}`;
}

function EventPreviewCard({
  preview, hold, release,
}: {
  preview: EventPreview;
  hold: () => void;
  release: () => void;
}) {
  const card = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const element = card.current;
    if (!element || !preview.anchor.isConnected) return;
    const anchor = preview.anchor.getBoundingClientRect();
    const { width, height } = element.getBoundingClientRect();
    const margin = 12;
    const gap = 6;
    const maxLeft = document.documentElement.clientWidth - width - margin;
    const maxTop = document.documentElement.clientHeight - height - margin;
    let left = anchor.right + gap;
    let top = anchor.top;
    if (left > maxLeft) {
      left = anchor.left - width - gap;
      if (left < margin) {
        left = anchor.left;
        top = anchor.bottom + gap <= maxTop ? anchor.bottom + gap : anchor.top - height - gap;
      }
    }
    element.style.left = `${Math.max(margin, Math.min(left, maxLeft))}px`;
    element.style.top = `${Math.max(margin, Math.min(top, maxTop))}px`;
    element.style.visibility = "visible";
  }, [preview]);
  return createPortal(
    <div ref={card} className="cal-event-preview" aria-hidden="true"
      onPointerEnter={hold} onPointerLeave={release}>
      <strong>{preview.title}</strong>
      <span>{preview.time}</span>
      <span>
        <StatusBadge tone={preview.tone}>{preview.status}</StatusBadge>
        {preview.detail && ` · ${preview.detail}`}
      </span>
      {preview.site && <span>{preview.site}</span>}
    </div>,
    document.body,
  );
}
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
function requestStart(zone: string, preferredDay: string | null, preferredTime?: string | null) {
  const next = nextBookingHour(zone);
  return preferredDay ? `${preferredDay}T${preferredTime?.slice(0, 5) || next.slice(11)}` : next;
}
function singleResource(resources: Resource[]) {
  return resources.length === 1 ? [resources[0].id] : [];
}
function AcceptanceFields() {
  const [representative, setRepresentative] = useState(false);
  return (
    <fieldset>
      <legend>Aceptación o contacto</legend>
      <label>
        Canal de aceptación
        <select name="channel" defaultValue="">
          <option value="">Seleccionar canal</option>
          <option value="in_person">Presencial</option>
          <option value="phone">Teléfono</option>
        </select>
      </label>
      <details>
        <summary>Interviene un representante</summary>
        <label className="cal-check">
          <input name="representative" type="checkbox" checked={representative}
            onChange={(event) => setRepresentative(event.target.checked)} />
          Registrar a un representante
        </label>
        {representative && <>
          <label>Nombre del representante<input name="contact_person" maxLength={150} /></label>
          <label>Relación con la persona<input name="relationship" maxLength={100} /></label>
          <label>Cómo se comprobó su autorización<input name="authorization" maxLength={500} /></label>
        </>}
      </details>
    </fieldset>
  );
}
function representativeDetails(fields: FormData) {
  return {
    contact_person: fields.get("contact_person"),
    relationship: fields.get("relationship"),
    authorization: fields.get("authorization"),
  };
}
export default function CalendarWorkspace() {
  const calendar = useRef<FullCalendar>(null);
  const router = useRouter();
  const searchParams = useSearchParams();
  const requestTarget = searchParams.get("solicitud");
  const followupTarget = searchParams.get("seguimiento");
  const confirmRequest = searchParams.get("modo") !== "agendar";
  const [board, setBoard] = useState<Board>();
  const [followups, setFollowups] = useState<Followup[]>([]);
  const [followupsError, setFollowupsError] = useState("");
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
  const [move, setMove] = useState<{ starts: string; ends: string }>();
  const [view, setView] = useState("timeGridWeek");
  const [fullDay, setFullDay] = useState(false);
  const [blockDraft, setBlockDraft] = useState<BlockDraft>();
  const [preview, setPreview] = useState<EventPreview>();
  const previewTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const holdPreview = useCallback(() => clearTimeout(previewTimer.current), []);
  const dismissPreview = useCallback(() => {
    holdPreview();
    setPreview(undefined);
  }, [holdPreview]);
  function releasePreview() {
    holdPreview();
    previewTimer.current = setTimeout(() => setPreview(undefined), 200);
  }
  const generation = useRef(0);
  const drawerOpen = !requestTarget && !followupTarget && !!(draft || selected || hours || blockDraft);
  useEffect(() => {
    dismissPreview();
    return holdPreview;
  }, [dismissPreview, holdPreview, drawerOpen, fullDay, range, view, service, site, resource, query, requestTarget, followupTarget]);
  useEffect(() => {
    if (!preview) return;
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape") dismissPreview();
    };
    document.addEventListener("keydown", escape);
    window.addEventListener("resize", dismissPreview);
    window.addEventListener("scroll", dismissPreview, true);
    return () => {
      document.removeEventListener("keydown", escape);
      window.removeEventListener("resize", dismissPreview);
      window.removeEventListener("scroll", dismissPreview, true);
    };
  }, [preview, dismissPreview]);
  const closeDrawer = useCallback(() => {
    setDraft(undefined);
    setSelected(undefined);
    setHours(undefined);
    setMove(undefined);
    setBlockDraft(undefined);
    const url = new URL(window.location.href);
    if (url.searchParams.has("solicitud") || url.searchParams.has("seguimiento")) {
      url.searchParams.delete("solicitud");
      url.searchParams.delete("seguimiento");
      url.searchParams.delete("modo");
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
  const displayResources = useMemo(() => (board?.resources || []).filter((item) =>
    (!site || String(item.site) === site) &&
    (!resource || String(item.id) === resource) &&
    (!service || item.services.includes(Number(service))),
  ), [board, resource, service, site]);
  const resourceZones = new Set(displayResources.map((item) => item.timezone));
  const zone = resourceZones.size === 1 ? displayResources[0].timezone : "America/Merida";
  const timeGrid = view.startsWith("timeGrid");
  const compact = timeGrid && !fullDay;
  const schedule = useMemo(() => {
    const activeResources = displayResources.filter((item) => item.active);
    const resourceIds = new Set(activeResources.map((item) => item.id));
    const extra = board?.blocks.filter((item) => item.available && resourceIds.has(item.resource_id));
    return scheduleHours(range, zone, activeResources, timeGrid ? board?.openings || [] : [],
      timeGrid ? extra || [] : [], timeGrid ? board?.results || [] : []);
  }, [board, displayResources, range, timeGrid, zone]);
  const manageableResources = displayResources.filter((item) => item.active && item.can_manage_hours);
  const calendarEvents = useMemo(() => [
    ...(board?.results || []).map((entry) => ({
      id: entry.id,
      title: entry.title,
      start: entry.starts,
      end: entry.ends,
      classNames: [`cal-state-${entry.status}`, `status-tone-${appointmentTone(entry.status)}`],
      editable: entry.can_operate && entry.status === "confirmed" &&
        DateTime.fromISO(entry.starts) > DateTime.now(),
      extendedProps: { entry },
    })),
    ...(board?.blocks || []).filter((block) =>
      !block.available && displayResources.some((item) => item.id === block.resource_id) &&
      (!compact || schedule.overlapsAttendance(block)),
    ).map((block) => ({
      id: "block-" + block.id,
      title: block.reason || "Horario bloqueado",
      start: block.starts,
      end: block.ends,
      classNames: ["cal-state-blocked", `status-tone-${appointmentTone("blocked")}`],
      editable: false,
      extendedProps: { block },
    })),
  ], [board, compact, displayResources, schedule]);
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
  const refreshFollowups = useCallback(async () => {
    try {
      const result = await api<{ results: Followup[] }>("staff/calendar/followups/");
      setFollowups(result.results);
      setFollowupsError("");
    } catch (failure) {
      setFollowupsError(friendlyError(failure));
    }
  }, []);
  const canSchedule = !!board?.services.some((item) => item.can_operate);
  const canScheduleHere = !!board?.services.some((item) =>
    item.can_operate && (!service || item.id === Number(service)) &&
    (!resource || displayResources.some((r) => r.services.includes(item.id))),
  );
  useEffect(() => {
    if (!canSchedule) return;
    void refreshFollowups();
    const poll = () => {
      if (document.visibilityState === "visible") void refreshFollowups();
    };
    const interval = window.setInterval(poll, 10000);
    document.addEventListener("visibilitychange", poll);
    return () => {
      clearInterval(interval);
      document.removeEventListener("visibilitychange", poll);
    };
  }, [canSchedule, refreshFollowups]);
  async function saved(confirmedBooking?: Entry) {
    closeDrawer();
    if (confirmedBooking) {
      setSelected(confirmedBooking);
      calendar.current?.getApi().gotoDate(confirmedBooking.starts);
    }
    setNotice(confirmedBooking ? "Cita confirmada." : "Cambio guardado. La agenda está actualizada.");
    await Promise.all([refresh(), refreshFollowups()]);
  }
  const open = (e: Entry, m?: { starts: string; ends: string }) => {
    dismissPreview();
    setDraft(undefined);
    setHours(undefined);
    setBlockDraft(undefined);
    setSelected(e);
    setMove(m);
  };
  function openBlock(next: BlockDraft) {
    dismissPreview();
    setSelected(undefined);
    setDraft(undefined);
    setHours(undefined);
    setBlockDraft(next);
  }
  function chooseTime(start: string, end: string | undefined, allDay: boolean) {
    if (error) return;
    if ((!canScheduleHere || (!allDay && !schedule.isOpen(start, end))) && manageableResources.length) {
      const starts = allDay ? DateTime.fromISO(start, { zone }).set({ hour: 8 }).toISO()! : start;
      openBlock({ starts, ends: allDay ? undefined : end });
      return;
    }
    if (!canScheduleHere) return;
    if (!allDay && !schedule.isOpen(start, end)) {
      setNotice("Fuera del horario de atención.");
      return;
    }
    setSelected(undefined);
    setHours(undefined);
    setBlockDraft(undefined);
    setDraft({ date: local(start, zone), service: service ? Number(service) : undefined });
  }
  const visibleFollowups = followups.filter((item) => !service || item.service === Number(service));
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
            setBlockDraft(undefined);
            setDraft({
              date: DateTime.now().setZone(zone).toFormat("yyyy-MM-dd'T'HH:mm"),
            });
          }}
        >
          ＋ Agendar cita
        </button>
      </header>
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
            Por agendar <span>{board ? board.pending_count + visibleFollowups.length : "…"}</span>
          </h2>
          {board?.pending.map((p) => (
            <button
              className="cal-pending"
              key={p.id}
              onClick={() => router.push(`/calendario?solicitud=${p.id}&modo=agendar`, { scroll: false })}
            >
              {p.name}
              <small>
                {board.services.find((s) => s.id === p.service)?.name}
              </small>
            </button>
          ))}
          {visibleFollowups.map((item) => (
            <button className="cal-pending" key={item.id}
              onClick={() => router.push(`/calendario?seguimiento=${item.id}`, { scroll: false })}>
              {item.name}
              <small>Siguiente cita · {DateTime.fromISO(item.starts).setZone(item.timezone).toFormat("dd/MM HH:mm")} · {item.site_name}</small>
            </button>
          ))}
          {followupsError && <p role="alert">No se pudieron actualizar los pendientes de sala. {followupsError}</p>}
          {board?.pending_count === 0 && !visibleFollowups.length && !followupsError && <p>No hay solicitudes pendientes.</p>}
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
              {r.can_manage_hours && (
                <button
                  className="cal-text"
                  onClick={() => {
                    setHours(r);
                    setSelected(undefined);
                    setDraft(undefined);
                    setBlockDraft(undefined);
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
            {timeGrid && (
              <button type="button" onClick={() => setFullDay(!fullDay)}>
                {fullDay ? "Mostrar horarios de atención" : "Ver día completo"}
              </button>
            )}
            {!!manageableResources.length && (
              <button type="button" disabled={!!error} onClick={() => {
                const now = DateTime.now().setZone(zone);
                const day = view.endsWith("Day") ? DateTime.fromISO(range.start, { zone }) : now;
                const start = day.hasSame(now, "day")
                  ? DateTime.fromISO(nextBookingHour(zone), { zone })
                  : day.set({ hour: 8, minute: 0 });
                openBlock({ starts: start.toISO()! });
              }}>
                Bloquear horario
              </button>
            )}
            <span>{zone}</span>
          </div>
          {compact && !!board && !schedule.slots.size && (
            <p className="cal-empty-hours">No hay horarios de atención registrados para este periodo. Puedes ver el día completo.</p>
          )}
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
            slotDuration={calendarTime(slotMinutes)}
            slotMinTime={compact ? calendarTime(schedule.first) : "00:00:00"}
            slotMaxTime={compact ? calendarTime(schedule.end) : "24:00:00"}
            slotLaneClassNames={({ time }) => compact && time && !schedule.slots.has(time.milliseconds / 60_000)
              ? ["cal-inactive-slot"] : []}
            slotLabelFormat={{ hour: "2-digit", minute: "2-digit", hour12: false }}
            nowIndicator
            nowIndicatorClassNames={({ date }) => compact && !schedule.isOpen(date.toISOString())
              ? ["cal-hidden-now"] : []}
            eventInteractive={false}
            selectable={(canScheduleHere || !!manageableResources.length) && !error}
            editable={!error}
            businessHours={timeGrid && (schedule.businessHours.length ? schedule.businessHours : [{
              daysOfWeek: [], startTime: "00:00", endTime: "00:15",
            }])}
            events={calendarEvents}
            datesSet={(a) => setRange((previous) => previous.start === a.startStr && previous.end === a.endStr
              ? previous : { start: a.startStr, end: a.endStr })}
            dateClick={(a) => chooseTime(a.dateStr, undefined, a.allDay)}
            select={(a) => {
              calendar.current?.getApi().unselect();
              chooseTime(a.startStr, a.endStr, a.allDay);
            }}
            eventClick={(a) => {
              const block = a.event.extendedProps.block as ResourceBlock | undefined;
              if (block) openBlock({ starts: block.starts, block });
              if (a.event.extendedProps.entry)
                open(a.event.extendedProps.entry);
            }}
            eventDragStart={dismissPreview}
            eventResizeStart={dismissPreview}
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
            eventContent={(a) => {
              const block = a.event.extendedProps.block as ResourceBlock | undefined;
              const entry = a.event.extendedProps.entry as Entry | undefined;
              const item = entry || block;
              if (!item) return null;
              const blockResource = block && displayResources.find((r) => r.id === block.resource_id);
              const key = entry?.status ?? "blocked";
              const status = names[key] || key;
              const tone = appointmentTone(key);
              const detail = entry?.origin ? channels[entry.origin] : blockResource?.name;
              const time = eventTime(item.starts, item.ends, zone);
              const summary = [status, detail].filter(Boolean).join(" · ");
              function show(anchor: HTMLElement) {
                holdPreview();
                setPreview({
                  anchor, title: a.event.title, time, status, tone, detail,
                  site: entry?.site_name || blockResource?.site_name,
                });
              }
              return (
                <div
                  className="cal-event"
                  role="button"
                  tabIndex={0}
                  aria-label={`${a.event.title}, ${blockResource ? blockResource.name : status}`}
                  aria-description={`${time}. ${summary}`}
                  onPointerEnter={(event) => {
                    if (event.pointerType === "mouse") show(event.currentTarget);
                  }}
                  onPointerLeave={(event) => {
                    if (!event.currentTarget.matches(":focus-visible")) releasePreview();
                  }}
                  onFocus={(event) => show(event.currentTarget)}
                  onBlur={dismissPreview}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ") {
                      event.preventDefault();
                      event.stopPropagation();
                      if (entry) open(entry);
                      if (block) openBlock({ starts: block.starts, block });
                    }
                  }}
                >
                  {a.timeText && <span className="cal-event-time">{a.timeText}</span>}
                  <strong>{a.event.title}</strong>
                  <small>
                    {a.view.type.startsWith("list") ? (
                      <StatusBadge tone={tone}>{status}</StatusBadge>
                    ) : status}
                    {detail && ` · ${detail}`}
                  </small>
                </div>
              );
            }}
          />
          <ul className="cal-legend" aria-label="Estados del calendario">
            {legendStatuses.map((status) => (
              <li key={status}>
                <StatusBadge tone={appointmentTone(status)}>
                  {status === "cancelled" ? "Cancelada o liberada" : names[status]}
                </StatusBadge>
              </li>
            ))}
          </ul>
        </section>
        {drawerOpen && (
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
                key={draft.date}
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
            {blockDraft && (
              <BlockForm
                key={blockDraft.block?.id ?? blockDraft.starts}
                draft={blockDraft}
                resources={blockDraft.block ? displayResources : manageableResources}
                zone={zone}
                onSaved={async () => {
                  setNotice(blockDraft.block ? "Bloqueo retirado." : "Horario bloqueado.");
                  closeDrawer();
                  await refresh();
                }}
              />
            )}
          </aside>
        )}
      </div>
      {(requestTarget || followupTarget) && (
        <RequestBookingDialog
          key={`${requestTarget}-${followupTarget}-${confirmRequest}`}
          requestId={requestTarget}
          followupId={followupTarget}
          confirmOnly={confirmRequest}
          ready={ready}
          board={board}
          boardError={error}
          zone={zone}
          onClose={closeDrawer}
          onSaved={saved}
        />
      )}
      {preview && (
        <EventPreviewCard preview={preview} hold={holdPreview} release={releasePreview} />
      )}
    </main>
  );
}
function BlockForm({
  draft, resources, zone, onSaved,
}: {
  draft: BlockDraft;
  resources: Resource[];
  zone: string;
  onSaved: () => Promise<void>;
}) {
  const sites = new Map(resources.map((item) => [item.site, item.site_name]));
  const [site, setSite] = useState(sites.size === 1 ? resources[0].site : 0);
  const atSite = resources.filter((item) => item.site === site);
  const actualZone = atSite[0]?.timezone || zone;
  const [selected, setSelected] = useState(() => singleResource(atSite));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const retry = useRef<{ data: string; key: string }>(null);
  const block = draft.block;
  const blockResource = block && resources.find((item) => item.id === block.resource_id);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const fields = new FormData(event.currentTarget);
    setError("");
    setBusy(true);
    try {
      if (block) {
        await api(`staff/calendar/blocks/${block.id}/`, "DELETE");
      } else {
        const data = {
          resources: selected,
          starts: iso(String(fields.get("starts")), actualZone),
          ends: iso(String(fields.get("ends")), actualZone),
          reason: fields.get("reason"),
        };
        const serialized = JSON.stringify(data);
        if (retry.current?.data !== serialized) retry.current = { data: serialized, key: uid() };
        await api("staff/calendar/blocks/", "POST", { ...data, client_key: retry.current.key });
      }
      await onSaved();
    } catch (failure) {
      setError(friendlyError(failure));
    } finally {
      setBusy(false);
    }
  }

  const end = draft.ends ?? DateTime.fromISO(draft.starts).plus({ hours: 1 }).toISO()!;
  const detailZone = blockResource?.timezone || zone;
  function describe(date: string) {
    return DateTime.fromISO(date, { zone: detailZone }).setLocale("es-MX").toLocaleString(DateTime.DATETIME_MED);
  }
  return (
    <>
      <h2>{block ? block.reason || "Horario bloqueado" : "Bloquear horario"}</h2>
      {error && <p role="alert" className="cal-error">{error}</p>}
      {block ? (
        <>
          <p>{blockResource?.name} · {blockResource?.site_name}</p>
          <p>{describe(block.starts)} – {describe(block.ends)}</p>
          {blockResource?.can_manage_hours && (
            <form onSubmit={save}><button disabled={busy}>Retirar bloqueo</button></form>
          )}
        </>
      ) : (
        <form onSubmit={save}>
          {sites.size === 1 ? <p>{atSite[0]?.site_name}</p> : (
            <label>
              Sede
              <select required value={site || ""} onChange={(event) => {
                const next = Number(event.target.value);
                setSite(next);
                setSelected(singleResource(resources.filter((item) => item.site === next)));
              }}>
                <option value="">Seleccionar</option>
                {[...sites].map(([id, name]) => <option key={id} value={id}>{name}</option>)}
              </select>
            </label>
          )}
          {!!atSite.length && (
            <fieldset>
              <legend>Recursos que se bloquearán</legend>
              {atSite.map((item) => (
                <label className="cal-check" key={item.id}>
                  <input type="checkbox" checked={selected.includes(item.id)}
                    onChange={(event) => setSelected(event.target.checked
                      ? [...selected, item.id] : selected.filter((id) => id !== item.id))} />
                  {item.name}
                </label>
              ))}
            </fieldset>
          )}
          <label>Inicio<input name="starts" type="datetime-local" defaultValue={local(draft.starts, actualZone)} required /></label>
          <label>Fin<input name="ends" type="datetime-local" defaultValue={local(end, actualZone)} required /></label>
          <small>Hora de la sede · {actualZone}</small>
          <label>Actividad o motivo<input name="reason" maxLength={500} placeholder="Ej. reunión de equipo" required /></label>
          <button disabled={busy || !selected.length}>Guardar bloqueo</button>
        </form>
      )}
    </>
  );
}
function RequestBookingDialog({
  requestId, followupId, confirmOnly, ready, board, boardError, zone, onClose, onSaved,
}: {
  requestId: string | null;
  followupId: string | null;
  confirmOnly: boolean;
  ready: boolean;
  board?: Board;
  boardError: string;
  zone: string;
  onClose: () => void;
  onSaved: (confirmedBooking?: Entry) => Promise<void>;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [draft, setDraft] = useState<BookingDraft>();
  const [error, setError] = useState("");
  const [discarding, setDiscarding] = useState(false);
  useEffect(() => {
    const modal = dialog.current!;
    const overflow = document.body.style.overflow;
    modal.showModal();
    document.body.style.overflow = "hidden";
    return () => {
      modal.close();
      document.body.style.overflow = overflow;
    };
  }, []);
  useEffect(() => {
    if (!ready) return;
    let active = true;
    async function loadDraft(): Promise<BookingDraft> {
      if (followupId) {
        const followup = await api<Followup>(`staff/calendar/followups/${encodeURIComponent(followupId)}/`);
        return { date: local(followup.starts, followup.timezone), service: followup.service, followup };
      }
      const { results: [row] } = await api<{ results: Appointment[] }>(
        `staff/appointments/?${new URLSearchParams({ request: requestId || "" })}`,
      );
      if (!row?.can_operate || !row.service_id || !["pending", "information"].includes(row.status)) {
        throw Error("Esta solicitud ya no está disponible para agendar.");
      }
      return { date: "", request: row.id, service: row.service_id, requestDetails: { row } };
    }
    loadDraft().then((result) => {
      if (active) setDraft(result);
    }).catch(() => {
      if (active) setError("No se pudo abrir el pendiente. Consulta su estado o vuelve a la agenda.");
    });
    return () => { active = false; };
  }, [ready, requestId, followupId]);

  async function discard() {
    if (!followupId || discarding || !window.confirm("¿Retirar esta sugerencia de Por agendar?")) return;
    setDiscarding(true);
    try {
      await api(`staff/calendar/followups/${encodeURIComponent(followupId)}/`, "POST", { client_key: uid() });
      await onSaved();
    } catch (failure) {
      setError(friendlyError(failure));
    } finally {
      setDiscarding(false);
    }
  }

  function close() {
    dialog.current?.close();
    onClose();
  }
  const failure = error || (!board ? boardError : "");
  return (
    <dialog
      ref={dialog}
      className="cal-request-dialog"
      aria-labelledby="cal-request-title"
      onCancel={(event) => {
        event.preventDefault();
        close();
      }}
    >
      <header>
        <h2 id="cal-request-title">{followupId ? "Siguiente cita" : confirmOnly ? "Agendar y confirmar cita" : "Agendar solicitud"}</h2>
        <button type="button" onClick={close}>Cerrar</button>
      </header>
      {failure ? (
        <>
          <p role="alert" className="cal-error">{failure}</p>
          {requestId && <Link href={`/solicitudes-servicio?request=${encodeURIComponent(requestId)}`}>
            Volver a la solicitud
          </Link>}
        </>
      ) : draft && board ? (
        <>
          <BookingForm board={board} draft={draft} zone={zone} onSaved={onSaved} />
          {followupId && <details><summary>Gestionar pendiente</summary>
            <button type="button" onClick={discard} disabled={discarding}>Retirar sugerencia</button>
          </details>}
        </>
      ) : <p role="status">Abriendo solicitud…</p>}
    </dialog>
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
  const requested = draft.requestDetails?.row;
  const followup = draft.followup;
  const fixedPerson = !!(requested || followup);
  const preferredSite = followup?.site ?? requested?.preferred_site ??
    (new Set(resourceList.map((r) => r.site)).size === 1 ? resourceList[0].site : undefined);
  const [site, setSite] = useState(() =>
    resourceList.some((r) => r.site === preferredSite) ? String(preferredSite) : "",
  );
  const siteResources = resourceList.filter((r) => r.site === Number(site));
  const actualZone = siteResources[0]?.timezone || zone;
  const [initialStart] = useState(() =>
    requested ? requestStart(actualZone, requested.preferred_day, requested.preferred_time) :
      draft.date || nextBookingHour(actualZone),
  );
  const [resources, setResources] = useState(() =>
    followup?.resources.length ? followup.resources : singleResource(siteResources),
  );
  const [roomAgreement, setRoomAgreement] = useState(!!followup?.accepted);
  const [alternatives, setAlternatives] = useState<{ starts: string; ends: string }[]>([]);
  const [repeat, setRepeat] = useState(false),
    [days, setDays] = useState<number[]>([]),
    [error, setError] = useState(""),
    [preview, setPreview] = useState(false),
    [busy, setBusy] = useState(false),
    [review, setReview] = useState<{ starts: string; conflict?: string }[]>([]),
    [excluded, setExcluded] = useState<string[]>([]);
  const [key, setKey] = useState(uid);
  const formRef = useRef<HTMLFormElement>(null);
  const [bookingError, setBookingError] = useState("");
  const bookingErrorRef = useRef<HTMLParagraphElement>(null);
  const startInput = useRef<HTMLInputElement>(null);
  const startEdited = useRef(false);
  const [suggestions, setSuggestions] = useState<SuggestedSlot[]>([]);
  const [sameDay, setSameDay] = useState(false);
  const current = board.services.find((s) => s.id === Number(service));
  const personId = followup?.person ?? person?.id;
  const subject = draft.request ? { request: draft.request } :
    followup ? { followup: followup.id } : { person: personId };
  const coordination = personId && current?.clinical_coordination_sites?.includes(Number(site));
  useEffect(() => {
    let live = true;
    if (current && !fixedPerson)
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
  }, [current?.school, search, fixedPerson]);
  useEffect(() => {
    if (bookingError) bookingErrorRef.current?.focus();
  }, [bookingError]);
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
    if (busy || !current?.can_operate) return;
    const submitter = (e.nativeEvent as SubmitEvent).submitter;
    const intent = submitter instanceof HTMLButtonElement ? submitter.value : "";
    if (!["review", "confirm", "proposal"].includes(intent)) return;
    setBusy(true);
    setError("");
    setBookingError("");
    try {
      const f = new FormData(e.currentTarget);
      const slots = buildSlots(f);
      if (!slots.length) throw Error("No hay fechas seleccionadas.");
      const confirm = intent === "confirm";
      const origin = roomAgreement && confirm ? "in_person" : String(f.get("channel") || "");
      if (confirm && !["phone", "in_person"].includes(origin)) {
        throw Error("Elija cómo aceptó la persona, en sala o por teléfono.");
      }
      const acceptance = !confirm ? {} : roomAgreement ? { use_room_acceptance: true } :
        f.has("representative") ? { representative_acceptance: representativeDetails(f) } : { patient_accepted: true };
      const payload = {
        service: Number(service),
        ...subject,
        site: Number(site),
        resources,
        slots,
        origin: origin || (fixedPerson ? "account" : "phone"),
        ...acceptance,
        instructions: f.get("instructions"),
        client_key: key,
        preview: intent === "review",
        ...(coordination && sameDay ? { same_day_requested: true } : {}),
        ...(coordination && appointmentOrder(f) ? { clinical_order: appointmentOrder(f) } : {}),
      };
      const r = await api<{
        conflicts?: { index: number; reason: string[] }[];
        results: Entry[];
      }>("staff/calendar/bookings/", "POST", payload);
      if (intent === "review") {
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
        const booking = confirm && r.results[0];
        await onSaved(booking ? { ...booking, request: draft.request } : undefined);
      }
    } catch (e) {
      let conflicts: { reason: string[] }[] | undefined;
      try {
        conflicts = JSON.parse((e as Error).message).conflicts;
      } catch {}
      setBookingError(conflicts?.flatMap((item) => item.reason).join(" ") || friendlyError(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      {requested ? (
        <section className="cal-request-summary" aria-label="Datos solicitados">
          <p><strong>{requested.patient_name}</strong></p>
          <dl>
            <dt>Sede solicitada</dt><dd>{requested.preferred_site_name}</dd>
            {requested.preferred_day && <>
              <dt>Fecha solicitada</dt>
              <dd>{DateTime.fromISO(requested.preferred_day).toFormat("dd/MM/yyyy")}{requested.preferred_time && ` · ${requested.preferred_time.slice(0, 5)}`}</dd>
            </>}
            {requested.availability && <><dt>Disponibilidad indicada</dt><dd>{requested.availability}</dd></>}
            {requested.reason && <><dt>Motivo general</dt><dd>{requested.reason}</dd></>}
          </dl>
          <Link href={`/solicitudes-servicio?request=${draft.request}`}>Volver a la solicitud</Link>
        </section>
      ) : followup ? (
        <section className="cal-request-summary" aria-label="Sugerencia de sala">
          <strong>{followup.name}</strong><p>{followup.service_name} · {followup.site_name}</p>
          {followup.accepted && <p>{roomAgreement ? "La persona aceptó este horario en sala." : "El horario cambió. Confirma sólo después de acordar el nuevo horario."}</p>}
        </section>
      ) : <h2>Nueva cita</h2>}
      {error && (
        <p role="alert" className="cal-error">
          {error}
        </p>
      )}
      <label>
        Servicio
        <select
          value={service}
          disabled={fixedPerson}
          onChange={(e) => {
            const nextService = e.target.value;
            const eligible = board.resources.filter((r) => r.active && r.services.includes(Number(nextService)));
            const onlySite = new Set(eligible.map((r) => r.site)).size === 1;
            setService(nextService);
            setPerson(undefined);
            setSite(onlySite ? String(eligible[0].site) : "");
            setResources(onlySite ? singleResource(eligible) : []);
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
      {fixedPerson && !current?.can_operate && (
        <p className="cal-error" role="alert">El servicio requiere un permiso de agenda vigente.</p>
      )}
      {!fixedPerson && (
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
        onChange={(event) => {
          const field = event.target;
          if (!["channel", "representative", "contact_person", "relationship", "authorization"].includes(field.name)) {
            setPreview(false);
          }
          if (["starts", "duration", "site"].includes(field.name)) {
            setRoomAgreement(false);
            setAlternatives([]);
          }
          setKey(uid());
        }}
      >
        <label>
          Sede
          <select
            name="site"
            value={site}
            required
            onChange={(e) => {
              const nextSite = e.target.value;
              const nextResources = resourceList.filter((r) => r.site === Number(nextSite));
              setSite(nextSite);
              setResources(singleResource(nextResources));
              if (requested && !startEdited.current && startInput.current) {
                startInput.current.value = requestStart(nextResources[0]?.timezone || zone, requested.preferred_day, requested.preferred_time);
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
            defaultValue={followup?.duration ?? 60}
            required
          />
        </label>
        <p>Hora de la sede: {actualZone}</p>
        <button
          type="button"
          disabled={(!fixedPerson && !person) || !resources.length}
          onClick={async () => {
            try {
              const f = new FormData(formRef.current!);
              if (coordination && personId) {
                const start = String(f.get("starts") || draft.date).slice(0, 10);
                const result = await suggest(personId, Number(service), Number(site), resources, start, Number(f.get("duration")), sameDay, undefined, appointmentOrder(f));
                setSuggestions(result.results);
                setReview([]);
                setError(result.results.length ? "" : "Sin opciones coordinadas en los próximos 28 días.");
                return;
              }
              const r = await api<{
                results: { starts: string; ends: string }[];
              }>("staff/calendar/availability/", "POST", {
                service: Number(service),
                ...subject,
                site: Number(site),
                resources,
                starts: iso(String(f.get("starts")), actualZone),
                duration: Number(f.get("duration")),
              });
              setAlternatives(r.results);
              setError(r.results.length ? "" : "No hay horarios disponibles en los próximos siete días.");
            } catch (e) {
              setError(String(e));
            }
          }}
        >
          Buscar horarios disponibles
        </button>
        {!!alternatives.length && (
          <ul aria-label="Horarios disponibles">
            {alternatives.map((slot) => <li key={slot.starts}>
              <button type="button" onClick={() => {
                if (startInput.current) startInput.current.value = local(slot.starts, actualZone);
                startEdited.current = true;
                setRoomAgreement(false);
                setPreview(false);
                setBookingError("");
                setKey(uid());
                setAlternatives([]);
              }}>{DateTime.fromISO(slot.starts).setZone(actualZone).toFormat("dd/MM HH:mm")}</button>
            </li>)}
          </ul>
        )}
        {coordination && personId && <>
          <label className="cal-check"><input type="checkbox" checked={sameDay} onChange={(e) => {
            setSameDay(e.target.checked); setSuggestions([]); setKey(uid());
          }} />El paciente solicitó opciones el mismo día</label>
          {!!suggestions.length && <ul>{suggestions.map((slot) => <li key={slot.starts}>
            <button type="button" onClick={() => {
              const control = formRef.current?.elements.namedItem("starts");
              if (control instanceof HTMLInputElement) control.value = local(slot.starts, actualZone);
              startEdited.current = true; setRoomAgreement(false); setPreview(false); setBookingError("");
              setKey(uid()); setSuggestions([]);
            }}>{DateTime.fromISO(slot.starts).setZone(actualZone).toFormat("dd/MM HH:mm")}{slot.shared_day ? " · mismo día" : " · día distinto"}</button>
          </li>)}</ul>}
          <AppointmentOrderFields path={coordinationPath(personId, Number(service), Number(site))} />
          <details>
            <summary>Consultar otros servicios de Salud</summary>
            <OtherServices path={coordinationPath(personId, Number(service), Number(site))} zone={actualZone} />
          </details>
        </>}
        <details>
          <summary>Más opciones</summary>
        {!followup && <label className="cal-check">
          <input
            type="checkbox"
            checked={repeat}
            onChange={(e) => setRepeat(e.target.checked)}
          />
          Agendar varias sesiones
        </label>}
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
        </details>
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
        {!roomAgreement && <AcceptanceFields />}
        {bookingError && (
          <p ref={bookingErrorRef} role="alert" tabIndex={-1} className="cal-error">
            {bookingError}
          </p>
        )}
        <div className="cal-booking-actions">
          {repeat && !preview ? (
            <button name="intent" value="review" disabled={busy || (!fixedPerson && !person) || !resources.length || !current?.can_operate || !!current.issue}>
              Revisar fechas de la serie
            </button>
          ) : (
            <>
              <button name="intent" value="confirm" disabled={busy || (!fixedPerson && !person) || !resources.length || !current?.can_operate || !!current.issue}>
                {busy ? "Guardando…" : "Confirmar cita"}
              </button>
              <button name="intent" value="proposal" disabled={busy || (!fixedPerson && !person) || !resources.length || !current?.can_operate || !!current.issue}>
                Enviar propuesta
              </button>
            </>
          )}
        </div>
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
  const [action, setAction] = useState(move ? "reschedule" : ""),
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
  const [reason, setReason] = useState("");
  const [changeAgreed, setChangeAgreed] = useState(false);
  const [suggestions, setSuggestions] = useState<SuggestedSlot[]>([]);
  const rescheduleForm = useRef<HTMLFormElement>(null);
  const coordinated = !entry.legacy && !!entry.person && board.services.find((item) => item.id === entry.service)?.clinical_coordination_sites?.includes(Number(site));
  const actualZone =
    board.resources.find((r) => r.site === Number(site))?.timezone ||
    entry.timezone ||
    zone;
  const now = DateTime.now(),
    future = DateTime.fromISO(entry.starts) > now;
  const needsContact = ["accept", "cancel"].includes(action) || (action === "reschedule" && changeAgreed);
  const needsReason = ["cancel", "reschedule"].includes(action);
  const correction = ["attended", "absent"].includes(action) && ["attended", "absent"].includes(entry.status);
  const availableActions = [
    { value: "accept", label: "Confirmar propuesta", enabled: entry.status === "held" && future },
    { value: "reschedule", label: "Cambiar horario", enabled: (entry.status === "confirmed" && future) || ["expired", "review"].includes(entry.status) },
    { value: "cancel", label: "Cancelar cita", enabled: ["expired", "review"].includes(entry.status) || (["confirmed", "held"].includes(entry.status) && future) },
    { value: "attended", label: "Registrar asistencia", enabled: ["confirmed", "attended", "absent"].includes(entry.status) && !future },
    { value: "absent", label: "Registrar inasistencia", enabled: ["confirmed", "attended", "absent"].includes(entry.status) && DateTime.fromISO(entry.ends) <= now },
    { value: "incident", label: "Registrar incidencia", enabled: true },
  ];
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
      const channel = String(f.get("channel") || "");
      if (needsContact && !["phone", "in_person"].includes(channel)) {
        throw Error("Indique si la gestión fue presencial o por teléfono.");
      }
      const start = action === "reschedule" ? iso(String(f.get("starts")), actualZone) : "";
      const payload = {
        action,
        revision: entry.revision,
        client_key: key,
        reason: String(f.get("reason") || "").trim() || reason ||
          (action === "accept" ? "Aceptación registrada en agenda." : "Resultado registrado en agenda."),
        channel: channel || (action === "reschedule" ? "account" : "in_person"),
        ...(needsContact
          ? f.has("representative") ? { representative_contact: representativeDetails(f) } : { direct_contact: true }
          : {}),
        ...(action === "reschedule"
          ? {
              starts: start,
              ends: DateTime.fromISO(start).plus({ minutes: Number(f.get("duration")) }).toISO(),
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
      if (action === "cancel" && !window.confirm("¿Cancelar las citas seleccionadas?"))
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
      setError(friendlyError(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <h2>{entry.title}</h2>
      <p>
        <StatusBadge tone={appointmentTone(entry.status)}>{names[entry.status] || entry.status}</StatusBadge> ·{" "}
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
      {entry.can_operate && (
        <div className="cal-booking-actions" aria-label="Acciones de la cita">
          {availableActions.filter((item) => item.enabled).map((item) => (
            <button type="button" key={item.value} aria-pressed={action === item.value} disabled={busy}
              onClick={() => { setAction(item.value); setReason(""); setChangeAgreed(false); setError(""); setKey(uid()); }}>
              {item.label}
            </button>
          ))}
        </div>
      )}
      {entry.can_operate && action && (
        <form ref={rescheduleForm} onSubmit={submit} onChange={() => setKey(uid())}>
          {!future && action === "incident" && (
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
                    const duration = Number(values.get("duration"));
                    const result = await suggest(entry.person.id, entry.service, Number(site), resources,
                      start.toISODate() || "", duration, sameDay, entry.status === "confirmed" ? entry.id : undefined, appointmentOrder(values));
                    setSuggestions(result.results);
                    setError(result.results.length ? "" : "Sin opciones coordinadas en los próximos 28 días.");
                  } catch (e) { setError(String(e)); }
                }}>Sugerir otro horario</button>
                {!!suggestions.length && <ul>{suggestions.map((slot) => <li key={slot.starts}>
                  <button type="button" onClick={() => {
                    const form = rescheduleForm.current;
                    const start = form?.elements.namedItem("starts");
                    if (start instanceof HTMLInputElement) start.value = local(slot.starts, actualZone);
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
                    setResources(singleResource(board.resources.filter((r) => r.site === Number(e.target.value) && r.services.includes(entry.service) && r.active)));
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
                Duración del nuevo horario (minutos)
                <input
                  type="number"
                  name="duration"
                  min={1}
                  max={480}
                  required
                  defaultValue={Math.round(DateTime.fromISO(move?.ends || entry.ends).diff(DateTime.fromISO(move?.starts || entry.starts), "minutes").minutes)}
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
                <input name="confirm_change" type="checkbox" checked={changeAgreed}
                  onChange={(event) => setChangeAgreed(event.target.checked)} />
                La persona aceptó el nuevo horario; sustituir la cita al guardar
              </label>
              <p>Si no ha aceptado, se guardará una alternativa temporal.</p>
            </fieldset>
          )}
          {needsContact ? <AcceptanceFields key={action} /> : action === "incident" && (
            <label>
              Canal del aviso
              <select name="channel">
                <option value="in_person">Presencial</option>
                <option value="phone">Teléfono</option>
              </select>
            </label>
          )}
          {needsReason && (
            <label>
              Motivo
              <select required value={reason} onChange={(event) => setReason(event.target.value)}>
                <option value="">Seleccionar motivo</option>
                <option value="Solicitud de la persona">Solicitud de la persona</option>
                <option value="Disponibilidad del servicio">Disponibilidad del servicio</option>
                <option value="Otro motivo">Otro motivo</option>
              </select>
            </label>
          )}
          {(reason === "Otro motivo" || correction || action === "incident") && (
            <label>Motivo y observaciones<textarea name="reason" required maxLength={2000} /></label>
          )}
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
                    · <StatusBadge tone={appointmentTone(s.status)}>{names[s.status] || s.status}</StatusBadge>
                  </li>
                ))}
            </ul>
          )}
          <button disabled={busy}>Guardar gestión</button>
        </form>
      )}
      {!entry.can_operate && (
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
