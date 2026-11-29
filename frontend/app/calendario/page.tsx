"use client";
import dynamic from "next/dynamic";
const CalendarWorkspace = dynamic(
  () => import("../../components/CalendarWorkspace"),
  { ssr: false, loading: () => <p>Cargando calendario…</p> },
);
export default function Page() {
  return <CalendarWorkspace />;
}
