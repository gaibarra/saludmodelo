"use client";
import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import Link from "next/link";
import { loadPortalSession } from "../lib/portal";
export default function PortalStaffLink() {
  const [patient, setPatient] = useState(true);
  const path = usePathname();
  useEffect(() => {
    let active = true;
    loadPortalSession()
      .then((s) => {
        if (active) setPatient(s.authenticated);
      })
      .catch(() => {});
    const update = (e: Event) =>
      setPatient(Boolean((e as CustomEvent<boolean>).detail));
    window.addEventListener("portal-session-changed", update);
    return () => {
      active = false;
      window.removeEventListener("portal-session-changed", update);
    };
  }, [path]);
  return patient ? null : (
    <Link href="/personal" className="portal-staff-entry">
      Acceso del personal
    </Link>
  );
}
