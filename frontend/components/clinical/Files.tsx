"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { api } from "../../lib/api";
import {
  Attachment,
  ArchiveEntry,
  clinicalStatus,
  EpisodeDetails,
  episodePath,
  Note,
} from "./types";

const blockBytes = 2_000_000;
const fileLimits = { photo: 20_000_000, video: 100_000_000, paper: 36_000_000 };
type UploadKind = keyof typeof fileLimits;
type Pending = {
  blob: Blob;
  metadata: Record<string, unknown>;
  filename: string;
  kind: UploadKind;
};
const statusText = (file: Attachment) =>
  clinicalStatus[file.status] || file.status;

export function UploadForm({
  episode,
  note,
  onChanged,
}: {
  episode: EpisodeDetails;
  note?: Note;
  onChanged: () => Promise<void>;
}) {
  const [managed, setManaged] = useState(false);
  const [media, setMedia] = useState<Blob>();
  const [preview, setPreview] = useState("");
  const [kind, setKind] = useState<UploadKind>(note ? "photo" : "paper");
  const [stream, setStream] = useState<MediaStream>();
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState(0);
  const [pending, setPending] = useState<Pending>();
  const [error, setError] = useState("");
  const [log, setLog] = useState("");
  const player = useRef<HTMLVideoElement>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const timer = useRef<number | null>(null);
  const base = episodePath(episode.id) + "files/";
  const stop = useCallback(() => {
    setStream((active) => {
      active?.getTracks().forEach((track) => track.stop());
      return undefined;
    });
  }, []);

  useEffect(() => {
    if (!note) return;
    let live = true;
    api(`clinical/devices/status/${episode.school}/`)
      .then(() => {
        if (live) setManaged(true);
      })
      .catch(() => {
        if (live) setManaged(false);
      });
    return () => {
      live = false;
    };
  }, [episode.school, note]);
  useEffect(() => {
    if (player.current && stream) player.current.srcObject = stream;
    return () => stream?.getTracks().forEach((track) => track.stop());
  }, [stream]);
  useEffect(() => {
    if (!media) {
      setPreview("");
      return;
    }
    const url = URL.createObjectURL(media);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [media]);
  useEffect(
    () => () => {
      if (timer.current) window.clearTimeout(timer.current);
      if (recorder.current?.state === "recording") {
        recorder.current.onstop = null;
        recorder.current.stop();
      }
    },
    [],
  );

  async function camera() {
    setError("");
    try {
      const input = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: { ideal: "environment" },
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
        audio: false,
      });
      setStream(input);
    } catch {
      setError("No se pudo abrir la cámara gestionada.");
    }
  }

  function photo() {
    const video = player.current;
    if (!video?.videoWidth) return;
    const image = document.createElement("canvas");
    image.width = video.videoWidth;
    image.height = video.videoHeight;
    image.getContext("2d")?.drawImage(video, 0, 0);
    image.toBlob(
      (blob) => {
        if (blob) setMedia(blob);
      },
      "image/jpeg",
      0.88,
    );
    stop();
  }

  function clip() {
    if (!stream || !window.MediaRecorder) {
      setError("El dispositivo no admite grabación en esta aplicación.");
      return;
    }
    const type = ["video/mp4", "video/webm;codecs=vp8", "video/webm"].find(
      (x) => MediaRecorder.isTypeSupported(x),
    );
    if (!type) {
      setError("El dispositivo no ofrece un formato de video compatible.");
      return;
    }
    const instance = new MediaRecorder(stream, {
      mimeType: type,
      videoBitsPerSecond: 2_000_000,
    });
    recorder.current = instance;
    const chunks: Blob[] = [];
    instance.ondataavailable = (event) => {
      if (event.data.size) chunks.push(event.data);
    };
    instance.onstop = () => {
      if (timer.current) window.clearTimeout(timer.current);
      setRecording(false);
      setMedia(new Blob(chunks, { type: instance.mimeType }));
      stop();
    };
    instance.start(1000);
    setRecording(true);
    timer.current = window.setTimeout(() => {
      if (instance.state === "recording") instance.stop();
    }, 89_000);
  }

  async function upload(payload: Pending) {
    setError("");
    setLog("");
    setBusy(true);
    setPending(payload);
    try {
      const item = await api<Attachment>(base, "POST", payload.metadata);
      if (item.status === "uploading") {
        let offset = item.received;
        while (offset < payload.blob.size) {
          const data = new FormData();
          data.set(
            "chunk",
            payload.blob.slice(offset, offset + blockBytes),
            "bloque",
          );
          const result = await api<{ received: number }>(
            `${base}${item.id}/chunks/${offset}/`,
            "PUT",
            data,
          );
          if (result.received <= offset)
            throw Error("El servidor no confirmó el avance de la carga.");
          offset = result.received;
          setProgress(Math.round((offset * 100) / payload.blob.size));
        }
        await api(`${base}${item.id}/finish/`, "POST", {});
      } else if (!["quarantine", "review", "approved"].includes(item.status)) {
        throw Error(
          "Esta carga ya no puede reanudarse. Inicie otra con el archivo original.",
        );
      }
      setMedia(undefined);
      setPending(undefined);
      setLog("Archivo recibido. Queda pendiente de inspección y cotejo.");
      await onChanged();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = new FormData(event.currentTarget);
    const selected = input.get("file");
    const blob =
      media ||
      (selected instanceof File && selected.size ? selected : undefined);
    if (!blob || blob.size > fileLimits[kind]) {
      setError("Seleccione un archivo compatible dentro del límite de tamaño.");
      return;
    }
    const filename =
      blob instanceof File
        ? blob.name
        : kind === "photo"
          ? "captura.jpg"
          : blob.type.includes("mp4")
            ? "captura.mp4"
            : "captura.webm";
    const legacy =
      kind === "paper"
        ? {
            legacy_folio: input.get("folio"),
            series: input.get("series"),
            location: input.get("location"),
            volume: input.get("volume"),
            expected_pages: Number(input.get("pages")),
            ...(input.get("first_care")
              ? { first_care: input.get("first_care") }
              : {}),
            ...(input.get("last_care")
              ? { last_care: input.get("last_care") }
              : {}),
            active_case: input.has("active"),
            batch: String(input.get("batch") || ""),
          }
        : undefined;
    void upload({
      blob,
      filename,
      kind,
      metadata: {
        request_key: crypto.randomUUID(),
        category: kind,
        name: filename,
        description: input.get("description"),
        size: blob.size,
        ...(note ? { note: note.id } : {}),
        ...(legacy ? { legacy } : {}),
      },
    });
  }

  if (note && !managed)
    return (
      <p>
        Para agregar fotos o videos, abra este expediente en un celular
        gestionado autorizado.
      </p>
    );
  if (
    note &&
    !episode.authorizations.some(
      (item) => item.purpose === "media" && item.decision === "accepted",
    )
  )
    return (
      <p>
        El expediente requiere autorización vigente para incorporar fotos o
        video clínico.
      </p>
    );

  return (
    <section aria-label={note ? "Memoria gráfica" : "Cargar legajo"}>
      <h3>
        {note
          ? "Agregar a la memoria gráfica"
          : "Cargar volumen del expediente en papel"}
      </h3>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {log && <p role="status">{log}</p>}
      <form onSubmit={submit} className="clinical-fields">
        <fieldset disabled={busy || !!pending}>
          <legend>
            {episode.name} ·{" "}
            {note ? "Atención seleccionada" : "Identidad cotejada"}
          </legend>
          {note && (
            <>
              <label>
                Tipo
                <select
                  value={kind}
                  onChange={(e) => {
                    setKind(e.target.value as UploadKind);
                    setMedia(undefined);
                    stop();
                  }}
                >
                  <option value="photo">Foto</option>
                  <option value="video">Video</option>
                </select>
              </label>
              {!stream && (
                <button type="button" onClick={camera}>
                  Abrir cámara
                </button>
              )}
              {stream && (
                <>
                  <video
                    ref={player}
                    autoPlay
                    muted
                    playsInline
                    className="clinical-media"
                    aria-label="Vista de la cámara"
                  />
                  <button
                    type="button"
                    onClick={
                      kind === "photo"
                        ? photo
                        : () => (recording ? recorder.current?.stop() : clip())
                    }
                  >
                    {kind === "photo"
                      ? "Tomar foto"
                      : recording
                        ? "Terminar grabación"
                        : "Grabar video"}
                  </button>
                  {!recording && (
                    <button type="button" onClick={stop}>
                      Cerrar cámara
                    </button>
                  )}
                </>
              )}
              {preview &&
                (kind === "photo" ? (
                  <img
                    src={preview}
                    alt="Foto capturada pendiente de incorporar"
                    className="clinical-media"
                  />
                ) : (
                  <video
                    src={preview}
                    controls
                    playsInline
                    className="clinical-media"
                    aria-label="Video pendiente de incorporar"
                  />
                ))}
              {media && (
                <button type="button" onClick={() => setMedia(undefined)}>
                  Descartar captura
                </button>
              )}
            </>
          )}
          {!media && (
            <label>
              {note ? "Archivo de la biblioteca gestionada" : "Archivo PDF"}
              <input
                name="file"
                type="file"
                required={!note}
                accept={
                  kind === "paper"
                    ? "application/pdf"
                    : kind === "photo"
                      ? "image/jpeg,image/png"
                      : "video/mp4,video/quicktime,video/webm"
                }
              />
            </label>
          )}
          {!note && (
            <div className="clinical-grid">
              <label>
                Folio original
                <input name="folio" required maxLength={120} />
              </label>
              <label>
                Serie de origen
                <input name="series" required maxLength={100} />
              </label>
              <label>
                Ubicación del papel
                <input name="location" required maxLength={200} />
              </label>
              <label>
                Lote de archivo (opcional)
                <input name="batch" maxLength={120} />
              </label>
              <label>
                Volumen
                <input name="volume" required maxLength={50} />
              </label>
              <label>
                Páginas inventariadas
                <input type="number" name="pages" min={1} max={1000} required />
              </label>
              <label>
                Primer acto (si consta)
                <input type="date" name="first_care" />
              </label>
              <label>
                Último acto (si consta)
                <input type="date" name="last_care" />
              </label>
              <label className="checkrow">
                <input type="checkbox" name="active" />
                Caso en tratamiento
              </label>
            </div>
          )}
          <label>
            Descripción breve
            <textarea name="description" required maxLength={500} rows={2} />
          </label>
          <button disabled={recording} type="submit">
            {note ? "Incorporar captura" : "Iniciar carga"}
          </button>
        </fieldset>
      </form>
      {(busy || pending) && (
        <p role="status">
          Carga {progress} % <progress value={progress} max={100} />
        </p>
      )}
      {pending && !busy && (
        <>
          <button onClick={() => void upload(pending)}>Reanudar carga</button>{" "}
          <button
            onClick={() => {
              setPending(undefined);
              setProgress(0);
            }}
          >
            Abandonar carga local
          </button>
        </>
      )}
    </section>
  );
}

export function AttachmentList({
  episode,
  files,
  self,
  onChanged,
}: {
  episode: EpisodeDetails;
  files: Attachment[];
  self: number;
  onChanged: () => Promise<void>;
}) {
  const [error, setError] = useState("");
  const [visibleId, setVisible] = useState("");
  const [reviewing, setReviewing] = useState("");
  const [busy, setBusy] = useState(false);
  const base = episodePath(episode.id) + "files/";
  async function resume(event: FormEvent<HTMLFormElement>, item: Attachment) {
    event.preventDefault();
    const file = new FormData(event.currentTarget).get("original");
    if (!(file instanceof File) || file.size !== item.size) {
      setError(
        "Seleccione el archivo original de la carga, con el mismo tamaño.",
      );
      return;
    }
    setBusy(true);
    setError("");
    try {
      // Compare every stored block before appending bytes from a reselected file.
      for (let offset = 0; offset < file.size; offset += blockBytes) {
        const part = new FormData();
        part.set("chunk", file.slice(offset, offset + blockBytes), "bloque");
        await api(`${base}${item.id}/chunks/${offset}/`, "PUT", part);
      }
      await api(`${base}${item.id}/finish/`, "POST", {});
      await onChanged();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function review(event: FormEvent<HTMLFormElement>, item: Attachment) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const f = new FormData(event.currentTarget);
    const action = f.get("action");
    let index: ArchiveEntry[] | undefined;
    try {
      if (item.category === "paper" && action === "approve") {
        index = String(f.get("index"))
          .trim()
          .split("\n")
          .map((line) => {
            const [first, last, kind, signature, block, author, date] = line
              .split(";")
              .map((x) => x.trim());
            return {
              first_page: Number(first),
              last_page: Number(last),
              kind,
              signature,
              block: block || "whole",
              original_author: author || "",
              ...(date ? { act_date: date } : {}),
            };
          });
      }
      await api(`${base}${item.id}/review/`, "POST", {
        action,
        message: f.get("message") || "",
        ...(index ? { index } : {}),
      });
      setReviewing("");
      await onChanged();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section aria-label="Archivos del expediente">
      <h3>
        {episode.source === "paper" ? "Volúmenes y cotejo" : "Memoria gráfica"}
      </h3>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {!files.length && <p>Sin archivos incorporados.</p>}
      {files.map((item) => {
        const show = ["review", "approved"].includes(item.status);
        const mayReview =
          (item.status === "review" &&
            (item.category === "paper"
              ? episode.role === "reviewer"
              : episode.role === "professional")) ||
          (item.category !== "paper" &&
            item.status === "approved" &&
            episode.role === "professional" &&
            episode.notes.some(
              (note) => note.id === item.note && note.status !== "signed",
            ));
        const canResume =
          item.status === "uploading" && item.uploader_id === self;
        const url = "/api/v1/" + base + item.id + "/content/";
        return (
          <article key={item.id} className="clinical-summary">
            <strong>{item.description}</strong> <span>{statusText(item)}</span>
            {item.review_message && <p>{item.review_message}</p>}
            {canResume && (
              <form
                className="clinical-fields"
                onSubmit={(event) => void resume(event, item)}
              >
                <label>
                  Seleccione el archivo original para reanudar
                  <input
                    name="original"
                    type="file"
                    required
                    accept={
                      item.category === "paper"
                        ? "application/pdf"
                        : item.category === "photo"
                          ? "image/jpeg,image/png"
                          : "video/mp4,video/quicktime,video/webm"
                    }
                  />
                </label>
                <button disabled={busy}>Verificar y reanudar carga</button>
              </form>
            )}
            {item.pages != null && (
              <p>
                {item.pages} páginas · Volumen {String(item.meta.volume || "")}
              </p>
            )}
            {show &&
              (item.category === "paper" ? (
                <a href={url}>Descargar PDF para cotejo</a>
              ) : (
                <button
                  onClick={() =>
                    setVisible(visibleId === item.id ? "" : item.id)
                  }
                >
                  {visibleId === item.id ? "Cerrar vista" : "Ver captura"}
                </button>
              ))}
            {visibleId === item.id &&
              show &&
              (item.category === "photo" ? (
                <img
                  src={url}
                  alt={item.description}
                  className="clinical-media"
                />
              ) : (
                <video
                  src={url}
                  controls
                  controlsList="nodownload"
                  playsInline
                  preload="metadata"
                  className="clinical-media"
                  aria-label={item.description}
                />
              ))}
            {mayReview && (
              <button
                onClick={() =>
                  setReviewing(reviewing === item.id ? "" : item.id)
                }
              >
                Cotejar adjunto
              </button>
            )}
            {reviewing === item.id && mayReview && (
              <form
                className="clinical-fields"
                onSubmit={(event) => void review(event, item)}
              >
                <label>
                  Resultado
                  <select name="action">
                    {item.status === "review" && (
                      <option value="approve">Aprobar</option>
                    )}
                    <option value="return">Devolver</option>
                  </select>
                </label>
                {item.category === "paper" && (
                  <label>
                    Índice completo
                    <small>
                      Una línea por documento o bloque. Ejemplo:
                      1;2;Valoración;visible;whole;Autor;2026-01-10. Firmas:
                      visible, absent, illegible, not_applicable. Bloques:
                      whole, upper, lower.
                    </small>
                    <textarea name="index" rows={4} />
                  </label>
                )}
                <label>
                  Motivo u observación
                  <textarea name="message" maxLength={500} rows={2} />
                </label>
                <button disabled={busy}>Guardar cotejo</button>
              </form>
            )}
          </article>
        );
      })}
      {files.some((item) => item.status === "quarantine") && (
        <button onClick={() => void onChanged()}>Actualizar inspección</button>
      )}
    </section>
  );
}
