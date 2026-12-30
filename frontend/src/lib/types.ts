// Mirrors the backend "views" (Pydantic schemas). Keep in sync with backend/app/views/*.py
export type Lang = "ur" | "ro" | "en";
export type Tri = { ur: string; ro: string; en: string };
export type Cell = { en: string; ur: string; ro: string; o?: string | null };
export type Line = {
  t: "head" | "kv" | "total" | "para" | "eq" | "th" | "row";
  en?: string; ur?: string; ro?: string; o?: string | null; vo?: string | null;
  ven?: string | null; vur?: string | null; vro?: string | null;
  cols?: Cell[] | null; flag?: boolean;
};
export type Explain = {
  doc_type: string; src?: string;   // src = language printed on the paper (default "en")
  title: Tri; lines: Line[]; summary: Tri[];
  todo: { label: Tri; text: Tri }; terms: { term: Tri; meaning: Tri }[]; caution: Tri | null;
};
export type DocOut = { id: number; doc_type: string; title: string; is_demo: boolean; created_at: string; result: Explain };
export type DocItem = Omit<DocOut, "result">;
export type User = { id: number; email: string; name: string; role: "user" | "admin"; is_active: boolean; monthly_quota: number; created_at: string };
export type Page<T> = { items: T[]; total: number; page: number; page_size: number };
export type Stats = {
  users_total: number; users_active: number; admins: number; documents_total: number; documents_7d: number;
  demo_documents: number; by_type: Record<string, number>; daily: { day: string; count: number }[];
};
export type AdminDoc = { id: number; user_email: string; doc_type: string; is_demo: boolean; created_at: string };
export type Audit = { id: number; actor_id: number | null; action: string; target: string; ip: string; created_at: string };
