import assert from "node:assert/strict";
import test from "node:test";
import { prepareUploadedBatch } from "../src/lib/backend";

test("a retried upload starts one fresh hierarchy with only newly saved files", async (t) => {
  const files = ["first.txt", "existing.txt", "last.txt"].map(name => new File([name], name));
  const saved: string[] = [];
  const runs: unknown[] = [];
  let fail = true;
  t.mock.method(globalThis, "fetch", async (path: string, options: RequestInit) => {
    if (path.endsWith("/documents")) {
      const form = options.body as FormData;
      assert.equal(form.get("defer_processing"), "true");
      const name = (form.get("file") as File).name;
      saved.push(name);
      return Response.json({ documentId: name, duplicate: name === "existing.txt" });
    }
    assert.equal(path, "/api/backend/courses/course/hierarchy-runs");
    if (fail) {
      fail = false;
      return Response.json({ detail: "Try again" }, { status: 503 });
    }
    runs.push(JSON.parse(options.body as string));
    return Response.json({ runId: "run" });
  });
  const receipts = new Map();
  await assert.rejects(prepareUploadedBatch("course", files, receipts), /Try again/);
  assert.equal(await prepareUploadedBatch("course", files, receipts), 2);
  assert.equal(await prepareUploadedBatch("course", [files[1]], new Map()), 0);
  assert.deepEqual(saved, ["first.txt", "existing.txt", "last.txt", "existing.txt"]);
  assert.deepEqual(runs, [{ documentIds: ["first.txt", "last.txt"], parentRunId: null }]);
});
