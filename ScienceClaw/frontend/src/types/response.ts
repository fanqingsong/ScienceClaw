import { AgentSSEEvent } from "./event";

export enum SessionStatus {
    PENDING = "pending",
    RUNNING = "running",
    WAITING = "waiting",
    COMPLETED = "completed"
}

export interface CreateSessionResponse {
    session_id: string;
}

export interface GetSessionResponse {
    session_id: string;
    title: string | null;
    status: SessionStatus;
    events: AgentSSEEvent[];
    is_shared: boolean;
    share_token?: string | null;
    share_expires_at?: number | null;
    mode: string;
    model_config_id: string | null;
}

export interface ListSessionItem {
    session_id: string;
    title: string | null;
    latest_message: string | null;
    latest_message_at: number | null;
    status: SessionStatus;
    unread_message_count: number;
    is_shared: boolean;
    mode: string;
    pinned?: boolean;
    source?: string | null;
}

export interface ListSessionResponse {
    sessions: ListSessionItem[];
}

export interface ConsoleRecord {
    ps1: string;
    command: string;
    output: string;
  }
  
  export interface ShellViewResponse {
    output: string;
    session_id: string;
    console: ConsoleRecord[];
  }

export interface FileViewResponse {
    content: string;
    file: string;
}

export interface SignedUrlResponse {
    signed_url: string;
    expires_in: number;
}

export interface ShareSessionResponse {
    session_id: string;
    is_shared: boolean;
    share_token?: string | null;
    share_expires_at?: number | null;
}

export interface SharedSessionResponse {
    session_id: string;
    title: string | null;
    status: SessionStatus;
    events: AgentSSEEvent[];
    is_shared: boolean;
}

export interface SkillItem {
    name: string;
    files: string[];
}

export interface ExternalSkillItem {
    name: string;
    description: string;
    files: string[];
    blocked: boolean;
    builtin?: boolean;
}

export interface HubSkillItem {
    name: string;
    skill_id: string;
    source: string;
    installs: number;
    id: string;
    url: string;
    github: boolean;
    installed: boolean;
    installable: boolean;
}

export interface HubSkillSearchResponse {
    query: string;
    results: HubSkillItem[];
}

export interface HubSkillPreview {
    name: string;
    skill_id: string;
    source: string;
    description: string;
    skill_md: string;
    github_url: string;
}

export interface ExternalToolItem {
    name: string;
    description: string;
    file: string;
    blocked: boolean;
}
  