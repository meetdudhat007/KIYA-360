import { Suspense } from "react";
import { Sprites } from "@/components/frappe/sprites";
import Shell from "./shell";

// The desk: Frappe's desk stylesheet and icon sprites, then the shell. The
// shell reads the signed-in person and the current path, both of which
// exist only at request time, so it streams in behind this boundary.
export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      {/* eslint-disable-next-line @next/next/no-css-tags -- Frappe's compiled stylesheets (DEC-066) */}
      <link rel="stylesheet" href="/assets/frappe/css/desk.bundle.css" precedence="frappe" />
      <Sprites />
      <Suspense fallback={null}>
        <Shell>{children}</Shell>
      </Suspense>
    </>
  );
}
