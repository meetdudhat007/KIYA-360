import { Suspense } from "react";
import Shell from "./shell";

// The shell reads the signed-in person and the current path, both of which
// exist only at request time, so it streams in behind this boundary.
export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense fallback={<p className="m-auto text-muted" role="status">Loading…</p>}>
      <Shell>{children}</Shell>
    </Suspense>
  );
}
