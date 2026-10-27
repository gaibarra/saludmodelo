"use client";
import { FormEvent, Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { api, setCsrf } from "../../lib/api";
import { Resource } from "../../components/AppointmentCards";
import "../portal/portal.css";
type Configuration = {
  school: string;
  services: {
    id: number;
    name: string;
    hours: number;
    coverage_issue: string;
  }[];
  resources: Resource[];
  sites: { id: number; name: string }[];
  people: { id: number; name: string }[];
};
function Content() {
  const params = useSearchParams();
  const school = params.get("school");
  const [data, setData] = useState<Configuration>();
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [edit, setEdit] = useState<Resource>();
  const [kind, setKind] = useState("room");
  const refresh = useCallback(async () => {
    const session = await api<{ csrf: string }>("session/");
    setCsrf(session.csrf);
    setData(await api<Configuration>(`agenda/schools/${school}/`));
  }, [school]);
  useEffect(() => {
    refresh().catch((e) => setError((e as Error).message));
  }, [refresh]);
  async function save(e: FormEvent<HTMLFormElement>, action: string) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const body =
        action === "hold_hours"
          ? {
              action,
              service: Number(f.get("service")),
              hours: Number(f.get("hours")),
            }
          : {
              action,
              name: f.get("name"),
              kind: f.get("kind"),
              site: Number(f.get("site")),
              professional: f.get("professional")
                ? Number(f.get("professional"))
                : null,
              services: f.getAll("services").map(Number),
              active: f.get("active") === "on",
              ...(edit ? { id: edit.id, version: edit.etag } : {}),
            };
      await api(`agenda/schools/${school}/`, "POST", body);
      setEdit(undefined);
      setKind("room");
      await refresh();
      setMessage(
        "Configuración guardada. No se asignaron responsables automáticamente.",
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="salud-portal portal-staff">
      <Link href={`/escuelas?school=${school}`}>← Escuela</Link>
      <h1>Configuración de agenda{data ? `: ${data.school}` : ""}</h1>
      <p>
        Registra únicamente recursos reales. Asigna al titular y sus suplentes
        desde las funciones de colaboradores. Cada recurso reservado queda
        ocupado durante toda la cita.
      </p>
      {error && <p role="alert">{error}</p>}
      {message && <p role="status">{message}</p>}
      {data && (
        <>
          <h2>Servicios y cobertura</h2>
          {data.services.map((s) => (
            <p key={s.id}>
              {s.name} · reserva {s.hours} h ·{" "}
              {s.coverage_issue || "Recibe solicitudes"}
            </p>
          ))}
          <form className="portal-box" onSubmit={(e) => save(e, "hold_hours")}>
            <h2>Plazo de aceptación</h2>
            <label>
              Servicio
              <select aria-label="Servicio" name="service" required>
                {data.services.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Horas de reserva
              <input
                name="hours"
                type="number"
                min={1}
                max={168}
                defaultValue={24}
                required
              />
            </label>
            <p>
              Se aplica a nuevas propuestas; nunca vence después del inicio de
              la cita.
            </p>
            <button disabled={busy}>Guardar plazo</button>
          </form>
          <h2>Recursos registrados</h2>
          {data.resources.map((r) => (
            <p key={r.id}>
              {r.name} · {data.sites.find((s) => s.id === r.site)?.name} ·{" "}
              {r.active ? "Activo" : "Inactivo"}{" "}
              <button
                onClick={() => {
                  setEdit(r);
                  setKind(r.kind);
                }}
              >
                Editar {r.name}
              </button>
            </p>
          ))}
          <form
            key={edit?.id || "new"}
            className="portal-box"
            onSubmit={(e) => save(e, "resource")}
          >
            <h2>{edit ? "Editar recurso" : "Registrar recurso real"}</h2>
            <label>
              Nombre
              <input
                name="name"
                maxLength={160}
                defaultValue={edit?.name}
                required
              />
            </label>
            <label>
              Tipo
              <select
                aria-label="Tipo"
                name="kind"
                value={kind}
                onChange={(e) => setKind(e.target.value)}
              >
                <option value="room">Consultorio</option>
                <option value="chair">Sillón</option>
                <option value="professional">Profesional</option>
              </select>
            </label>
            {kind === "professional" && (
              <label>
                Profesional
                <select
                  aria-label="Profesional"
                  name="professional"
                  defaultValue={edit?.professional || ""}
                  required
                >
                  <option value="">Seleccionar</option>
                  {data.people.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label>
              Sede
              <select
                aria-label="Sede"
                name="site"
                defaultValue={edit?.site || ""}
                required
              >
                <option value="">Seleccionar</option>
                {data.sites.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </label>
            <fieldset>
              <legend>Servicios de esta escuela que usarán el recurso</legend>
              {data.services.map((s) => (
                <label key={s.id}>
                  <input
                    name="services"
                    type="checkbox"
                    value={s.id}
                    defaultChecked={edit?.services.includes(s.id)}
                  />
                  {s.name}
                </label>
              ))}
            </fieldset>
            <label>
              <input
                type="checkbox"
                name="active"
                defaultChecked={edit?.active ?? true}
              />
              Activo
            </label>
            <button disabled={busy}>Guardar recurso</button>
            {edit && (
              <button
                type="button"
                onClick={() => {
                  setEdit(undefined);
                  setKind("room");
                }}
              >
                Cancelar edición
              </button>
            )}
          </form>
        </>
      )}
    </main>
  );
}
export default function Agenda() {
  return (
    <Suspense fallback={<p>Cargando agenda…</p>}>
      <Content />
    </Suspense>
  );
}
