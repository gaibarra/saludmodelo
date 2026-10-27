"use client";
import { useEffect, useId, useRef, useState } from "react";
const normalize = (value: string) =>
  value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLocaleLowerCase("es")
    .trim();
export default function StudentAccountPicker({
  accounts,
  disabled = false,
  onSelect,
}: {
  accounts: { id: number; name: string }[];
  disabled?: boolean;
  onSelect?: (id: number | null) => void;
}) {
  const id = useId();
  const input = useRef<HTMLInputElement>(null);
  const list = useRef<HTMLUListElement>(null);
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<number | null>(null);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const selectedAccount = accounts.find((a) => a.id === selected);
  const words = normalize(query).split(/\s+/).filter(Boolean);
  const sorted = [...accounts].sort(
    (a, b) =>
      a.name.localeCompare(b.name, "es", { sensitivity: "base" }) ||
      a.id - b.id,
  );
  const matches = selectedAccount
    ? sorted
    : sorted.filter((a) =>
        words.every((word) => normalize(a.name).includes(word)),
      );
  useEffect(() => {
    input.current?.setCustomValidity(
      selectedAccount ? "" : "Selecciona una cuenta de la lista.",
    );
  }, [selectedAccount, query]);
  useEffect(() => {
    if (open && active >= 0)
      list.current?.children[active]?.scrollIntoView({ block: "nearest" });
  }, [active, open]);
  function choose(index: number) {
    const account = matches[index];
    if (!account) return;
    setSelected(account.id);
    onSelect?.(account.id);
    setQuery(account.name);
    setOpen(false);
    setActive(-1);
    input.current?.setCustomValidity("");
  }
  return (
    <div style={{ position: "relative" }}>
      <label htmlFor={id}>Cuenta del alumno</label>
      <input
        ref={input}
        id={id}
        role="combobox"
        aria-autocomplete="list"
        aria-expanded={open}
        aria-controls={`${id}-list`}
        aria-activedescendant={
          open && active >= 0 && matches[active]
            ? `${id}-option-${matches[active].id}`
            : undefined
        }
        autoComplete="off"
        placeholder="Escribe apellidos o nombres"
        required
        disabled={disabled}
        value={query}
        onFocus={() => {
          setOpen(true);
          setActive(-1);
        }}
        onBlur={() => setOpen(false)}
        onChange={(e) => {
          setQuery(e.target.value);
          setSelected(null);
          onSelect?.(null);
          input.current?.setCustomValidity(
            "Selecciona una cuenta de la lista.",
          );
          setOpen(true);
          setActive(-1);
        }}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown" || e.key === "ArrowUp") {
            e.preventDefault();
            setOpen(true);
            setActive((previous) =>
              matches.length
                ? e.key === "ArrowDown"
                  ? Math.min(open ? previous + 1 : 0, matches.length - 1)
                  : Math.max(
                      open && previous >= 0 ? previous - 1 : matches.length - 1,
                      0,
                    )
                : -1,
            );
          } else if (e.key === "Enter" && open) {
            e.preventDefault();
            if (active >= 0) choose(active);
          } else if (e.key === "Escape") {
            e.preventDefault();
            setOpen(false);
            setActive(-1);
          } else if (e.key === "Tab") {
            setOpen(false);
          }
        }}
      />
      <input type="hidden" name="user" value={selectedAccount?.id || ""} />
      {open && (
        <div
          style={{
            position: "absolute",
            zIndex: 20,
            left: 0,
            right: 0,
            background: "white",
            border: "1px solid #8395a7",
            borderRadius: 6,
            boxShadow: "0 5px 14px #0002",
          }}
        >
          <ul
            ref={list}
            id={`${id}-list`}
            role="listbox"
            aria-label="Cuentas disponibles"
            style={{
              listStyle: "none",
              padding: 0,
              margin: 0,
              maxHeight: 260,
              overflowY: "auto",
            }}
          >
            {matches.map((account, index) => (
              <li
                id={`${id}-option-${account.id}`}
                role="option"
                aria-selected={selected === account.id}
                key={account.id}
                onMouseDown={(e) => e.preventDefault()}
                onMouseMove={() => setActive(index)}
                onClick={() => choose(index)}
                style={{
                  padding: "10px 12px",
                  cursor: "pointer",
                  background: index === active ? "#e4f1f2" : "white",
                  color: "#09264a",
                }}
              >
                {account.name}
              </li>
            ))}
          </ul>
          {matches.length === 0 && (
            <p role="status" style={{ padding: 12, margin: 0 }}>
              No se encontraron cuentas
            </p>
          )}
        </div>
      )}
    </div>
  );
}
