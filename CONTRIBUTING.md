# Contributing

PU2BRU QSO Manager prioritizes data integrity over convenience. Changes that write to remote logbooks must be fail-closed, reviewable and covered by tests.

## Development environment

Requirements:
- Python 3.12+
- Node.js 22+
- Windows is required only for installer verification.

On Windows:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
test.bat
```

For the desktop UI:

```powershell
cd frontend
npm ci
npm run lint
npm run format:check
npm run typecheck
npm run api:check  # requer PYTHON com backend/requirements.txt
npm test
npm run build
npm run test:e2e   # sobe o backend local com dados vazios; requer Python com backend/requirements.txt
```

O código do desktop fica em `frontend/src`: `lib/` para API e utilitários, `components/` para componentes reutilizáveis e `pages/` para cada área da navegação. Código novo do frontend vai em TypeScript (`.ts`/`.tsx`, com `strict`); os tipos de domínio ficam em `src/types/domain.ts`. Ao mudar uma rota ou parâmetro do backend, rode `npm run api:types` e faça commit de `src/api/` (o CI confere). Use `PYTHON` para apontar o interpretador do backend e `PLAYWRIGHT_CHROME_CHANNEL=chrome` para usar um Chrome já instalado.

For the backend:

```powershell
cd backend
pip install ruff==0.17.7
ruff check .
pytest
```

O esquema do banco SQLite é versionado com Alembic em `backend/app/db/migrations` e atualizado automaticamente na inicialização (`app/db/migrate.py`). Ao mudar um modelo, crie uma nova revisão em `versions/` (nunca edite uma já publicada) e cubra-a em `tests/test_migrations.py`. Use `app.core.clock.utc_now()` em vez de `datetime.utcnow()`.

## Pull requests

A pull request should:
- explain the user-visible behavior;
- include regression tests for bug fixes;
- preserve the conservative ADIF matching rules;
- avoid embedding credentials or user logs;
- update `CHANGELOG.md` for production-facing changes;
- pass all GitHub Actions checks.

## Remote-write rules

Any new remote mutation must document:
1. the provider-supported operation;
2. the stable record identity used;
3. preconditions checked immediately before writing;
4. fields allowed to change;
5. protected fields verified after writing;
6. backup/rollback strategy;
7. ambiguity behavior.

A remote write must never be inferred from a low-confidence match.

## Versioning

Production releases use semantic versioning. The canonical release number is recorded in `VERSION` and enforced by `scripts/verify_production.py`.
