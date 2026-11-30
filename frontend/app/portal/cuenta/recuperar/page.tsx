import type { Metadata } from "next";
import PasswordRecovery from "./PasswordRecovery";

export const metadata: Metadata = {
  title: "Recuperar contraseña | Salud Modelo",
  referrer: "no-referrer",
};
export const dynamic = "force-dynamic";

export default function RecoveryPage() {
  return <PasswordRecovery />;
}
