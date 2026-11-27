// Kiểu dữ liệu khớp apps/backend/app/schemas. Khi API ổn định: `npm run gen:api` sinh schema.d.ts.

export type Feature = "profile" | "bert";
export type DatasetName = "politifact" | "gossipcop";

export interface Health {
  status: "ok" | "degraded";
  version: string;
  models_loaded: string[];
  synthetic: boolean;
  auth_required: boolean;
  problems: string[];
  notes: string[];
}

export interface Me {
  username: string;
  role: "admin" | "user";
  auth_required: boolean;
}

export interface DatasetInfo {
  name: DatasetName;
  n_graphs: number;
  labels: string[];
}

export interface GraphSummary {
  gid: number;
  news_id: string | null;
  title: string | null;
  label: string | null;
  n_nodes: number;
  depth: number;
  span_h: number | null;
  growth: number[];
}

export interface GraphPage {
  dataset: DatasetName;
  total: number;
  page: number;
  size: number;
  timeline_h: (number | null)[];
  items: GraphSummary[];
}

export interface TreeNode {
  id: number;
  depth: number;
  t_rel_h: number | null;
}

export interface GraphDetail extends GraphSummary {
  dataset: DatasetName;
  nodes: TreeNode[];
  edges: [number, number][];
}

export interface TimelinePoint {
  cutoff_h: number | null;
  n_nodes_used: number;
  prob_fake: number | null;
}

export interface Timeline {
  dataset: DatasetName;
  gid: number;
  feature: Feature;
  model_ready: boolean;
  n_nodes_total: number;
  points: TimelinePoint[];
}

export interface TableInfo {
  name: string;
  group: "experiment" | "reliability" | "summary" | "meta";
  n_rows: number;
}

export interface TableData extends TableInfo {
  columns: string[];
  rows: string[][];
}

export interface FigureInfo {
  name: string;
  url: string;
}

export interface AdminStatus {
  artifacts_dir: string;
  loaded_at: number;
  synthetic: boolean;
  datasets: Record<string, number>;
  tables: string[];
  figures: number;
  model_card: boolean;
  models_loaded: string[];
  problems: string[];
  notes: string[];
}

// ---------- Sandbox (/api/sim/*): mạng xã hội MÔ PHỎNG Hải Lam ----------

export type SimLang = "vi" | "en";
export type AccountKind = "bot" | "outlet" | "influencer" | "ordinary" | "factchecker";
export type Scenario =
  | "bot_burst"
  | "influencer_organic"
  | "ordinary_slow"
  | "outlet"
  | "bot_amplified_real"
  | "influencer_real";

export interface Account {
  user_id: string;
  handle: string | null;
  display_name: string | null;
  kind: AccountKind | "unknown";
  verified: boolean;
}

export interface Correction {
  after_h: number;
  account: Account | null;
}

export interface FeedItem {
  news_id: string;
  pair_id: string;
  lang: SimLang;
  title: string;
  body: string | null;
  created_at: string | null;
  source: Account;
  n_shares: number;
  running: boolean;
  correction: Correction | null;
  simulated: boolean;
}

export interface FeedPage {
  total: number;
  items: FeedItem[];
}

export interface Reshare {
  account: Account;
  parent_user_id: string | null;
  t_h: number;
}

export interface NewsDetail extends FeedItem {
  reshares: Reshare[];
}

export interface AdminNews extends FeedItem {
  label: string;
  scenario: Scenario | null;
  difficulty: "easy" | "hard" | null;
  run_id: string | null;
  correction_after_h: number | null;
  elapsed_h: number | null;
  n_nodes: number;
  depth: number;
  prob_fake: number | null;
}

export interface Overview {
  n_news: number;
  n_running: number;
  n_high_risk: number;
  threshold: number;
  model: string | null;
  can_score: boolean;
  items: AdminNews[];
}

export interface CascadeNode extends TreeNode {
  user_id: string;
  display_name: string | null;
  kind: AccountKind | "unknown";
  parent: number | null;
}

export interface Cascade {
  news_id: string;
  title: string;
  lang: SimLang;
  label: string;
  scenario: Scenario | null;
  correction_after_h: number | null;
  elapsed_h: number | null;
  running: boolean;
  cutoff_h: number | null;
  n_nodes_total: number;
  nodes: CascadeNode[];
  edges: [number, number][];
}

export interface SimTimeline {
  news_id: string;
  model: string | null;
  model_ready: boolean;
  elapsed_h: number | null;
  n_nodes_total: number;
  points: TimelinePoint[];
}

export interface Topic {
  pair_id: string;
  topic: string | null;
  title_vi: string | null;
  title_en: string | null;
}

export interface RunRequest {
  scenario: Scenario;
  n_bots: number | null;
  seed: number | null;
  sec_per_sim_hour: number;
  pair_id: string | null;
}

export interface RunResponse {
  run_id: string;
  news_ids: string[];
}
