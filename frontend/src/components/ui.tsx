import { Link } from "@tanstack/react-router";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import type { Flag } from "../api";

type Variant = "primary" | "secondary" | "danger" | "ghost";

const VARIANTS: Record<Variant, string> = {
  primary: "bg-ink text-ivory border-ink hover:opacity-90",
  secondary: "bg-transparent text-ink border-ink hover:bg-hover",
  danger: "bg-transparent text-high border-high hover:bg-warn-bg",
  ghost: "bg-transparent text-ink border-transparent hover:bg-hover",
};

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button
      type="button"
      className={`inline-flex min-h-11 cursor-pointer items-center justify-center gap-2 rounded-full border px-5 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-50 ${VARIANTS[variant]} ${className}`}
      {...props}
    />
  );
}

export function Card({ className = "", children, ...rest }: { className?: string; children: ReactNode; "aria-label"?: string }) {
  return (
    <section className={`rounded-xl border border-line bg-surface ${className}`} {...rest}>
      {children}
    </section>
  );
}

export function Wordmark() {
  return (
    <Link to="/" className="font-serif text-[26px] leading-none font-medium text-ink no-underline">
      Vial
    </Link>
  );
}

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div className="flex flex-col gap-2">
        <h1 className="m-0 font-serif text-4xl leading-tight font-normal">{title}</h1>
        {subtitle && <p className="m-0 text-[15px] text-muted">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-3">{actions}</div>}
    </div>
  );
}

export function StatusFlag({ flag, hasRange = true }: { flag: Flag; hasRange?: boolean }) {
  if (!flag) return <span className="text-[13px] text-muted">{hasRange ? "In range" : "No range"}</span>;
  const high = flag === "H" || flag === "HH";
  const low = flag === "L" || flag === "LL";
  const critical = flag === "HH" || flag === "LL";
  const label = high ? "High" : low ? "Low" : "Abnormal";
  return (
    <span className={`text-[13px] font-semibold whitespace-nowrap ${low ? "text-low" : "text-high"}`}>
      {high ? "▲ " : low ? "▼ " : "● "}
      {critical ? `Critical ${label.toLowerCase()}` : label}
    </span>
  );
}

export function Stat({ value, label }: { value: ReactNode; label: string }) {
  return (
    <div className="flex min-w-36 flex-1 flex-col gap-1 rounded-xl border border-line bg-surface px-5 py-4">
      <span className="font-serif text-[32px] leading-tight">{value}</span>
      <span className="text-[13px] text-muted">{label}</span>
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Card className="flex flex-col items-start gap-3 p-8">
      <h2 className="m-0 font-serif text-2xl font-normal">{title}</h2>
      <div className="max-w-prose text-[15px] leading-relaxed text-muted">{children}</div>
    </Card>
  );
}

export function Spinner({ label = "Loading" }: { label?: string }) {
  return (
    <p role="status" className="text-sm text-muted">
      {label}…
    </p>
  );
}
