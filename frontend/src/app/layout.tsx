import type { Metadata } from "next";
import { SessionProvider } from "@/lib/session";
import "./globals.css";

// The look is Frappe's own (DEC-066): its compiled stylesheets, icons and
// fonts are copied under public/assets/frappe with its MIT licence, and each
// screen renders the same markup the Frappe build did. Each route group
// links the stylesheet its Frappe page used: desk for the app, website and
// login for the sign-in page.
export const metadata: Metadata = {
  title: "KNIT 360",
  description: "CRM and ERP for the furnace business",
  icons: { icon: "/assets/knit360_core/images/knit360-logo.svg" },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" data-theme-mode="light" data-theme="light" dir="ltr">
      <body>
        <SessionProvider>{children}</SessionProvider>
      </body>
    </html>
  );
}
