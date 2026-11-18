// The few building blocks every KNIT 360 screen uses, so buttons, fields
// and headings look and behave the same on each page.

import Link from "next/link";

const button =
  "inline-flex min-h-10 items-center justify-center gap-2 rounded-md px-4 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-60";
const variants = {
  primary: "bg-brand text-white hover:bg-brand-strong dark:text-gray-950",
  secondary: "border border-line bg-surface text-foreground hover:bg-background",
};

export function Button({
  variant = "primary",
  className = "",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: keyof typeof variants }) {
  return <button className={`${button} ${variants[variant]} ${className}`} {...props} />;
}

export function ButtonLink({
  variant = "primary",
  ...props
}: React.ComponentProps<typeof Link> & { variant?: keyof typeof variants }) {
  return <Link className={`${button} ${variants[variant]}`} {...props} />;
}

const input =
  "block w-full min-h-10 rounded-md border border-line bg-surface px-3 py-2 text-sm text-foreground placeholder:text-muted disabled:bg-background aria-invalid:border-danger";

type FieldProps = {
  label: string;
  name: string;
  help?: string;
  errors?: string[];
  multiline?: boolean;
} & React.InputHTMLAttributes<HTMLInputElement> &
  React.TextareaHTMLAttributes<HTMLTextAreaElement>;

export function Field({ label, name, help, errors, multiline, className = "", ...props }: FieldProps) {
  const describedBy = [help && `${name}-help`, errors?.length && `${name}-error`].filter(Boolean).join(" ");
  const shared = {
    id: name,
    name,
    "aria-invalid": errors?.length ? true : undefined,
    "aria-describedby": describedBy || undefined,
    className: input,
  };
  return (
    <div className={className}>
      <label htmlFor={name} className="mb-1 block text-sm font-medium">
        {label}
        {props.required && <span className="text-danger"> *</span>}
      </label>
      {multiline ? <textarea rows={3} {...shared} {...props} /> : <input {...shared} {...props} />}
      {help && (
        <p id={`${name}-help`} className="mt-1 text-xs text-muted">
          {help}
        </p>
      )}
      {errors?.map((error) => (
        <p key={error} id={`${name}-error`} className="mt-1 text-xs text-danger">
          {error}
        </p>
      ))}
    </div>
  );
}

export function PageHeader({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-xl font-semibold">{title}</h1>
      {children && <div className="flex gap-2">{children}</div>}
    </div>
  );
}

export function Panel({ title, children }: { title?: string; children: React.ReactNode }) {
  return (
    <section className="rounded-lg border border-line bg-surface p-5">
      {title && <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-muted">{title}</h2>}
      {children}
    </section>
  );
}

export function Notice({ tone = "danger", children }: { tone?: "danger" | "success"; children: React.ReactNode }) {
  const colour = tone === "danger" ? "border-danger text-danger" : "border-success text-success";
  return (
    <p role={tone === "danger" ? "alert" : "status"} className={`rounded-md border px-3 py-2 text-sm ${colour}`}>
      {children}
    </p>
  );
}
