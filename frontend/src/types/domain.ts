// Shapes of the data the desktop UI reads from the local backend.
//
// Most product endpoints return free-form dictionaries (Dict[str, Any] in
// FastAPI), so the generated OpenAPI types (src/api/schema.d.ts) only describe
// paths and parameters for them. These hand-written types cover the fields the
// UI actually uses; keep them in step with backend/app/services.

export type ProviderId =
  'QRZ' | 'WRL' | 'CLUBLOG' | 'EQSL' | 'EQSL_INBOX' | 'LOTW' | 'HRDLOG' | 'HRD'

export type IssueKind = 'MISSING' | 'DIFFERENCE' | 'DUPLICATE'

export interface Snapshot {
  downloaded_at?: string | null
  records?: number
  [key: string]: unknown
}

export interface ProviderStatus {
  provider: ProviderId | string
  label?: string
  configured: boolean
  participates?: boolean
  read_state?: 'READY' | 'NOT_LOADED' | 'OUT_OF_SCOPE'
  write_state?: 'AVAILABLE' | 'NOT_CONFIGURED' | 'UNSUPPORTED'
  snapshot?: Snapshot
  capabilities?: Record<string, unknown>
}

export interface StatusResponse {
  providers: ProviderStatus[]
  [key: string]: unknown
}

export interface Issue {
  logical_id: string
  type: IssueKind
  types?: IssueKind[]
  severity?: 'HIGH' | 'REVIEW'
  call: string
  date: string
  time: string
  band: string
  mode: string
  message: string
  sources?: string[]
  missing_in?: string[]
  difference_fields?: string[]
}

export interface IssuesResponse {
  total: number
  counts: {
    missing?: number
    differences?: number
    duplicates?: number
    informational?: number
    kept?: number
    qsl?: number
  }
  groups?: {
    cause: string
    total: number
    providers: string[]
    calls: string[]
  }[]
  items: Issue[]
  truncated?: boolean
}

export interface LogRow {
  logical_id: string
  call: string
  date: string
  time: string
  band: string
  mode: string
  providers?: string[]
  missing_in?: string[]
  difference_fields?: string[]
  confirmed?: boolean
  duplicate?: boolean
  [key: string]: unknown
}

export interface LogPage {
  items: LogRow[]
  total: number
  page: number
  pages: number
}

export interface SourceRecord {
  record?: Record<string, unknown>
  [key: string]: unknown
}

export interface QsoDetail extends LogRow {
  source_records?: Record<string, SourceRecord>
}

export interface SyncJob {
  job_id: string
  status: 'running' | 'completed' | 'completed_with_errors' | 'failed' | string
  completed?: number
  total?: number
  providers?: Record<string, unknown>
}
