"use client";

// My Tasks for one day, on Home. Today unless another date is picked; each
// task names its lead, which opens the lead (DEC-055, DEC-057).

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type Page } from "@/lib/api";
import type { Row } from "@/lib/meta";
import { Panel } from "./ui";

type Task = Row & { due_time: string; task_type: string; description: string; done: boolean; lead: number; lead_display: string };

const today = () => {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
};

export function TaskBoard() {
  const [day, setDay] = useState(today);
  const [tasks, setTasks] = useState<Task[] | null>(null);

  useEffect(() => {
    api<Page<Task>>(`tasks?due_date=${day}&ordering=due_time&page_size=100`).then((page) => setTasks(page.results)).catch(() => setTasks([]));
  }, [day]);

  async function flip(task: Task) {
    const saved = await api<Task>(`tasks/${task.id}`, { method: "PATCH", body: { done: !task.done } });
    setTasks((current) => current?.map((item) => (item.id === task.id ? saved : item)) ?? null);
  }

  return (
    <Panel title="My tasks">
      <div className="mb-3 flex items-center gap-2">
        <label htmlFor="task-day" className="text-sm">Day</label>
        <input id="task-day" type="date" value={day} onChange={(event) => setDay(event.target.value || today())}
          className="min-h-10 rounded-md border border-line bg-surface px-2 text-sm" />
        {day !== today() && (
          <button type="button" onClick={() => setDay(today())} className="min-h-10 rounded-md px-2 text-sm text-brand hover:underline">Today</button>
        )}
      </div>
      {tasks === null && <p className="text-sm text-muted" role="status">Loading…</p>}
      {tasks?.length === 0 && <p className="text-sm text-muted">No tasks on this day.</p>}
      <ul className="divide-y divide-line">
        {tasks?.map((task) => (
          <li key={task.id} className="flex items-start gap-3 py-2 text-sm">
            <input type="checkbox" checked={task.done} onChange={() => flip(task)} aria-label={`Done: ${task.task_type} ${task.due_time.slice(0, 5)}`}
              className="mt-0.5 size-5 accent-brand" />
            <div className={task.done ? "text-muted line-through" : ""}>
              <p>
                <span className="font-semibold">{task.due_time.slice(0, 5)}</span> {task.task_type} ·{" "}
                <Link href={`/leads/${task.lead}`} className="text-brand hover:underline">{task.lead_display}</Link>
              </p>
              <p className="text-muted">{task.description}</p>
            </div>
          </li>
        ))}
      </ul>
    </Panel>
  );
}
