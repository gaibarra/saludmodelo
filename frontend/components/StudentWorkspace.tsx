"use client";
import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { api, listApi, setCsrf } from "../lib/api";
import { friendlyError } from "../lib/portal";
import {
  Practice,
  PracticeCard,
  PracticeFields,
  practicePayload,
  hours,
  labels,
} from "./AcademicPractice";
import PasswordChange from "./PasswordChange";
import MFA, { Session } from "./MFA";
import "../app/academico/academic.css";
import "../app/alumno/student.css";
type Placement = {
  id: number;
  service_name: string;
  site_name: string;
  supervisor_name: string;
  supervisor_label?: string;
  student_roles?: string[];
  cycle_name: string;
  group: string;
  starts: string;
  ends: string;
  target_minutes: number | null;
  validated_minutes: number;
  can_submit: boolean;
  revoked_at: string | null;
  cycle_closed: boolean;
};
type Overview = {
  pending_corrections: number;
  student: {
    id: number;
    name: string;
    enrollment: string;
    program: string;
    school_name: string;
    email: string;
    mobile: string;
  };
  placements: Placement[];
  states: { status: string; participations: number; minutes: number }[];
  can_work: boolean;
};
type Rubric = {
  id: number;
  title: string;
  criterion: string;
  version: number;
  required_level: number;
  levels: { label: string; description: string }[];
};
type Evaluation = {
  rubric: Rubric;
  state: string;
  evaluation: {
    score: number;
    rationale: string;
    evaluator: string;
    created_at: string;
    rubric_snapshot: Rubric;
  } | null;
};
type Report = {
  id: number;
  cycle_name: string;
  closed_at: string;
  sequence: number;
};
const sections = {
  inicio: "Mi inicio",
  practicas: "Mis prácticas",
  evaluaciones: "Mis evaluaciones",
  avance: "Mi avance",
  cuenta: "Mi cuenta",
};
type Section = keyof typeof sections;
const stateLabels: Record<string, string> = {
  not_evaluated: "Pendiente de evaluación",
  needs_review: "Pendiente de revisión docente",
  achieved: "Nivel alcanzado",
  not_achieved: "Por fortalecer",
};
export default function StudentWorkspace() {
  const [section, setSection] = useState<Section>("inicio"),
    [data, setData] = useState<Overview>(),
    [session, setSession] = useState<Session>();
  const [clinicalAccess,setClinicalAccess] = useState(false);
  const [refreshToken, setRefreshToken] = useState(0);
  const [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [ready, setReady] = useState(false),
    [busy, setBusy] = useState(false);
  const [rows, setRows] = useState<Practice[]>([]),
    [page, setPage] = useState(1),
    [next, setNext] = useState<string | null>(null),
    [filter, setFilter] = useState("");
  const [placement, setPlacement] = useState(""),
    [evaluations, setEvaluations] = useState<Evaluation[]>([]),
    [evaluationsReady, setEvaluationsReady] = useState(false),
    [reports, setReports] = useState<Report[]>([]);
  const key = useRef<{ fingerprint: string; key: string } | null>(null),
    running = useRef(false),
    generation = useRef(0),
    evalGeneration = useRef(0);
  const refresh = useCallback(async () => {
    const [o, rs] = await Promise.all([
      api<Overview>("academic/me/"),
      listApi<Report>("academic/me/reports/"),
    ]);
    setData(o);
    setReports(rs);
    setRefreshToken((t) => t + 1);
    setPlacement((old) =>
      o.placements.some((p) => String(p.id) === old)
        ? old
        : String(o.placements[0]?.id || ""),
    );
  }, []);
  const loadRows = useCallback(async () => {
    const seq = ++generation.current;
    const r = await api<{ results: Practice[]; next: string | null }>(
      `academic/me/practices/?page=${page}${filter ? "&status=" + filter : ""}`,
    );
    if (seq !== generation.current) return;
    setRows(r.results);
    setNext(r.next);
  }, [page, filter]);
  useEffect(() => {
    let live = true;
    (async () => {
      const s = await api<Session>("session/");
      setCsrf(s.csrf);
      if (!live) return;
      setSession(s);
      if (s.mfa_verified) {
        api<{ available: boolean }>("clinical/access/").then((result) => {
          if (live) setClinicalAccess(result.available);
        }).catch(() => {});
      }
      if (!s.authenticated) {
        setReady(true);
        return;
      }
      await refresh();
      if (!live) return;
      const value = new URLSearchParams(window.location.search).get("seccion");
      if (value && value in sections) setSection(value as Section);
      setReady(true);
    })().catch((e) => {
      if (live) {
        setError(friendlyError(e));
        setReady(true);
      }
    });
    return () => {
      live = false;
    };
  }, [refresh]);
  useEffect(() => {
    if (data) void loadRows().catch((e) => setError(friendlyError(e)));
  }, [!!data, loadRows]);
  useEffect(() => {
    const seq = ++evalGeneration.current;
    setEvaluations([]);
    setEvaluationsReady(false);
    if (!placement) return;
    api<{ results: Evaluation[] }>(
      `academic/placements/${placement}/evaluations/`,
    )
      .then((r) => {
        if (seq === evalGeneration.current) {
          setEvaluations(r.results);
          setEvaluationsReady(true);
        }
      })
      .catch((e) => {
        if (seq === evalGeneration.current) {
          setError(friendlyError(e));
          setEvaluationsReady(true);
        }
      });
  }, [placement, refreshToken]);
  async function saved() {
    await Promise.all([refresh(), loadRows()]);
    setNotice("Registro guardado. Tu docente responsable revisará la información.");
  }
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (running.current) return;
    running.current = true;
    setBusy(true);
    setError("");
    setNotice("");
    const form = e.currentTarget;
    const f = new FormData(form);
    const payload = {
      ...practicePayload(f),
      placement: Number(f.get("placement")),
    };
    const fingerprint = JSON.stringify(payload);
    if (key.current?.fingerprint !== fingerprint)
      key.current = { fingerprint, key: crypto.randomUUID() };
    try {
      await api("academic/practices/", "POST", {
        ...payload,
        client_key: key.current.key,
      });
      form.reset();
      key.current = null;
      setPage(1);
      await saved();
    } catch (e) {
      setError(friendlyError(e));
    } finally {
      running.current = false;
      setBusy(false);
    }
  }
  function choose(s: Section) {
    setSection(s);
    window.history.replaceState(null, "", "/alumno?seccion=" + s);
    setNotice("");
    requestAnimationFrame(() =>
      document.getElementById("student-section-title")?.focus(),
    );
  }
  if (!ready)
    return (
      <main>
        <p role="status">Cargando tu espacio académico…</p>
      </main>
    );
  if (!session?.authenticated)
    return (
      <main>
        <h1>Mi espacio de alumno</h1>
        <p>Ingresa con tu matrícula para consultar tu información.</p>
        <Link href="/personal">Ingresar</Link>
      </main>
    );
  if (!data)
    return (
      <main>
        <h1>Mi espacio de alumno</h1>
        <p role="alert">
          {error ||
            "Tu cuenta aún no tiene un registro académico. Consulta a la coordinación de tu escuela."}
        </p>
        <Link href="/personal?espacio=personal">Volver al acceso</Link>
      </main>
    );
  const s = data.student,
    assigned = data.placements.length > 0,
    capturable = data.placements.filter((p) => p.can_submit);
  const returned = data.pending_corrections;
  return (
    <main className="student-space">
      <header className="student-heading">
        <div>
          <p className="student-eyebrow">{s.school_name}</p>
          <h1>Mi espacio de alumno</h1>
          <p>
            <strong>{s.name}</strong> · Matrícula {s.enrollment}
          </p>
          <p>Programa: {s.program}</p>
        </div>
        <div className="student-account-actions">
          {clinicalAccess && <Link href="/expediente">Consultar expedientes asignados</Link>}
          {data.can_work && (
            <Link href="/personal?espacio=personal">
              Ir a mi espacio de colaborador
            </Link>
          )}
          <button
            onClick={async () => {
              try {
                await api("session/", "DELETE");
                window.location.assign("/personal");
              } catch (e) {
                setError(friendlyError(e));
              }
            }}
          >
            Cerrar sesión
          </button>
        </div>
      </header>
      <button
        onClick={() => {
          setError("");
          void Promise.all([refresh(), loadRows()]).catch((e) =>
            setError(friendlyError(e)),
          );
        }}
      >
        Actualizar mi información
      </button>
      <nav className="student-nav" aria-label="Mi formación">
        {Object.entries(sections).map(([id, label]) => (
          <button
            key={id}
            aria-current={section === id ? "page" : undefined}
            onClick={() => choose(id as Section)}
          >
            {label}
          </button>
        ))}
      </nav>
      {error && (
        <div role="alert" className="error">
          {error}
        </div>
      )}
      {notice && <p role="status">{notice}</p>}
      <h2 id="student-section-title" tabIndex={-1}>
        {sections[section]}
      </h2>
      <section hidden={section !== "inicio"}>
        {!assigned ? (
          <div className="panel">
            <h3>Tu cuenta está lista</h3>
            <p>
              Tu escuela aún no te asigna una práctica. Consulta a tu
              coordinación para conocer el servicio, el periodo y tu docente responsable.
            </p>
            <p>
              Mientras tanto, revisa tus datos y cambia tu contraseña
              provisional.
            </p>
            <button onClick={() => choose("cuenta")}>Revisar mi cuenta</button>
          </div>
        ) : (
          <>
            <div className="panel">
              <h3>Tu siguiente paso</h3>
              {returned > 0 ? (
                <p>
                  Tienes {returned} práctica(s) devuelta(s). Revisa las
                  observaciones de tu docente responsable y envía tus correcciones.
                </p>
              ) : (
                <p>
                  Consulta tus asignaciones y registra las actividades que hayas
                  realizado.
                </p>
              )}
              <button
                onClick={() => {
                  setFilter(returned ? "returned" : "");
                  setPage(1);
                  choose("practicas");
                }}
              >
                {returned ? "Revisar correcciones" : "Ver mis prácticas"}
              </button>
            </div>
            <div className="student-grid">
              {data.placements.map((p) => (
                <Assignment key={p.id} row={p} />
              ))}
            </div>
          </>
        )}
        {(!s.email || !s.mobile) && (
          <p className="panel">
            Tu contacto está incompleto. Solicita a la coordinación de tu
            escuela que registre{" "}
            {!s.email && !s.mobile
              ? "tu correo y móvil"
              : !s.email
                ? "tu correo"
                : "tu móvil"}
            .
          </p>
        )}
      </section>
      <section hidden={section !== "practicas"}>
        <p>
          Registra tu participación real. Tu docente responsable revisa la evidencia y
          valida el tiempo.
        </p>
        <div className="student-grid">
          {data.placements.map((p) => (
            <Assignment key={p.id} row={p} />
          ))}
        </div>
        {!assigned && (
          <p className="panel">
            Aún no tienes prácticas asignadas. Consulta a la coordinación de tu
            escuela.
          </p>
        )}
        {capturable.length > 0 && (
          <details className="panel">
            <summary>Registrar mi práctica</summary>
            <form onSubmit={submit}>
              <fieldset disabled={busy}>
                <label>
                  Mi práctica asignada
                  <select name="placement" required defaultValue="">
                    <option value="" disabled>
                      Seleccionar asignación
                    </option>
                    {capturable.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.service_name} · {p.cycle_name} · {p.supervisor_name}
                      </option>
                    ))}
                  </select>
                </label>
                <PracticeFields />
                <button>{busy ? "Enviando…" : "Enviar a mi docente"}</button>
              </fieldset>
            </form>
          </details>
        )}
        <label>
          Estado de mis registros
          <select
            value={filter}
            onChange={(e) => {
              setFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="">Todos</option>
            {Object.entries(labels)
              .filter(([k]) =>
                ["submitted", "returned", "validated", "void"].includes(k),
              )
              .map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
          </select>
        </label>
        {!rows.length && <p>No hay registros para esta selección.</p>}
        {rows.map((row) => (
          <PracticeCard key={row.id} row={row} onSaved={saved} />
        ))}
        <div className="student-pages">
          <button disabled={page === 1} onClick={() => setPage((p) => p - 1)}>
            Anterior
          </button>
          <span>Página {page}</span>
          <button disabled={!next} onClick={() => setPage((p) => p + 1)}>
            Siguiente
          </button>
        </div>
      </section>
      <section hidden={section !== "evaluaciones"}>
        <p>
          Consulta qué se espera de tu participación y las observaciones de tu
          supervisor.
        </p>
        {!assigned ? (
          <p className="panel">
            Las evaluaciones aparecerán cuando tu escuela asigne tus prácticas y
            sus criterios de evaluación.
          </p>
        ) : (
          <>
            <label>
              Mi asignación
              <select
                value={placement}
                onChange={(e) => setPlacement(e.target.value)}
              >
                {data.placements.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.service_name} · {p.cycle_name}
                  </option>
                ))}
              </select>
            </label>
            {!evaluationsReady ? (
              <p>Cargando criterios…</p>
            ) : !evaluations.length ? (
              <p>Tu escuela aún no registra criterios para esta asignación.</p>
            ) : (
              evaluations.map((r) => (
                <article className="panel" key={r.rubric.id}>
                  <h3>{r.rubric.title}</h3>
                  <p>{r.rubric.criterion}</p>
                  <p>
                    <strong>{stateLabels[r.state] || r.state}</strong>
                  </p>
                  <p>
                    Nivel esperado:{" "}
                    {r.rubric.levels[r.rubric.required_level - 1]?.label} ·
                    Criterios versión {r.rubric.version}
                  </p>
                  <details>
                    <summary>Cómo se evalúa</summary>
                    <ol>
                      {r.rubric.levels.map((l, i) => (
                        <li key={i}>
                          <strong>{l.label}</strong>: {l.description}
                        </li>
                      ))}
                    </ol>
                  </details>
                  {r.evaluation && (
                    <>
                      <p>
                        Resultado registrado (criterios versión{" "}
                        {r.evaluation.rubric_snapshot.version}):{" "}
                        {r.evaluation.rubric_snapshot.levels[
                          r.evaluation.score - 1
                        ]?.label || r.evaluation.score}
                      </p>
                      <p>Observaciones: {r.evaluation.rationale}</p>
                      <small>
                        {r.evaluation.evaluator} ·{" "}
                        {new Date(r.evaluation.created_at).toLocaleString(
                          "es-MX",
                        )}
                      </small>
                    </>
                  )}
                </article>
              ))
            )}
          </>
        )}
      </section>
      <section hidden={section !== "avance"}>
        {!assigned ? (
          <p className="panel">
            Todavía no hay una asignación para calcular tu avance. Esto no
            representa una falta de cumplimiento.
          </p>
        ) : (
          <>
            <div className="student-grid">
              {["submitted", "returned", "validated", "void"].map((status) => {
                const total = data.states.find((s) => s.status === status);
                return (
                  <div className="panel" key={status}>
                    <h3>{labels[status]}</h3>
                    <strong>{hours(total?.minutes || 0)}</strong>
                    <p>{total?.participations || 0} registro(s)</p>
                  </div>
                );
              })}
            </div>
            {data.placements.map((p) => (
              <article className="panel" key={p.id}>
                <h3>
                  {p.service_name} · {p.cycle_name}
                </h3>
                <p>
                  {hours(p.validated_minutes)} validadas
                  {p.target_minutes !== null
                    ? ` de ${hours(p.target_minutes)} de meta`
                    : "; tu escuela aún no establece una meta de tiempo."}
                </p>
                {p.target_minutes !== null && p.target_minutes > 0 && (
                  <progress
                    aria-label={"Avance validado en " + p.service_name}
                    value={Math.min(p.validated_minutes, p.target_minutes)}
                    max={p.target_minutes}
                  />
                )}
              </article>
            ))}
            <p>Las horas validadas no acreditan automáticamente el ciclo.</p>
          </>
        )}
        <h3>Mis informes individuales</h3>
        {!reports.length ? (
          <p>
            Aún no hay informes individuales cerrados disponibles. Se mostrarán
            cuando tu escuela autorice el cierre correspondiente.
          </p>
        ) : (
          reports.map((r) => (
            <p key={r.id}>
              <Link
                href={`/academico/informes/${r.id}?student=${s.id}&espacio=alumno`}
              >
                {r.cycle_name} · Informe individual, versión {r.sequence}
              </Link>
            </p>
          ))
        )}
      </section>
      <section hidden={section !== "cuenta"}>
        <div className="panel">
          <dl>
            <dt>Nombre</dt>
            <dd>{s.name}</dd>
            <dt>Usuario / matrícula</dt>
            <dd>{s.enrollment}</dd>
            <dt>Escuela</dt>
            <dd>{s.school_name}</dd>
            <dt>Programa</dt>
            <dd>{s.program}</dd>
            <dt>Correo</dt>
            <dd>{s.email || "Pendiente de completar"}</dd>
            <dt>Móvil</dt>
            <dd>{s.mobile || "Pendiente de completar"}</dd>
          </dl>
          <p>
            Para corregir tus datos, solicita apoyo a la coordinación de tu
            escuela.
          </p>
        </div>
        <PasswordChange />
        {session && (
          <details className="panel">
            <summary>Seguridad adicional de mi cuenta</summary>
            <MFA
              session={session}
              onComplete={() => window.location.reload()}
            />
          </details>
        )}
      </section>
      <footer className="student-footer">
        <Link href="/portal/directorio">Directorio público de servicios</Link>
      </footer>
    </main>
  );
}
function Assignment({ row: p }: { row: Placement }) {
  return (
    <article className="panel">
      <h3>{p.service_name}</h3>
      <p>
        {p.cycle_name} · Grupo {p.group}
      </p>
      <p>Sede: {p.site_name}</p>
      <p>
        {p.supervisor_label || "Supervisor"}: {p.supervisor_name}
        {p.student_roles?.length ? ` · ${p.student_roles.join(", ")}` : ""}
      </p>
      <p>
        Periodo: {p.starts} al {p.ends}
      </p>
      {p.revoked_at ? (
        <p>Asignación retirada; tu historial se conserva.</p>
      ) : p.cycle_closed ? (
        <p>Ciclo cerrado; disponible para consulta.</p>
      ) : !p.can_submit ? (
        <p>El registro está pendiente de habilitación por tu escuela.</p>
      ) : null}
    </article>
  );
}
