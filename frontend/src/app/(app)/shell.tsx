"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Bell } from "@/components/bell";
import { SearchBox } from "@/components/search-box";
import { NAV } from "@/lib/resources";
import { useSession } from "@/lib/session";

export default function Shell({ children }: { children: React.ReactNode }) {
  const { user, loading, signOut } = useSession();
  const router = useRouter();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!loading && !user) router.replace(`/login?next=${encodeURIComponent(pathname)}`);
  }, [loading, user, pathname, router]);

  if (!user) {
    return <p className="m-auto text-muted" role="status">Loading…</p>;
  }

  const active = (href: string) => (href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`));

  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <header className="flex items-center justify-between border-b border-line bg-surface px-4 py-2 md:hidden">
        <span className="flex items-center gap-2 font-semibold">
          <Image src="/knit360-logo.svg" alt="" width={24} height={24} /> KNIT 360
        </span>
        <span className="flex items-center gap-1">
        <Bell />
        <button
          type="button"
          className="min-h-11 min-w-11 rounded-md border border-line"
          aria-expanded={open}
          aria-controls="main-nav"
          onClick={() => setOpen(!open)}
        >
          Menu
        </button>
        </span>
      </header>

      <nav
        id="main-nav"
        aria-label="Main"
        className={`${open ? "block" : "hidden"} border-b border-line bg-surface md:block md:w-56 md:shrink-0 md:border-r md:border-b-0`}
      >
        <div className="hidden items-center gap-2 px-5 py-4 font-semibold md:flex">
          <Image src="/knit360-logo.svg" alt="" width={28} height={28} /> KNIT 360
        </div>
        <div className="space-y-4 p-3">
          {[{ title: "", items: [{ route: "", label: "Home" }] }, ...NAV].map((group) => (
            <div key={group.title || "home"}>
              {group.title && <p className="px-3 pb-1 text-xs font-semibold uppercase tracking-wide text-muted">{group.title}</p>}
              <ul className="space-y-0.5">
                {group.items.map((item) => (
                  <li key={item.route}>
                    <Link
                      href={`/${item.route}`}
                      onClick={() => setOpen(false)}
                      aria-current={active(`/${item.route}`) ? "page" : undefined}
                      className="flex min-h-10 items-center rounded-md px-3 text-sm hover:bg-background aria-[current=page]:bg-brand/10 aria-[current=page]:font-medium aria-[current=page]:text-brand"
                    >
                      {item.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
        <div className="border-t border-line p-3 text-sm">
          <p className="truncate px-3 font-medium">{user.full_name}</p>
          <button
            type="button"
            className="mt-1 flex min-h-10 w-full items-center rounded-md px-3 text-left text-muted hover:bg-background"
            onClick={async () => {
              await signOut();
              router.replace("/login");
            }}
          >
            Sign out
          </button>
        </div>
      </nav>

      <main className="flex-1 px-4 py-6 md:px-8">
        <div className="mb-4 flex items-center gap-2">
          <SearchBox />
          <span className="ml-auto hidden md:block">
            <Bell />
          </span>
        </div>
        {children}
      </main>
    </div>
  );
}
