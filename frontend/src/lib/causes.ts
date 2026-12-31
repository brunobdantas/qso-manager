import { providerName } from './format.ts'

// Texts for the causes the backend groups the review queue by
// (backend/app/services/review_queue.py).
export function causeTitle(cause: string): string {
  if (cause.startsWith('location:'))
    return `Grid ou estado diferente só no ${providerName(cause.slice(9))}`
  return (
    {
      presence: 'QSOs que faltam ou sobram',
      grid_invalid: 'Grid inválido no QRZ',
      rst: 'RST diferente',
      duplicate: 'Duplicados prováveis',
      location: 'Grid ou estado diferente em mais de um logbook',
      mixed: 'Mais de um motivo',
    }[cause] || cause
  )
}

export function causeHint(cause: string): string {
  if (cause.startsWith('location:'))
    return `Só o ${providerName(cause.slice(9))} discorda do QRZ. Confira alguns; se o QRZ estiver certo, uma decisão resolve o grupo.`
  return (
    {
      presence:
        'O QSO existe em um logbook e não em outro. Pode faltar enviar, ou ser um registro que você já apagou.',
      grid_invalid:
        'O grid gravado no QRZ não existe. O melhor é corrigir no próprio QRZ.',
      rst: 'Os logbooks têm RST diferentes para o mesmo QSO. Não muda nenhum award.',
      duplicate:
        'Há mais de um registro para o mesmo contato. Confira antes de excluir.',
      location: 'Mais de um logbook discorda do QRZ. Vale conferir um a um.',
      mixed: 'O mesmo QSO tem problemas diferentes. Vale olhar um a um.',
    }[cause] || ''
  )
}

export const FIELD_LABELS: Record<string, string> = {
  CALL: 'Indicativo',
  QSO_DATE: 'Data',
  TIME_ON: 'Hora UTC',
  BAND: 'Banda',
  MODE: 'Modo',
  FREQ: 'Frequência',
  GRIDSQUARE: 'Grid',
  RST_SENT: 'RST enviado',
  RST_RCVD: 'RST recebido',
  STATE: 'Estado',
  CNTY: 'Condado',
  CQZ: 'Zona CQ',
  ITUZ: 'Zona ITU',
  IOTA: 'IOTA',
  COUNTRY: 'País',
  NAME: 'Nome',
  QTH: 'QTH',
  COMMENT: 'Comentário',
}

export const fieldLabel = (field: string): string =>
  FIELD_LABELS[field] || field
