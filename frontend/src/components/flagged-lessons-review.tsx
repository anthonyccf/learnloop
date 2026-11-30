"use client";
import { useEffect, useState } from "react";
import { api, LearningMaterial, Reference } from "@/lib/backend";
import { SourceLink } from "./related-slides";
import { LearningDialog } from "./learning-dialog";
import { LessonContents } from "./study-materials";
import { useWorkspace } from "./workspace-provider";

type FlaggedLesson = {
  conceptId: string; title: string; code: string; message: string; reviewNotes: string[]; references?: Reference[];
  draft: { lesson: LearningMaterial["lesson"]; questions: { difficulty: string; prompt: string; choices: { id: string; text: string }[]; correctChoiceId?: string | null; referenceAnswer?: string | null; explanation?: string | null }[] } | null;
  canApprove: boolean; approvalBlocker: string | null;
};

export function FlaggedLessonsReview({ documentId, filename, onClose, runId, conceptId }: { documentId: string; filename: string; onClose: () => void; runId?: string; conceptId?: string }) {
  const { refresh } = useWorkspace();
  const [lessons, setLessons] = useState<FlaggedLesson[] | null>(null);
  const [selectedId, setSelectedId] = useState(conceptId || "");
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [reviewRunId, setReviewRunId] = useState(runId || "");
  const [continuationId, setContinuationId] = useState("");
  const [pendingRunId, setPendingRunId] = useState("");

  const fetchLessons = async () => {
    if (!reviewRunId) return api<{ lessons: FlaggedLesson[] }>(`documents/${documentId}/flagged-lessons`);
    const result = await api<{ documents: { documentId: string; lessons: FlaggedLesson[] }[] }>(`agent-activity/runs/${reviewRunId}/flagged-lessons`);
    return { lessons: result.documents.find(document => document.documentId === documentId)?.lessons || [] };
  };
  function show(data: { lessons: FlaggedLesson[] }) {
    setLessons(data.lessons);
    setSelectedId(current => data.lessons.some(lesson => lesson.conceptId === current) ? current : data.lessons[0]?.conceptId || "");
  }
  useEffect(() => {
    let active = true;
    const path = reviewRunId ? `agent-activity/runs/${reviewRunId}/flagged-lessons` : `documents/${documentId}/flagged-lessons`;
    api<{ lessons?: FlaggedLesson[]; documents?: { documentId: string; lessons: FlaggedLesson[] }[] }>(path).then(data => {
      if (active) show({ lessons: reviewRunId ? data.documents?.find(document => document.documentId === documentId)?.lessons || [] : data.lessons || [] });
    }, e => { if (active) setError((e as Error).message); });
    return () => { active = false; };
  }, [documentId, reviewRunId]);

  useEffect(() => {
    if (!pendingRunId) return;
    let active = true;
    let timer: number | undefined;
    const poll = async () => {
      try {
        const run = await api<{ status: string; summary: string }>(`agent-activity/runs/${pendingRunId}`);
        if (!active) return;
        if (run.status === "queued" || run.status === "running") {
          setError("");
          setMessage(run.summary || "The Expert is preparing the updated lesson.");
          timer = window.setTimeout(poll, 3000);
          return;
        }
        if (run.status === "completed" || run.status === "needs_review") {
          const path = reviewRunId ? `agent-activity/runs/${pendingRunId}/flagged-lessons` : `documents/${documentId}/flagged-lessons`;
          const data = await api<{ lessons?: FlaggedLesson[]; documents?: { documentId: string; lessons: FlaggedLesson[] }[] }>(path);
          if (!active) return;
          const updated = reviewRunId ? data.documents?.find(document => document.documentId === documentId)?.lessons || [] : data.lessons || [];
          show({ lessons: updated });
          if (reviewRunId) setReviewRunId(pendingRunId);
          setMessage(run.status === "completed" ? "Preparation completed. The updated materials have been published." : updated.length ? "Regeneration finished. Review the updated draft and feedback below." : run.summary);
          setError("");
          void refresh();
        } else {
          setMessage("");
          setError(`Preparation ${run.status.replaceAll("_", " ")}: ${run.summary} Open the new activity for details.`);
        }
        setPendingRunId("");
      } catch (cause) {
        if (!active) return;
        setError(`Could not check preparation status: ${(cause as Error).message}. Retrying…`);
        timer = window.setTimeout(poll, 5000);
      }
    };
    void poll();
    return () => { active = false; if (timer !== undefined) window.clearTimeout(timer); };
  }, [pendingRunId, documentId, reviewRunId, refresh]);

  const selected = lessons?.find(lesson => lesson.conceptId === selectedId);
  async function act(action: "approve" | "regenerate") {
    if (!selected) return;
    setBusy(true); setError(""); setMessage("");
    try {
      const path = reviewRunId ? `agent-activity/runs/${reviewRunId}/flagged-lessons/${documentId}/${encodeURIComponent(selected.conceptId)}/${action}` : `documents/${documentId}/flagged-lessons/${encodeURIComponent(selected.conceptId)}/${action}`;
      const result = await api<{ remaining?: number; runId?: string }>(path, action === "regenerate" ? { notes } : {});
      setMessage(action === "regenerate"
        ? `The Expert is regenerating "${selected.title}" with your notes. Check the activity log for the result.`
        : result.runId ? `Approved "${selected.title}". All flagged lessons are resolved; preparation is continuing.` : `Approved "${selected.title}". ${result.remaining} flagged ${result.remaining === 1 ? "lesson remains" : "lessons remain"}.`);
      if (result.runId) { setContinuationId(result.runId); setPendingRunId(result.runId); }
      setNotes("");
      if (result.runId) {
        await refresh();
      } else {
        const [data] = await Promise.all([fetchLessons(), refresh()]);
        show(data);
      }
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }

  return <LearningDialog wide title={`Review flagged lessons · ${filename}`} onClose={onClose}>
    <div className="flagged-review">
      {message && <p className="materials-message" role="status">{pendingRunId && <span className="expert-spinner" aria-hidden="true" style={{ display: "inline-block", marginRight: 8 }} />}{message} {continuationId && <a href={`/agents?run=${encodeURIComponent(continuationId)}`}>View new activity →</a>}</p>}
      {error && <p className="live-error" role="alert">{error} {continuationId && <a href={`/agents?run=${encodeURIComponent(continuationId)}`}>View new activity →</a>}</p>}
      {pendingRunId && <p className="flagged-review-hint">The draft shown below is the previous version until preparation finishes.</p>}
      {!lessons ? <p role="status">Loading flagged lessons…</p> : !lessons.length ? <p>No lessons are waiting for manual review.</p> : <div className="flagged-review-layout">
        <ul className="flagged-review-list" aria-label="Flagged lessons">{lessons.map(lesson => <li key={lesson.conceptId}>
          <button type="button" aria-current={lesson.conceptId === selectedId} onClick={() => { setSelectedId(lesson.conceptId); setNotes(""); setError(""); }}>
            <strong>{lesson.title}</strong><span>{lesson.draft ? "Draft saved" : "No draft"} · {lesson.code.replaceAll("_", " ")}</span>
          </button>
        </li>)}</ul>
        {selected && <section className="flagged-review-detail" aria-label={selected.title}>
          <h3>{selected.title}</h3>
          <div className="flagged-review-feedback"><h4>Why the Expert flagged it</h4><ul>{selected.reviewNotes.map((note, i) => <li key={i}>{note}</li>)}</ul></div>
          {selected.draft ? <>
            <h4>Rejected draft: {selected.draft.lesson.title}</h4>
            <div className="flagged-review-draft"><LessonContents material={{ lesson: selected.draft.lesson }} /></div>
            <SourceLink references={selected.references || []} context="lesson" />
            <h4>Draft questions ({selected.draft.questions.length})</h4>
            <ol className="flagged-review-questions">{selected.draft.questions.map((question, i) => <li key={i}><p><span className="flagged-review-level">{question.difficulty}</span> {question.prompt}</p><ul>{question.choices.map(choice => <li key={choice.id}>{choice.id.toUpperCase()}. {choice.text}{choice.id === question.correctChoiceId && <strong className="flagged-review-correct"> · Correct answer</strong>}</li>)}</ul><p><strong>Reference answer:</strong> {question.referenceAnswer || "Not available in this draft."}</p>{question.explanation && <p><strong>Explanation:</strong> {question.explanation}</p>}{!question.correctChoiceId && <p className="flagged-review-hint">Correct choice is not available in this draft.</p>}</li>)}</ol>
            <p className="flagged-review-hint">Approving accepts the lesson and its questions without the failed automatic check.</p>
          </> : <p className="flagged-review-hint">No draft was saved for this lesson (it was flagged before drafts were kept). Regenerate it with notes to produce a reviewable draft.</p>}
          <label htmlFor="flagged-review-notes">Notes for the Expert</label>
          <textarea id="flagged-review-notes" rows={3} maxLength={2000} value={notes} onChange={e => setNotes(e.target.value)} placeholder="e.g. Add the harmonic-mean formula and a short numeric example." />
          <div className="flagged-review-actions">
            <button type="button" className="button secondary" disabled={busy || Boolean(pendingRunId) || Boolean(reviewRunId && continuationId && reviewRunId !== continuationId)} onClick={() => act("regenerate")}>{busy ? "Working…" : "Regenerate with notes"}</button>
            <button type="button" className="button dark" disabled={busy || Boolean(pendingRunId) || Boolean(reviewRunId && continuationId && reviewRunId !== continuationId) || !selected.canApprove} title={selected.approvalBlocker || undefined} onClick={() => act("approve")}>Approve draft</button>
          </div>
          {!selected.canApprove && selected.draft && <p className="flagged-review-hint">{selected.approvalBlocker}</p>}
        </section>}
      </div>}
    </div>
  </LearningDialog>;
}
