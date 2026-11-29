"use client";
import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { api } from "../lib/api";
export type WorkspaceContext = {
  student: { id: number; school: number | null; school_name: string } | null;
  can_work: boolean;
};
export default function StudentAccessBoundary({
  children,
}: {
  children: React.ReactNode;
}) {
  const path = usePathname(),
    router = useRouter();
  const [checked, setChecked] = useState(""),
    [error, setError] = useState(""),
    [attempt, setAttempt] = useState(0);
  const publicPage =
    path === "/" || path === "/portal" || path.startsWith("/portal/");
  useEffect(() => {
    let active = true;
    setError("");
    if (publicPage) {
      setChecked(path);
      return;
    }
    (async () => {
      const session = await api<{ authenticated: boolean }>("session/");
      if (!active) return;
      if (session.authenticated && path !== "/expediente") {
        const context = await api<WorkspaceContext>("academic/workspace/");
        if (!active) return;
        const report = path.startsWith("/academico/informes/");
        const staffChoice =
          path === "/personal" &&
          new URLSearchParams(window.location.search).get("espacio") ===
            "personal";
        if (
          context.student &&
          ((!context.can_work && path !== "/alumno" && !report) ||
            (path === "/personal" && !staffChoice))
        ) {
          const tab =
            path === "/seguridad"
              ? "cuenta"
              : path === "/academico"
                ? "practicas"
                : path === "/academico/evaluaciones"
                  ? "evaluaciones"
                  : "inicio";
          router.replace("/alumno?seccion=" + tab);
          return;
        }
        if (!context.student || context.can_work) {
          const work = await api<{ modules: { id: string; href: string }[] }>(
            "staff/workspace/?context=1",
          );
          if (!active) return;
          const allowed =
            path === "/personal" ||
            path === "/alumno" ||
            work.modules.some(({ id, href }) => {
              const base = href.split("?")[0];
              return (
                path === base ||
                (base !== "/personal" && path.startsWith(base + "/")) ||
                (id === "agenda" && path === "/solicitudes-servicio")
              );
            }) ||
            (context.student && report);
          if (!allowed) {
            router.replace("/personal?seccion=pendientes&espacio=personal");
            return;
          }
        }
      }
      if (active) setChecked(path);
    })().catch(() => {
      if (active) setError("No pudimos comprobar tu acceso. Intenta de nuevo.");
    });
    return () => {
      active = false;
    };
  }, [path, publicPage, router, attempt]);
  if (publicPage) return <>{children}</>;
  if (checked !== path)
    return (
      <main>
        <p role={error ? "alert" : "status"}>
          {error || "Comprobando tu espacio…"}
        </p>
        {error && (
          <button onClick={() => setAttempt((x) => x + 1)}>Reintentar</button>
        )}
      </main>
    );
  return <>{children}</>;
}
