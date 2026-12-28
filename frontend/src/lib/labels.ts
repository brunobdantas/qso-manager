// Plain Portuguese for the internal codes the API returns.

const SOURCE_KINDS: Record<string, string> = {
  remote_api: 'online',
  confirmation_api: 'confirmações online',
  hybrid_bootstrap_upload: 'envio online, leitura por ADIF',
  local_adif: 'arquivo ADIF',
}

const COVERAGES: Record<string, string> = {
  API_FULL_SYNC: 'log completo',
  FULL_EXPORT: 'log completo por ADIF',
  PARTIAL_EXPORT: 'log parcial',
  FILTERED_EXPORT: 'log filtrado',
}

export const sourceKindLabel = (kind?: string | null): string =>
  SOURCE_KINDS[kind || ''] || 'outra origem'

export const coverageLabel = (coverage?: string | null): string =>
  COVERAGES[coverage || ''] || 'cobertura desconhecida'
