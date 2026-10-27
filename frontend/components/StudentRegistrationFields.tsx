"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import StudentAccountPicker from "./StudentAccountPicker";
export default function StudentRegistrationFields({
  accounts,
  school,
  disabled,
}: {
  accounts: { id: number; name: string }[];
  school: string;
  disabled: boolean;
}) {
  const [user, setUser] = useState<number | null>(null),
    [contact, setContact] = useState<{
      email: string;
      mobile: string;
      version: string;
      can_manage: boolean;
      restriction: string;
    }>(),
    [error, setError] = useState("");
  useEffect(() => {
    let live = true;
    setContact(undefined);
    setError("");
    if (user && school)
      api<{
        email: string;
        mobile: string;
        version: string;
        can_manage: boolean;
        restriction: string;
      }>(`schools/${school}/accounts/${user}/`)
        .then((v) => {
          if (live) setContact(v);
        })
        .catch(() => {
          if (live)
            setError(
              "No fue posible consultar la cuenta. Vuelve a seleccionarla.",
            );
        });
    return () => {
      live = false;
    };
  }, [user, school]);
  return (
    <>
      <StudentAccountPicker
        accounts={accounts}
        disabled={disabled}
        onSelect={setUser}
      />
      {school && (
        <div key={`${user}:${contact?.version || ""}`}>
          {error && <p role="alert">{error}</p>}
          {contact && !contact.can_manage && (
            <p role="alert">{contact.restriction}</p>
          )}
          <input
            type="hidden"
            name="account_version"
            value={contact?.version || ""}
          />
          <label>
            Correo
            <input
              type="email"
              name="email"
              maxLength={254}
              required
              defaultValue={contact?.email || ""}
              readOnly={!contact?.can_manage || disabled}
            />
          </label>
          <label>
            Móvil
            <input
              type="tel"
              aria-label="Móvil"
              name="mobile"
              maxLength={40}
              required
              defaultValue={contact?.mobile || ""}
              readOnly={!contact?.can_manage || disabled}
            />
            <small>
              Diez dígitos mexicanos o número internacional con + y código de
              país.
            </small>
          </label>
        </div>
      )}
    </>
  );
}
