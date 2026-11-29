export type ClinicalField = string | number;
export type Identity = Record<string, ClinicalField>;
export type Intake = Record<string, ClinicalField | Record<string, string>>;
export type Measurement = {
  scale: string;
  version: string;
  unit: string;
  value: string;
  location: string;
};
export type NoteData = Record<string, ClinicalField | Measurement[]>;
export type Note = {
  id: string;
  kind: string;
  status: string;
  care_at: string;
  author: string;
  author_id: number;
  signer: string | null;
  signed_at: string | null;
  signed_digest: string;
  revision: number;
  data: NoteData;
  session: string | null;
  amendment_of: string | null;
  review_message: string;
};
export type ArchiveEntry = {
  kind: string;
  first_page: number;
  last_page: number;
  block: string;
  signature: string;
  original_author: string;
  act_date?: string;
};
export type Attachment = {
  id: string;
  category: string;
  format: string;
  name: string;
  description: string;
  status: string;
  note: string | null;
  received: number;
  size: number;
  pages: number | null;
  review_message: string;
  created_at: string;
  episode: string;
  uploader_id: number;
  meta: Record<string, ClinicalField | boolean | ArchiveEntry[]>;
  digest: string;
};
export type Authorization = {
  purpose: string;
  decision: string;
  signed_by: string;
  capacity: string;
  document_version: string;
  evidence: string;
  created_at: string;
};
export type ClinicalEpisode = {
  id: string;
  name: string;
  person: number;
  school: number;
  folio: string;
  source: string;
  status: string;
  revision: number;
  service: string;
  service_id: number;
  site: string;
  site_id: number;
  timezone: string;
  role: string;
  specialty: string;
  policy: string;
  enabled: boolean;
  initial_session: string | null;
  documents: Record<string, { version: string; text: string }>;
  rules: {
    socioeconomic_required: boolean;
    signature?: string;
    mobile_capture?: boolean;
    paper_import?: boolean;
  };
};
export type EpisodeDetails = ClinicalEpisode & {
  identity: Identity;
  identity_revision: number;
  intake: Intake;
  notes: Note[];
  files: Attachment[];
  authorizations: Authorization[];
  historical_files: Attachment[];
  attendance_review: boolean;
  historical_continuity: {
    document: string;
    page: number;
    assessment: string;
    precautions: string;
    plan: string;
    progress: string;
    scope: string;
    verified_at: string;
  }[];
  attendance: { id: string; status: string; starts: string }[];
};
export type Timeline = {
  services: {
    service: string;
    active: boolean;
    appointments: {
      site: string;
      starts: string;
      ends: string;
      status: string;
      timezone: string;
      id: string | null;
    }[];
  }[];
  busy: { starts: string; ends: string }[];
};
export const episodePath = (id: string) => `clinical/episodes/${id}/`;
export const dateLabel = (value: string, zone = "America/Merida") =>
  new Intl.DateTimeFormat("es-MX", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: zone,
  }).format(new Date(value));
export const noteLabels: Record<string, string> = {
  assessment: "Valoración inicial",
  evolution: "Evolución",
  reassessment: "Reevaluación",
  home_program: "Programa domiciliario",
  referral: "Referencia",
  closure: "Cierre",
  amendment: "Adenda",
};
export const clinicalStatus: Record<string, string> = {
  draft: "Borrador",
  active: "En atención",
  import: "Por cotejar",
  archived: "Histórico",
  discharged: "Alta",
  abandoned: "Abandono",
  administrative: "Baja administrativa",
  suspended: "Suspensión",
  declined: "Atención rechazada",
  referred: "Derivación",
  review: "En revisión",
  returned: "Devuelto",
  signed: "Firmado",
  approved: "Incorporado",
  uploading: "Carga incompleta",
  quarantine: "En inspección",
  rejected: "Rechazado",
  expired: "Carga vencida",
  confirmed: "Confirmada",
  attended: "Asistió",
  absent: "No asistió",
};
