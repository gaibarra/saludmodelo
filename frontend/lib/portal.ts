function validationMessage(value: unknown): string {
  if (typeof value === "string") return value;
  if (value && typeof value === "object") {
    return Object.values(value).map(validationMessage).filter(Boolean).join(" ");
  }
  return "";
}

export function friendlyError(error: unknown): string {
  const message = error instanceof Error ? error.message : String(error);
  try {
    const data = JSON.parse(message);
    if (typeof data === "string") return data;
    const labels: Record<string, string> = {
      phone: "Teléfono",
      email: "Correo",
      password: "Contraseña",
      reason: "Motivo",
      availability: "Disponibilidad",
      current_password: "Contraseña actual",
      new_password: "Nueva contraseña",
      confirm_password: "Confirmación",
    };
    return Object.entries(data)
      .filter(([k]) => k !== "conflicting_request")
      .map(
        ([k, v]) =>
          `${labels[k] ? labels[k] + ": " : ""}${validationMessage(v)}`,
      )
      .join(" ");
  } catch {
    return message.includes("Failed to fetch")
      ? "No se pudo conectar. Tus datos siguen aquí; intenta de nuevo."
      : message;
  }
}
export type RealService = {
  id: number;
  name: string;
  school: number;
  school_name: string;
  area: string;
  request_enabled: boolean;
  sites: { id: number; name: string; timezone?: string }[];
};
export type PortalSession = {
  enabled: boolean;
  authenticated: boolean;
  name: string;
  email: string;
  csrf: string;
  password_reset_enabled?: boolean;
  password_reset_support_url?: string;
};

// Share the initial session request: competing anonymous CSRF cookies must not
// overwrite the token used by the registration form.
import { api, setCsrf } from "./api";
let sessionRequest: Promise<PortalSession> | null = null;
let sessionEpoch = 0;
export function invalidatePortalSession() {
  sessionEpoch += 1;
  sessionRequest = null;
}
export function loadPortalSession(): Promise<PortalSession> {
  if (!sessionRequest) {
    const epoch = sessionEpoch;
    const pending: Promise<PortalSession> = api<PortalSession>(
      "public/session/",
    )
      .then((s) => {
        if (epoch !== sessionEpoch) return loadPortalSession();
        setCsrf(s.csrf);
        return s;
      })
      .finally(() => {
        if (sessionRequest === pending) sessionRequest = null;
      });
    sessionRequest = pending;
  }
  return sessionRequest;
}
