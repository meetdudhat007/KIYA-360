"use client";

// The form footer (form/templates/form_footer.html, form/footer/*): the
// comment box, then the Activity timeline, newest first -- comments as
// cards, status moves and creation as dotted lines.

import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { userDatetime } from "@/lib/frappe";
import { useSession } from "@/lib/session";
import { Avatar, When } from "./desk";
import { Icon } from "./icon";

type Entry = { kind: "comment" | "status"; at: string; by: string; type: string; text: string; from?: string; to?: string; reason?: string };

export function Timeline({ recordType, recordId, refresh, created, typed = false }: {
  recordType: string;
  recordId: string;
  refresh: number;
  created?: { by: string; at: string };
  // Typed comments (Call, Meeting, Email, Other) as the KNIT lead had them.
  typed?: boolean;
}) {
  const { user } = useSession();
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

  const items = [...(entries ?? [])].reverse();

  return (
    <div className="form-footer">
      <div className="after-save">
        <div className="comment-box">
          <div className="comment-input-wrapper">
            <div className="comment-input-header flex align-center" style={{ gap: 8 }}>
              <span>Comments</span>
              {typed && (
                <div className="control-input flex align-center" style={{ width: 140 }}>
                  <select className="input-with-feedback form-control form-control-sm ellipsis" aria-label="Comment type" value={type} onChange={(event) => setType(event.target.value)}>
                    <option value="">Type</option>
                    {["Call", "Meeting", "Email", "Other"].map((option) => <option key={option}>{option}</option>)}
                  </select>
                  <div className="select-icon"><Icon name="select" size="sm" /></div>
                </div>
              )}
            </div>
            <div className="comment-input-container">
              <Avatar name={user?.full_name ?? ""} size="avatar-medium" />
              <div className="frappe-control col">
                <textarea className="form-control comment-input" aria-label="Add a comment" placeholder="Type a reply / comment" rows={3}
                  value={text} onChange={(event) => setText(event.target.value)} />
              </div>
            </div>
            <button type="button" className={`btn btn-comment btn-xs${text.trim() ? " btn-primary" : " btn-default"}`} style={{ marginLeft: 48 }} disabled={!text.trim()} onClick={add}>
              Comment
            </button>
            {error && <p className="help-box small text-danger" style={{ marginLeft: 48 }}>{error}</p>}
          </div>
        </div>
        <div className="timeline">
          <div className="new-timeline">
            <div className="timeline-item activity-title"><h4>Activity</h4></div>
            <div className="timeline-items">
              {items.map((entry, index) =>
                entry.kind === "comment" ? (
                  <div key={index} className="timeline-item" data-doctype="Comment" data-timestamp={entry.at}>
                    <div className="timeline-badge" title="Comment"><Icon name="es-line-chat-alt" size="sm" /></div>
                    <div className="timeline-content frappe-card">
                      <div className="timeline-message-box">
                        <span className="flex justify-between m-1 mb-3">
                          <span className="text-color flex">
                            <span>
                              <Avatar name={entry.by} size="avatar-medium" />
                              <span className="ml-2" style={{ fontSize: "var(--text-base)" }}>{entry.by}</span>
                              <span className="text-muted"> commented</span>
                              <span> · </span>
                              <span className="text-muted">{typed ? userDatetime(entry.at) : <When at={entry.at} />}</span>
                            </span>
                          </span>
                        </span>
                        <div className="content" style={{ whiteSpace: "pre-line" }}>
                          {entry.type && <div><b>{entry.type}</b></div>}
                          {entry.text}
                        </div>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div key={index} className="timeline-item" data-timestamp={entry.at}>
                    <div className="timeline-dot" />
                    <div className="timeline-content">
                      {entry.by} changed the value of Status from <strong>{entry.from}</strong> to <strong>{entry.to}</strong>
                      {entry.reason ? `: ${entry.reason}` : ""}
                      <span> · <When at={entry.at} /></span>
                    </div>
                  </div>
                ),
              )}
              {created && (
                <div className="timeline-item" data-timestamp={created.at}>
                  <div className="timeline-dot" />
                  <div className="timeline-content">
                    {created.by} created this
                    <span> · <When at={created.at} /></span>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
