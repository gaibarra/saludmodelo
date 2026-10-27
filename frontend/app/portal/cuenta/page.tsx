"use client";
import { FormEvent, Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api, setCsrf } from "../../../lib/api";
import {
  AppointmentCard,
  Appointment,
} from "../../../components/AppointmentCards";
type RealService = {
  id: number;
  name: string;
  school_name: string;
  area: string;
  request_enabled: boolean;
  sites: { id: number; name: string }[];
};
type Session = {
  enabled: boolean;
  authenticated: boolean;
  name: string;
  email: string;
  csrf: string;
};
function AccountContent() {
  const search = useSearchParams();
  const initial = search.get("servicio") || "odontologia";
  const [available, setAvailable] = useState<string[]>([]);
  const [catalogue, setCatalogue] = useState<RealService[]>([]);
  const [session, setSession] = useState<Session>();
  const [items, setItems] = useState<Appointment[]>([]);
  const [mode, setMode] = useState<"login" | "register">("register");
  const [service, setService] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const refresh = useCallback(async () => {
    const [s, catalog] = await Promise.all([
      api<Session>("public/session/"),
      api<{ real_services: RealService[] }>("public/services/"),
    ]);
    setCatalogue(catalog.real_services);
    setAvailable(
      catalog.real_services
        .filter((s) => s.request_enabled)
        .map((s) => String(s.id)),
    );
    setService(
      (current) =>
        current ||
        String(
          catalog.real_services.find((s) => s.area === initial)?.id ||
            catalog.real_services[0]?.id ||
            "",
        ),
    );
    setCsrf(s.csrf);
    setSession(s);
    if (s.authenticated) {
      const rows = await api<{ results: Appointment[] }>(
        "public/appointments/",
      );
      setItems(rows.results);
    } else setItems([]);
  }, [initial]);
  useEffect(() => {
    refresh().catch((e) => setError((e as Error).message));
  }, [refresh]);
  async function account(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setMessage("");
    const f = new FormData(e.currentTarget);
    try {
      const path = mode === "register" ? "public/register/" : "public/session/";
      const payload =
        mode === "register"
          ? {
              first_name: f.get("first_name"),
              last_name: f.get("last_name"),
              email: f.get("email"),
              phone: f.get("phone"),
              password: f.get("password"),
            }
          : { email: f.get("email"), password: f.get("password") };
      const s = await api<Session>(path, "POST", payload);
      setCsrf(s.csrf);
      await refresh();
      setMessage("Acceso correcto. Ya puedes consultar y enviar solicitudes.");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setMessage("");
    const f = new FormData(e.currentTarget);
    try {
      await api("public/appointments/", "POST", {
        service_id: Number(service),
        preferred_site: f.get("site") ? Number(f.get("site")) : null,
        preferred_day: f.get("day") || null,
        reason: f.get("reason"),
        availability: f.get("availability"),
        client_key: crypto.randomUUID(),
      });
      await refresh();
      setMessage(
        "Solicitud enviada. Revisa su estado aquí; todavía no hay una cita confirmada.",
      );
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="portal-main portal-account">
      <span className="portal-eyebrow">TU ESPACIO</span>
      <h1>Mi cuenta</h1>
      <p className="portal-account-intro">
        Una sola cuenta de usuario de servicios te permite solicitar atención en
        la Escuela de Salud y en la Escuela de Odontología y consultar tus
        solicitudes.
      </p>
      {error && (
        <p role="alert" className="portal-alert error">
          {error}
        </p>
      )}
      {message && (
        <p role="status" className="portal-alert success">
          {message}
        </p>
      )}
      {!session ? (
        <p>Cargando cuenta…</p>
      ) : !session.enabled ? (
        <div className="portal-alert">
          El catálogo está disponible para exploración. El registro y las
          solicitudes de usuarios aún no se encuentran habilitados.
        </div>
      ) : !session.authenticated ? (
        <div className="portal-account-grid">
          <section className="portal-box">
            <h2>
              {mode === "register"
                ? "Crear cuenta de usuario de servicios"
                : "Ingresar a mi cuenta"}
            </h2>
            <p>Usa tu correo personal para consultar tus solicitudes.</p>
            <form onSubmit={account}>
              {mode === "register" && (
                <>
                  <label htmlFor="patient-surnames">Apellidos</label>
                  <input
                    id="patient-surnames"
                    maxLength={150}
                    name="last_name"
                    autoComplete="family-name"
                    required
                  />
                  <label htmlFor="patient-name">Nombre</label>
                  <input
                    id="patient-name"
                    maxLength={150}
                    name="first_name"
                    autoComplete="given-name"
                    required
                    minLength={2}
                  />
                </>
              )}
              <label htmlFor="patient-email">Correo electrónico</label>
              <input
                id="patient-email"
                name="email"
                maxLength={254}
                type="email"
                autoComplete="email"
                required
              />
              {mode === "register" && (
                <>
                  <label htmlFor="patient-phone">Teléfono de contacto</label>
                  <input
                    id="patient-phone"
                    name="phone"
                    maxLength={20}
                    type="tel"
                    autoComplete="tel"
                    required
                    minLength={10}
                  />
                </>
              )}
              <label htmlFor="patient-password">Contraseña</label>
              <input
                id="patient-password"
                name="password"
                type="password"
                autoComplete={
                  mode === "register" ? "new-password" : "current-password"
                }
                required
                minLength={mode === "register" ? 12 : 1}
              />
              <button className="portal-button" disabled={busy}>
                {mode === "register" ? "Crear cuenta" : "Ingresar"}
              </button>
            </form>
            <button
              type="button"
              onClick={() =>
                setMode(mode === "register" ? "login" : "register")
              }
            >
              {mode === "register" ? "Ya tengo cuenta" : "Crear una cuenta"}
            </button>
          </section>
          <aside className="portal-box">
            <h2>Lo que podrás hacer</h2>
            <p>
              Seleccionar un servicio, enviar tu solicitud y consultar si fue
              confirmada. La cita se confirma cuando aceptas la propuesta desde
              tu cuenta o por teléfono.
            </p>
            <p>
              En este formulario sólo pedimos datos de contacto. No escribas
              información clínica.
            </p>
          </aside>
        </div>
      ) : (
        <>
          <div className="portal-account-grid">
            <section className="portal-box">
              <h2>Solicitar atención</h2>
              <p>Hola, {session.name}. Elige el servicio que necesitas.</p>
              <form onSubmit={submit}>
                <label htmlFor="service-select">Servicio</label>
                <select
                  id="service-select"
                  value={service}
                  onChange={(e) => setService(e.target.value)}
                >
                  {catalogue.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.school_name} · {s.name}
                      {!s.request_enabled ? " · aún no recibe solicitudes" : ""}
                    </option>
                  ))}
                </select>
                <label htmlFor="site-select">Sede preferida</label>
                <select id="site-select" name="site">
                  <option value="">Cualquiera</option>
                  {catalogue
                    .find((s) => s.id === Number(service))
                    ?.sites.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                </select>
                <label htmlFor="preferred-day">Día preferido (opcional)</label>
                <input
                  id="preferred-day"
                  type="date"
                  name="day"
                  min={new Date(
                    Date.now() - new Date().getTimezoneOffset() * 60000,
                  )
                    .toISOString()
                    .slice(0, 10)}
                />
                <label>
                  Motivo general (sin historia clínica)
                  <textarea name="reason" maxLength={500} required />
                </label>
                <label>
                  Disponibilidad preferida
                  <textarea name="availability" maxLength={500} required />
                </label>
                <p>
                  La preferencia no garantiza disponibilidad. Crear tu cuenta no
                  genera una cita.
                </p>
                <button
                  className="portal-button"
                  disabled={busy || !available.includes(service)}
                >
                  Enviar solicitud
                </button>
                {!available.includes(service) && (
                  <p role="status">
                    Este servicio aún no recibe solicitudes. Puedes seguir
                    explorando las seis áreas.
                  </p>
                )}
              </form>
            </section>
            <aside className="portal-box">
              <h2>Datos de la cuenta</h2>
              <p>
                <strong>{session.name}</strong>
                <br />
                {session.email}
              </p>
              <button
                type="button"
                onClick={async () => {
                  try {
                    await api("session/", "DELETE");
                    await refresh();
                  } catch (err) {
                    setError((err as Error).message);
                  }
                }}
              >
                Cerrar sesión
              </button>
            </aside>
          </div>
          <section style={{ marginTop: 42 }}>
            <h2>Mis solicitudes</h2>
            {items.length === 0 ? (
              <p>Aún no has enviado solicitudes.</p>
            ) : (
              <div className="portal-request-list">
                {items.map((row) => (
                  <AppointmentCard
                    key={row.id + ":" + row.etag}
                    row={row}
                    refresh={refresh}
                  />
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </main>
  );
}

export default function AccountPage() {
  return (
    <Suspense
      fallback={
        <main className="portal-main portal-account">
          <p>Cargando cuenta…</p>
        </main>
      }
    >
      <AccountContent />
    </Suspense>
  );
}
