export type SandboxPhase =
  | "provisioning"
  | "ready"
  | "stopped"
  | "destroying"
  | "destroyed"
  | "error";

export interface Sandbox {
  id: string;
  name: string;
  phase: SandboxPhase;
  message?: string;
  endpoints: Record<string, string>;
  created_at: string;
  updated_at: string;
  environment_version_id: string;
}

export interface SandboxEvent {
  id: string;
  event_type: string;
  message: string;
  created_at: string;
}

