import type { BrainGraph } from "../components/tutor-brain-memory";

/** Restrict the map to concepts associated with a published material. */
export function filterLearningMap(graph: BrainGraph, materialId: string): BrainGraph {
  if (!materialId) return graph;
  const concepts = graph.concepts.filter(concept => concept.materialIds?.includes(materialId));
  const ids = new Set(concepts.map(concept => concept.id));
  const topics = graph.topics || [];
  const byId = new Map(topics.map(topic => [topic.id, topic]));
  const keep = new Set<string>();
  for (const topic of topics) {
    if (!topic.conceptIds.some(id => ids.has(id))) continue;
    let current = topic;
    while (current && !keep.has(current.id)) {
      keep.add(current.id);
      const parent = current.parentId ? byId.get(current.parentId) : undefined;
      if (!parent) break;
      current = parent;
    }
  }
  return {
    concepts,
    topics: topics.filter(topic => keep.has(topic.id)).map(topic => ({ ...topic, conceptIds: topic.conceptIds.filter(id => ids.has(id)) })),
    prerequisites: graph.prerequisites.filter(edge => ids.has(edge.prerequisite) && ids.has(edge.dependent)),
    related: graph.related.filter(edge => ids.has(edge.first) && ids.has(edge.second)),
  };
}
