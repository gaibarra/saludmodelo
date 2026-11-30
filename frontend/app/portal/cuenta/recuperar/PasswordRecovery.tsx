"use client";
import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { api } from "../../../../lib/api";
import {
  friendlyError,
  loadPortalSession,
  invalidatePortalSession,
  type PortalSession,
} from "../../../../lib/portal";

type ResetLink = { uid: string; token: string };
const account = "/portal/cuenta?modo=ingresar";
const invalidLink = "El enlace ya no es válido. Solicita uno nuevo.";

function isInvalidLink(error: unknown) {
  if (!(error instanceof Error)) return false;
  try {
    const body = JSON.parse(error.message);
    return body?.code === "invalid_reset_link";
  } catch {
    return false;
  }
}

export default function PasswordRecovery() {
  const [session, setSession] = useState<PortalSession>();
  const [link, setLink] = useState<ResetLink>();
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [finished, setFinished] = useState(false);

  async function refresh() {
    try {
      setSession(await loadPortalSession());
    } catch (failure) {
      setError(friendlyError(failure));
    }
  }

  useEffect(() => {
    function readLink() {
      const hash = window.location.hash;
      if (!hash) return;
      const fields = new URLSearchParams(hash.slice(1));
      window.history.replaceState(null, "", window.location.pathname);
      const uid = fields.get("uid");
      const token = fields.get("token");
      setFinished(false);
      setNotice("");
      if (uid && token && uid.length <= 32 && token.length <= 128) {
        setError("");
        setLink({ uid, token });
      } else {
        setLink(undefined);
        setError(invalidLink);
      }
    }
    readLink();
    window.addEventListener("hashchange", readLink);
    void refresh();
    return () => window.removeEventListener("hashchange", readLink);
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || !session?.password_reset_enabled) return;
    const form = event.currentTarget;
    const fields = new FormData(form);
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = link
        ? await api<{ detail: string }>(
            "public/password-reset/confirm/",
            "POST",
            {
              ...link,
              new_password: fields.get("new_password"),
              confirm_password: fields.get("confirm_password"),
            },
          )
        : await api<{ detail: string }>(
            "public/password-reset/request/",
            "POST",
            {
              email: fields.get("email"),
            },
          );
      form.reset();
      setNotice(result.detail);
      if (link) {
        invalidatePortalSession();
        setLink(undefined);
        setFinished(true);
      }
    } catch (failure) {
      if (isInvalidLink(failure)) {
        form.reset();
        setLink(undefined);
        setError(invalidLink);
      } else {
        setError(friendlyError(failure));
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="portal-main portal-account">
      <h1>{link ? "Elige una contraseña nueva" : "Recuperar contraseña"}</h1>
      <section className="portal-box">
        {error && (
          <p role="alert" className="portal-alert error">
            {error}
          </p>
        )}
        {notice && (
          <p role="status" className="portal-alert success">
            {notice}
          </p>
        )}
        {!session ? (
          error ? (
            <button
              type="button"
              onClick={() => {
                setError("");
                void refresh();
              }}
            >
              Reintentar
            </button>
          ) : (
            <p role="status">Cargando…</p>
          )
        ) : !session.password_reset_enabled ? (
          <p>La recuperación de contraseña todavía no está disponible.</p>
        ) : (
          !finished && (
            <form key={link ? "confirm" : "request"} onSubmit={submit}>
              {link ? (
                <>
                  <p>Usa al menos 12 caracteres.</p>
                  <label htmlFor="reset-new">Nueva contraseña</label>
                  <input
                    id="reset-new"
                    name="new_password"
                    type="password"
                    autoComplete="new-password"
                    minLength={12}
                    maxLength={128}
                    required
                  />
                  <label htmlFor="reset-confirm">
                    Confirma la nueva contraseña
                  </label>
                  <input
                    id="reset-confirm"
                    name="confirm_password"
                    type="password"
                    autoComplete="new-password"
                    minLength={12}
                    maxLength={128}
                    required
                  />
                </>
              ) : (
                <>
                  <label htmlFor="reset-email">Correo electrónico</label>
                  <input
                    id="reset-email"
                    name="email"
                    type="email"
                    autoComplete="email"
                    maxLength={254}
                    required
                  />
                </>
              )}
              <button className="portal-button" disabled={busy}>
                {busy
                  ? "Un momento…"
                  : link
                    ? "Guardar nueva contraseña"
                    : "Enviar enlace"}
              </button>
            </form>
          )
        )}
        {session?.password_reset_support_url && (
          <p>
            ¿Ya no tienes acceso a tu correo?{" "}
            <a href={session.password_reset_support_url} rel="noreferrer">
              Contacta a soporte
            </a>
            .
          </p>
        )}
        <p>
          <Link href={account}>Ingresar a mi cuenta</Link>
        </p>
      </section>
    </main>
  );
}
