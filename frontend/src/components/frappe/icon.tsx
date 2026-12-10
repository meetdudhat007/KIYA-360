// frappe.utils.icon: an <svg><use> into the Timeless ("icon-") or Espresso
// ("es-") sprite that Sprites puts on the page.
export function Icon({ name, size = "sm", className = "", style }: { name: string; size?: string; className?: string; style?: React.CSSProperties }) {
  const espresso = name.startsWith("es-");
  const kind = espresso ? (name.startsWith("es-solid") ? "es-icon es-solid" : "es-icon es-line") : "icon";
  return (
    <svg className={`${kind} ${className} icon-${size}`} style={style} aria-hidden="true">
      <use href={espresso ? `#${name}` : `#icon-${name}`} />
    </svg>
  );
}
