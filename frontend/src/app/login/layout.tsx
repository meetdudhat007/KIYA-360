import { Sprites } from "@/components/frappe/sprites";

export default function LoginLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      {/* eslint-disable-next-line @next/next/no-css-tags -- Frappe's compiled stylesheets (DEC-066) */}
      <link rel="stylesheet" href="/assets/frappe/css/website.bundle.css" precedence="frappe" />
      {/* eslint-disable-next-line @next/next/no-css-tags -- as above */}
      <link rel="stylesheet" href="/assets/frappe/css/login.bundle.css" precedence="frappe-page" />
      <Sprites />
      {children}
    </>
  );
}
