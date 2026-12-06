/** CNT-02 (#357): kurs glossariysi ma'lumotlari va tezkor qidiruv xaritasi. */
import { api } from "./api";

export interface GlossaryTerm {
  slug: string;
  term: string;
  definition: string;
  example: string;
  topics: string[];
}

export interface GlossaryResponse {
  terms: GlossaryTerm[];
}

export function buildGlossaryMap(terms: GlossaryTerm[]): Map<string, GlossaryTerm> {
  const map = new Map<string, GlossaryTerm>();
  for (const item of terms) {
    map.set(item.slug.trim().toLowerCase(), item);
    map.set(item.term.trim().toLowerCase(), item);
  }
  return map;
}

export async function fetchGlossary(query?: string): Promise<GlossaryTerm[] | null> {
  const q = query?.trim();
  const url = q ? `/api/course/glossary?q=${encodeURIComponent(q)}` : "/api/course/glossary";
  const result = await api<GlossaryResponse>(url);
  if (!result.ok || !Array.isArray(result.data?.terms)) return null;
  return result.data.terms;
}
