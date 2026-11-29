"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { api, setCsrf } from "../../lib/api";
import MFA, { Session } from "../MFA";
import { OtherServices } from "./Coordination";
import { AttachmentList, UploadForm } from "./Files";
import { HistoricalContinuity, ReviewAttendance } from "./HistoricalContinuity";
import { Interview } from "./Interview";
import { Notes } from "./Notes";
import {
  ClinicalEpisode,
  EpisodeDetails,
  clinicalStatus,
  dateLabel,
  episodePath,
} from "./types";
import "./clinical.css";

type ArchivePolicy = {
  policy_id: number;
  policy__service__name: string;
  policy__site__name: string;
  policy__service__school_id: number;
};
type Board = {
  results: ClinicalEpisode[];
  archive_policies: ArchivePolicy[];
  user: number;
};
type ArchivePerson = {
  id: number;
  name: string;
  folio: string;
  school: number;
};

function ReadyAppointments() {
  const [rows, setRows] = useState<
    {
      id: string;
      patient: string;
      service: string;
      site: string;
      starts: string;
      timezone: string;
    }[]
  >([]);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let active = true;
    api<{ results: typeof rows }>("clinical/appointments/ready/")
      .then((data) => {
        if (active) setRows(data.results);
      })
      .catch(() => {
        if (active) setFailed(true);
      });
    return () => {
      active = false;
    };
  }, []);
  if (failed || !rows.length) return null;
  return (
    <section className="panel">
      <h2>Citas atendidas para abrir expediente</h2>
      <ul className="clinical-timeline">
        {rows.map((row) => (
          <li key={row.id}>
            <Link
              href={`/expediente?cita=${row.id}`}
              onClick={(event) => {
                event.preventDefault();
                window.location.assign(`/expediente?cita=${row.id}`);
              }}
            >
              {row.patient}
            </Link>{" "}
            · {row.service} · {row.site} · {dateLabel(row.starts, row.timezone)}
          </li>
        ))}
      </ul>
    </section>
  );
}

function ArchiveOpening({
  policies,
  onOpened,
}: {
  policies: ArchivePolicy[];
  onOpened: (id: string) => void;
}) {
  const [people, setPeople] = useState<ArchivePerson[]>([]);
  const [person, setPerson] = useState<ArchivePerson>();
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [key, setKey] = useState("");
  const [busy, setBusy] = useState(false);

  async function lookup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setPerson(undefined);
    setPeople([]);
    try {
      const result = await api<{ results: ArchivePerson[] }>(
        "clinical/archive/people/?" + new URLSearchParams({ q: search }),
      );
      setPeople(result.results);
      if (!result.results.length)
        setError(
          "No se encontraron fichas. Recepción puede verificar o crear una ficha escolar.",
        );
    } catch (e) {
      setError((e as Error).message);
    }
  }
  async function open(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!person) return;
    setBusy(true);
    setError("");
    try {
      const result = await api<ClinicalEpisode>("clinical/episodes/", "POST", {
        person: person.id,
        policy: Number(new FormData(event.currentTarget).get("policy")),
        request_key: key,
        source: "paper",
      });
      onOpened(result.id);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel">
      <h2>Incorporar expediente en papel</h2>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <form onSubmit={lookup} className="clinical-inline">
        <label>
          Buscar ficha por nombre o folio
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            minLength={2}
            required
          />
        </label>
        <button>Buscar</button>
      </form>
      {!!people.length && (
        <form onSubmit={open} className="clinical-fields">
          <label>
            Paciente verificado
            <select
              required
              value={person?.id || ""}
              onChange={(event) => {
                setPerson(
                  people.find((item) => item.id === Number(event.target.value)),
                );
                setKey(crypto.randomUUID());
              }}
            >
              <option value="">Seleccione</option>
              {people.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name} · {item.folio}
                </option>
              ))}
            </select>
          </label>
          <label>
            Servicio y sede
            <select
              name="policy"
              required
              onChange={() => setKey(crypto.randomUUID())}
            >
              <option value="">Seleccione</option>
              {policies
                .filter(
                  (item) => item.policy__service__school_id === person?.school,
                )
                .map((item) => (
                  <option key={item.policy_id} value={item.policy_id}>
                    {item.policy__service__name} · {item.policy__site__name}
                  </option>
                ))}
            </select>
          </label>
          <button disabled={!person || busy}>Abrir registro de archivo</button>
        </form>
      )}
    </section>
  );
}

type Manifest = {
  records: number;
  expected_pages: number;
  observed_pages: number;
  approved_volumes: number;
  volumes: {
    id: string;
    episode: string;
    service: string;
    site: string;
    legacy_folio: string;
    volume: string;
    expected: number;
    observed: number | null;
    status: string;
  }[];
};
function ArchiveManifest({ onOpened }: { onOpened: (id: string) => void }) {
  const [result, setResult] = useState<Manifest>();
  const [error, setError] = useState("");
  return (
    <section className="panel">
      <h2>Conciliar lote de archivo</h2>
      <form
        className="clinical-inline"
        onSubmit={async (event) => {
          event.preventDefault();
          setError("");
          setResult(undefined);
          try {
            const batch = String(
              new FormData(event.currentTarget).get("batch"),
            );
            setResult(
              await api<Manifest>(
                "clinical/archive/manifest/?" + new URLSearchParams({ batch }),
              ),
            );
          } catch (e) {
            setError((e as Error).message);
          }
        }}
      >
        <label>
          Identificador de lote
          <input name="batch" required maxLength={120} />
        </label>
        <button>Consultar manifiesto</button>
      </form>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {result && (
        <>
          <p>
            {result.records} expedientes · {result.approved_volumes} de{" "}
            {result.volumes.length} volúmenes cotejados ·{" "}
            {result.observed_pages} de {result.expected_pages} páginas recibidas
          </p>
          <ul>
            {result.volumes.map((item) => (
              <li key={item.id}>
                <button onClick={() => onOpened(item.episode)}>
                  {item.legacy_folio} · volumen {item.volume}
                </button>{" "}
                {item.service} · {item.site} ·{" "}
                {clinicalStatus[item.status] || item.status}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

function Team({ episode }: { episode: EpisodeDetails }) {
  const [team, setTeam] = useState<
    {
      id: number;
      name: string;
      role: string;
      assigned: boolean;
      can_assign: boolean;
    }[]
  >();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const path = episodePath(episode.id) + "team/";
  async function refresh() {
    try {
      setTeam((await api<{ results: NonNullable<typeof team> }>(path)).results);
    } catch (e) {
      setError((e as Error).message);
    }
  }
  return (
    <details
      onToggle={(event) => {
        if (event.currentTarget.open && !team) void refresh();
      }}
    >
      <summary>Equipo y supervisión</summary>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {team?.map((item) => (
        <div className="clinical-summary" key={item.id}>
          {item.name} ·{" "}
          {item.role === "trainee" ? "Practicante o pasante" : "Profesional"}
          {item.can_assign && (
            <button
              type="button"
              disabled={busy || !episode.enabled}
              onClick={async () => {
                setBusy(true);
                setError("");
                try {
                  await api(path, "POST", {
                    grant: item.id,
                    action: item.assigned ? "revoke" : "assign",
                  });
                  await refresh();
                } catch (e) {
                  setError((e as Error).message);
                } finally {
                  setBusy(false);
                }
              }}
            >
              {item.assigned ? "Revocar asignación" : "Asignar al episodio"}
            </button>
          )}
        </div>
      ))}
    </details>
  );
}

function ClinicalCase({
  episode,
  self,
  reload,
}: {
  episode: EpisodeDetails;
  self: number;
  reload: () => Promise<void>;
}) {
  const [view, setView] = useState(
    episode.role === "coordinator" ? "coordination" : "interview",
  );
  const clinical = ["professional", "trainee"].includes(episode.role);
  const mayUpload =
    episode.role === "archive" &&
    episode.enabled &&
    ["archived", "import"].includes(episode.status);
  return (
    <>
      <header className="clinical-header">
        <h1>{episode.name}</h1>
        <p>
          {episode.service} · {episode.site} ·{" "}
          {clinicalStatus[episode.status] || episode.status}
        </p>
        <p className="clinical-folio">Folio clínico {episode.folio}</p>
        {["professional", "coordinator"].includes(episode.role) && (
          <Team episode={episode} />
        )}
      </header>
      {episode.role !== "coordinator" && (
        <nav className="clinical-actions" aria-label="Secciones del expediente">
          <button
            aria-pressed={view === "interview"}
            onClick={() => setView("interview")}
          >
            {clinical ? "Primera valoración" : "Identidad"}
          </button>
          {clinical && (
            <button
              aria-pressed={view === "notes"}
              onClick={() => setView("notes")}
            >
              Seguimiento
            </button>
          )}
          <button
            aria-pressed={view === "files"}
            onClick={() => setView("files")}
          >
            {clinical ? "Memoria gráfica y documentos" : "Archivo y cotejo"}
          </button>
          {clinical && (
            <button
              aria-pressed={view === "coordination"}
              onClick={() => setView("coordination")}
            >
              Otros servicios
            </button>
          )}
        </nav>
      )}
      <section className="panel">
        {view === "interview" && (
          <Interview episode={episode} onChanged={reload} />
        )}
        {view === "notes" && clinical && (
          <>
            <ReviewAttendance episode={episode} onChanged={reload} />
            <Notes episode={episode} self={self} onChanged={reload} />
          </>
        )}
        {view === "files" && (
          <>
            <AttachmentList
              episode={episode}
              files={episode.files}
              self={self}
              onChanged={reload}
            />
            {clinical && (
              <HistoricalContinuity episode={episode} onChanged={reload} />
            )}
            {mayUpload && <UploadForm episode={episode} onChanged={reload} />}
          </>
        )}
        {view === "coordination" && (
          <OtherServices
            path={episodePath(episode.id) + "coordination/"}
            zone={episode.timezone}
          />
        )}
      </section>
    </>
  );
}

export default function ClinicalWorkspace() {
  const [board, setBoard] = useState<Board>();
  const [episode, setEpisode] = useState<EpisodeDetails>();
  const [current, setCurrent] = useState("");
  const [session, setSession] = useState<Session>();
  const [error, setError] = useState("");
  const [opening, setOpening] = useState(false);
  const [calendarSession, setCalendarSession] = useState("");
  const [key, setKey] = useState("");
  const [filter, setFilter] = useState("");

  const bootstrap = useCallback(async () => {
    setError("");
    try {
      const auth = await api<Session>("session/");
      setCsrf(auth.csrf);
      setSession(auth);
      if (auth.authenticated && auth.mfa_verified)
        setBoard(await api<Board>("clinical/episodes/"));
    } catch {
      setError("No se encontró acceso vigente al expediente clínico.");
    }
  }, []);

  useEffect(() => {
    const query = new URLSearchParams(window.location.search);
    setCurrent(query.get("episodio") || "");
    setCalendarSession(query.get("cita") || "");
    setKey(crypto.randomUUID());
    void bootstrap();
  }, [bootstrap]);

  const reload = useCallback(async () => {
    if (!current) return;
    setEpisode(await api<EpisodeDetails>(episodePath(current)));
  }, [current]);

  useEffect(() => {
    if (!current || !board) return;
    let live = true;
    setEpisode(undefined);
    setError("");
    api<EpisodeDetails>(episodePath(current))
      .then((value) => {
        if (live) setEpisode(value);
      })
      .catch(() => {
        if (live)
          setError("El expediente no está disponible para esta asignación.");
      });
    return () => {
      live = false;
    };
  }, [current, board]);

  function choose(id: string) {
    setError("");
    setCalendarSession("");
    setCurrent(id);
    window.history.replaceState(
      null,
      "",
      id ? `/expediente?episodio=${encodeURIComponent(id)}` : "/expediente",
    );
  }

  async function open() {
    setOpening(true);
    setError("");
    try {
      const item = await api<ClinicalEpisode>("clinical/episodes/", "POST", {
        session: calendarSession,
        request_key: key,
      });
      setBoard(await api<Board>("clinical/episodes/"));
      choose(item.id);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setOpening(false);
    }
  }

  if ((!session?.authenticated && !session?.mfa_required) || !session?.username)
    return (
      <main className="clinical-workspace">
        <h1>Expediente clínico</h1>
        <p>
          {session ? (
            <Link href="/personal">
              Iniciar sesión para consultar el expediente
            </Link>
          ) : (
            error || "Comprobando acceso…"
          )}
        </p>
      </main>
    );
  if (!session.mfa_verified)
    return <MFA session={session} onComplete={() => void bootstrap()} />;

  return (
    <main className="clinical-workspace">
      <div className="clinical-actions">
        <Link href="/personal?espacio=personal">Espacio de trabajo</Link>
        {current && (
          <button onClick={() => choose("")}>Volver a expedientes</button>
        )}
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {!board && !error && <p role="status">Cargando expedientes asignados…</p>}
      {board && current && episode && (
        <ClinicalCase
          key={episode.id}
          episode={episode}
          self={board.user}
          reload={reload}
        />
      )}
      {board && !current && (
        <>
          <header className="clinical-header">
            <h1>Expediente clínico</h1>
            <p>Fisioterapia y Readaptación Deportiva</p>
          </header>
          {calendarSession && (
            <section className="panel">
              <h2>Primera valoración desde agenda</h2>
              <p>
                La identidad se vinculará a la cita atendida antes de continuar
                la entrevista.
              </p>
              <button disabled={opening} onClick={() => void open()}>
                Abrir primera valoración
              </button>
            </section>
          )}
          {!calendarSession && <ReadyAppointments />}
          <section className="panel">
            <h2>Expedientes disponibles</h2>
            <label>
              Filtrar por paciente, servicio o folio
              <input
                value={filter}
                onChange={(event) => setFilter(event.target.value)}
              />
            </label>
            {!board.results.length && (
              <p>Sin expedientes disponibles en su asignación.</p>
            )}
            <ul className="clinical-timeline">
              {board.results
                .filter((item) =>
                  `${item.name} ${item.service} ${item.folio}`
                    .toLocaleLowerCase("es")
                    .includes(filter.toLocaleLowerCase("es")),
                )
                .map((item) => (
                  <li key={item.id}>
                    <button onClick={() => choose(item.id)}>{item.name}</button>{" "}
                    · {item.service} ·{" "}
                    {clinicalStatus[item.status] || item.status}
                  </li>
                ))}
            </ul>
          </section>
          {!!board.archive_policies.length && (
            <ArchiveOpening
              policies={board.archive_policies}
              onOpened={(id) => {
                choose(id);
                void bootstrap();
              }}
            />
          )}
          {(!!board.archive_policies.length ||
            board.results.some((item) => item.role === "reviewer")) && (
            <ArchiveManifest onOpened={choose} />
          )}
        </>
      )}
    </main>
  );
}
