import { test } from "node:test";
import assert from "node:assert/strict";
import { filterLearningMap } from "../src/lib/learning-map-filter";
import type { BrainGraph } from "../src/components/tutor-brain-memory";

const graph: BrainGraph = {
  concepts: [
    { id: "a", title: "A", targetDifficulty: "basic", materialIds: ["one", "two"] },
    { id: "b", title: "B", targetDifficulty: "basic", materialIds: ["two"] },
    { id: "c", title: "C", targetDifficulty: "basic", materialIds: ["three"] },
  ],
  topics: [
    { id: "root", title: "Root", summary: "", conceptIds: [] },
    { id: "child", title: "Child", summary: "", parentId: "root", conceptIds: ["a", "b"] },
    { id: "other", title: "Other", summary: "", conceptIds: ["c"] },
  ],
  prerequisites: [{ prerequisite: "a", dependent: "b" }],
  related: [{ first: "a", second: "c" }],
};

test("material filter keeps shared concepts, relevant ancestors and valid edges", () => {
  const one = filterLearningMap(graph, "one");
  assert.deepEqual(one.concepts.map(c => c.id), ["a"]);
  assert.deepEqual(one.topics?.map(t => t.id), ["root", "child"]);
  assert.deepEqual(one.topics?.[1].conceptIds, ["a"]);
  assert.deepEqual(one.prerequisites, []);
  assert.deepEqual(one.related, []);
  const two = filterLearningMap(graph, "two");
  assert.deepEqual(two.concepts.map(c => c.id), ["a", "b"]);
  assert.deepEqual(two.prerequisites, graph.prerequisites);
  assert.equal(filterLearningMap(graph, ""), graph);
});
