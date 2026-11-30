"use client";
import { FormEvent, Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import PatientDashboard from "../../../components/PatientDashboard";
import {
  friendlyError,
  loadPortalSession,
  invalidatePortalSession,
  type PortalSession,
} from "../../../lib/portal";
import { api, setCsrf } from "../../../lib/api";
function AccountContent() {
  const search = useSearchParams();
  const initial = search.get("servicio") || "";
  const [session, setSession] = useState<PortalSession>();

  const [mode, setMode] = useState<"login" | "register">(
    search.get("modo") === "ingresar" ? "login" : "register",
  );
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const refresh = useCallback(async () => {
    const s = await loadPortalSession();
    setCsrf(s.csrf);
    setSession(s);
    window.dispatchEvent(
      new CustomEvent("portal-session-changed", { detail: s.authenticated }),
    );
  }, []);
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
      const s = await api<PortalSession>(path, "POST", payload);
      setCsrf(s.csrf);
      invalidatePortalSession();
      await refresh();
      setMessage(
        "Acceso correcto. Tu cuenta no genera una cita; revisa los servicios disponibles.",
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
          {friendlyError(error)}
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
            {mode === "login" && (
              <p><Link href="/portal/cuenta/recuperar">¿Olvidaste tu contraseña?</Link></p>
            )}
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
              Seleccionar uno o varios servicios, enviar tus solicitudes y
              consultar si fue confirmada. La cita se confirma cuando aceptas la
              propuesta desde tu cuenta o por teléfono.
            </p>
            <p>
              En este formulario sólo pedimos datos de contacto. No escribas
              información clínica.
            </p>
          </aside>
        </div>
      ) : (
        <PatientDashboard
          session={session}
          initial={initial}
          onExpired={refresh}
          onLogout={async () => {
            await api("session/", "DELETE");
            invalidatePortalSession();
            setSession(undefined);
            setMessage("");
            setError("");
            await refresh();
          }}
        />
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
