import { downloadBlob } from './api.ts'

export type MasterFiles = { qrz: File; lotw: File } | null

// Kept literal: the release gate looks for these paths in the source.
const UPLOAD_PATHS = {
  preview: '/api/product/award-master/preview',
  export: '/api/product/award-master/export',
  audit: '/api/product/award-master/audit',
}
const SNAPSHOT_PATHS = {
  preview: '/api/product/award-master/snapshot/preview',
  export: '/api/product/award-master/snapshot/export',
  audit: '/api/product/award-master/snapshot/audit',
}

async function request(
  kind: keyof typeof UPLOAD_PATHS,
  files: MasterFiles,
): Promise<Response> {
  let body: FormData | undefined
  if (files) {
    body = new FormData()
    body.append('qrz', files.qrz)
    body.append('lotw', files.lotw)
  }
  const response = await fetch((files ? UPLOAD_PATHS : SNAPSHOT_PATHS)[kind], {
    method: 'POST',
    body,
  })
  if (response.ok) return response
  let detail = await response.text()
  try {
    detail = JSON.parse(detail)?.detail || detail
  } catch {
    // Not JSON: show the text as it came.
  }
  throw new Error(detail || 'Falha ao montar o Master')
}

export async function previewMaster(files: MasterFiles = null): Promise<any> {
  return (await request('preview', files)).json()
}

async function save(
  kind: 'export' | 'audit',
  files: MasterFiles,
  fallback: string,
): Promise<string> {
  const response = await request(kind, files)
  const disposition = response.headers.get('content-disposition') || ''
  const name = /filename="?([^";]+)"?/i.exec(disposition)?.[1] || fallback
  downloadBlob(name, await response.blob())
  return name
}

export const downloadMaster = (files: MasterFiles = null) =>
  save('export', files, 'PU2BRU-UltimateAAC-MASTER.adi')

export const downloadAudit = (files: MasterFiles = null) =>
  save('audit', files, 'PU2BRU-Award-Master-audit.csv')

// The Master first: when it is blocked, nothing is downloaded.
export async function downloadMasterAndAudit(
  files: MasterFiles = null,
): Promise<string> {
  const name = await downloadMaster(files)
  await downloadAudit(files)
  return name
}
