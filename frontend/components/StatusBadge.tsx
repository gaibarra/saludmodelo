import type { ReactNode } from "react";

export type StatusTone =
  | "green" | "amber" | "blue" | "orange" | "red" | "slate" | "gray" | "purple";

const appointmentTones = new Map<string, StatusTone>([
  ["confirmed", "green"], ["accepted", "green"], ["scheduled", "green"],
  ["pending", "amber"], ["proposed", "amber"], ["held", "amber"],
  ["attended", "blue"], ["completed", "blue"],
  ["information", "orange"], ["review", "orange"],
  ["absent", "red"],
  ["expired", "slate"],
  ["cancelled", "gray"], ["released", "gray"], ["withdrawn", "gray"], ["declined", "gray"],
  ["blocked", "purple"],
]);

const consultationTones = new Map<string, StatusTone>([
  ["open", "amber"], ["answered", "blue"], ["resolved", "green"],
]);

export const appointmentTone = (status: string) => appointmentTones.get(status) ?? "gray";
export const consultationTone = (state: string) => consultationTones.get(state) ?? "gray";

export default function StatusBadge({ tone, children }: { tone: StatusTone; children: ReactNode }) {
  return <span className={`status-badge status-tone-${tone}`}>{children}</span>;
}
