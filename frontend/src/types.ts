export type Sample = Record<string, number>;

export interface RunSummary {
  id: number;
  experiment: string;
  started_at: number;
  finished_at: number | null;
  status: "running" | "completed" | "failed";
}

export interface RunDetail extends RunSummary {
  params: Record<string, unknown>;
  instruments: Record<string, Record<string, unknown>>;
  samples: Sample[];
}

export interface InstrumentSnapshot {
  name: string;
  idn: string;
  [k: string]: unknown;
}
