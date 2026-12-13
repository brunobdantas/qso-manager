// Regenerates src/api/openapi.json and src/api/schema.d.ts from the FastAPI
// app. Set PYTHON to the interpreter that has backend/requirements.txt.
// With --check, fails when the committed files differ (used in CI).
import { execFileSync } from 'node:child_process'

const python = process.env.PYTHON || 'python'
const run = (cmd, args) =>
  execFileSync(cmd, args, {
    stdio: 'inherit',
    shell: process.platform === 'win32',
  })

run(python, ['../backend/scripts/export_openapi.py', 'src/api/openapi.json'])
run('npx', [
  'openapi-typescript',
  'src/api/openapi.json',
  '-o',
  'src/api/schema.d.ts',
])
run('npx', ['prettier', '--write', 'src/api'])
if (process.argv.includes('--check')) {
  try {
    run('git', ['diff', '--exit-code', '--', 'src/api'])
  } catch {
    console.error(
      '\nAPI types are out of date: run `npm run api:types` and commit the result.',
    )
    process.exit(1)
  }
}
