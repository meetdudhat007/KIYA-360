"use client";

// A record's activity: its status moves and comments, oldest first, with a
// box to add a comment and, optionally, what kind of contact it records.

import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { Button, Panel } from "./ui";

type Entry = { kind: "comment" | "status"; at: string; by: string; type: string; text: string };

const when = (at: string) =>
  new Date(at).toLocaleString("en-IN", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });

export function Activity({ recordType, recordId, refresh }: { recordType: string; recordId: string; refresh: number }) {
  const [entries, setEntries] = useState<Entry[] | null>(null);
  const [text, setText] = useState("");
  const [type, setType] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(
    () => api<Entry[]>(`activity?record_type=${recordType}&record_id=${recordId}`).then(setEntries).catch(() => setEntries([])),
    [recordType, recordId],
  );
  useEffect(() => {
    load();
  }, [load, refresh]);

  async function add() {
    if (!text.trim()) return;
    setError("");
    try {
      await api("activity", { method: "POST", body: { record_type: recordType, record_id: Number(recordId), comment_type: type, text } });
      setText("");
      setType("");
      load();
    } catch (failure) {
      setError(failure instanceof ApiError ? failure.message : "Could not add the comment.");
    }
  }

  return (
    <Panel title="Activity">
      <ol className="mb-4 space-y-3">
        {entries?.length === 0 && <li className="text-sm text-muted">Nothing yet.</li>}
        {entries?.map((entry, index) => (
          <li key={index} className="border-l-2 border-line pl-3 text-sm">
            <p className="text-xs text-muted">
              {entry.by} · {when(entry.at)}
              {entry.kind === "status" && " · status"}
            </p>
            {entry.type && <p className="font-semibold">{entry.type}</p>}
            <p className="whitespace-pre-line">{entry.text}</p>
          </li>
        ))}
      </ol>
      <div className="space-y-2">
        <label htmlFor="comment-text" className="block text-sm font-medium">Add a comment</label>
        <div className="flex flex-wrap gap-2">
          <label htmlFor="comment-type" className="sr-only">Type</label>
          <select id="comment-type" value={type} onChange={(event) => setType(event.target.value)}
            className="min-h-10 rounded-md border border-line bg-surface px-2 text-sm">
            <option value="">No type</option>
            {["Call", "Meeting", "Email", "Other"].map((option) => <option key={option}>{option}</option>)}
          </select>
          <textarea id="comment-text" rows={2} value={text} onChange={(event) => setText(event.target.value)}
            placeholder="What happened? e.g. after the call, what was agreed"
            className="min-h-10 flex-1 rounded-md border border-line bg-surface px-3 py-2 text-sm" />
          <Button type="button" onClick={add} disabled={!text.trim()}>Add</Button>
        </div>
        {error && <p className="text-xs text-danger" role="alert">{error}</p>}
      </div>
    </Panel>
  );
}
