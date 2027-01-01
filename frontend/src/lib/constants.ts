export type NavId = 'overview' | 'log' | 'inbox' | 'qsl' | 'sources' | 'tools'

export const NAV: [NavId, string, string][] = [
  ['overview', 'Painel', '⌂'],
  ['log', 'Log', '◎'],
  ['inbox', 'Conciliação', '!'],
  ['qsl', 'QSL e Awards', '✓'],
  ['sources', 'Fontes', '◉'],
  ['tools', 'Ferramentas', '⌘'],
]

// [field, label, input type, help]
export type ProviderField = [string, string, string, string]

export const PROVIDER_FIELDS: Record<string, ProviderField[]> = {
  QRZ: [
    [
      'api_key',
      'QRZ Logbook API Key',
      'password',
      'Chave do logbook, não a senha da conta.',
    ],
  ],
  WRL: [
    [
      'api_key',
      'WRL Developer API Key',
      'password',
      'Integrations → Developer API.',
    ],
    [
      'logbook_id',
      'Logbook ID (opcional)',
      'text',
      'Deixe vazio para o logbook padrão.',
    ],
  ],
  CLUBLOG: [
    ['email', 'E-mail', 'email', 'Conta Club Log.'],
    [
      'app_password',
      'Application Password',
      'password',
      'Prefira uma Application Password.',
    ],
    ['callsign', 'Indicativo', 'text', 'Ex.: PU2BRU'],
    [
      'api_key',
      'API Key de escrita',
      'password',
      'Necessária para publicar/excluir.',
    ],
  ],
  EQSL: [
    ['username', 'Indicativo / Username', 'text', 'Ex.: PU2BRU'],
    ['password', 'Senha', 'password', 'Armazenada somente neste aparelho.'],
    [
      'qth_nickname',
      'QTH Nickname (opcional)',
      'text',
      'Use quando houver mais de um QTH.',
    ],
  ],
  LOTW: [
    [
      'login',
      'Username da conta LoTW',
      'text',
      'Use o username da conta LoTW. Normalmente é o indicativo, mas pode ser diferente.',
    ],
    [
      'password',
      'Senha LoTW',
      'password',
      'Use a senha da conta LoTW; não é a senha do certificado TQSL. Armazenada somente neste aparelho.',
    ],
  ],
  HRDLOG: [
    ['callsign', 'Indicativo', 'text', 'Ex.: PU2BRU'],
    [
      'upload_code',
      'Upload Code',
      'password',
      'Código de upload do HRDLog.net.',
    ],
  ],
}
