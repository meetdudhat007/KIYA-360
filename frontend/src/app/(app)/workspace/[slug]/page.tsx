"use client";

import { useParams } from "next/navigation";
import { useWorkspaces, slug as slugOf, WorkspacePage } from "@/components/frappe/workspace";

export default function Workspace() {
  const { slug } = useParams<{ slug: string }>();
  const pages = useWorkspaces();
  if (!pages) return null;
  const page = pages.find((entry) => slugOf(entry.label) === slug);
  return <WorkspacePage label={page?.label ?? slug} />;
}
