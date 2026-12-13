import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

const VERSION = readFileSync(
  new URL('../../VERSION', import.meta.url),
  'utf8',
).trim()

const AREAS = [
  'Painel',
  'Log',
  'Conciliação',
  'QSL e Awards',
  'Fontes',
  'Ferramentas',
]

test('every area opens without a runtime error on an empty install', async ({
  page,
}) => {
  const errors = []
  page.on('pageerror', (error) => errors.push(error.message))

  await page.goto('/')
  const nav = page.locator('.u-sidebar nav')
  await expect(nav).toBeVisible()

  for (const area of AREAS) {
    const button = nav.getByRole('button', { name: area, exact: false })
    await button.first().click()
    await expect(button.first()).toHaveClass(/active/)
    await expect(page.locator('main, .u-main').first()).toBeVisible()
  }

  expect(errors).toEqual([])
})

test('the desktop UI reports the canonical version', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByText(VERSION, { exact: false }).first()).toBeVisible()
})

test('the theme toggle switches and remembers the theme', async ({ page }) => {
  await page.goto('/')
  const html = page.locator('html')
  await expect(html).not.toHaveAttribute('data-theme')
  const toggle = page.getByRole('button', { name: /Tema:/ })
  await toggle.click()
  await expect(html).toHaveAttribute('data-theme', 'dark')
  await toggle.click()
  await expect(html).toHaveAttribute('data-theme', 'light')
  await page.reload()
  await expect(html).toHaveAttribute('data-theme', 'light')
})

test('each area has its own URL and the back button works', async ({
  page,
}) => {
  await page.goto('/#/sources')
  const nav = page.locator('.u-sidebar nav')
  await expect(nav.getByRole('button', { name: 'Fontes' })).toHaveAttribute(
    'aria-current',
    'page',
  )
  await nav.getByRole('button', { name: 'Log' }).click()
  await expect(page).toHaveURL(/#\/log$/)
  await page.goBack()
  await expect(page).toHaveURL(/#\/sources$/)
  await expect(nav.getByRole('button', { name: 'Fontes' })).toHaveAttribute(
    'aria-current',
    'page',
  )
})

test('Conciliação joins the queue and the Integridade tools', async ({
  page,
}) => {
  const errors = []
  page.on('pageerror', (error) => errors.push(error.message))
  await page.goto('/#/inbox')
  const nav = page.locator('.u-sidebar nav')
  const reconcile = nav.getByRole('button', { name: /Conciliação/ })
  await expect(reconcile).toHaveAttribute('aria-current', 'page')
  await expect(page.getByText('Fila limpa')).toBeVisible()
  await page.getByRole('tab', { name: 'Integridade' }).click()
  await expect(page).toHaveURL(/#\/integrity$/)
  await expect(reconcile).toHaveAttribute('aria-current', 'page')
  await expect(page.getByRole('tab', { name: 'Integridade' })).toHaveAttribute(
    'aria-selected',
    'true',
  )
  await page.goBack()
  await expect(page).toHaveURL(/#\/inbox$/)
  expect(errors).toEqual([])
})

test('Ctrl+K opens the command palette and jumps to an area', async ({
  page,
}) => {
  await page.goto('/')
  await expect(page.locator('.u-sidebar nav')).toBeVisible()
  await page.keyboard.press('Control+k')
  const input = page.getByRole('combobox')
  await expect(input).toBeFocused()
  await input.fill('fontes')
  await input.press('Enter')
  await expect(page).toHaveURL(/#\/sources$/)
  await expect(page.getByRole('dialog')).toHaveCount(0)
})

test('the status bar syncs and reports the result in a toast', async ({
  page,
}) => {
  await page.goto('/')
  const bar = page.locator('footer[aria-label="Status das fontes"]')
  await expect(bar).toBeVisible()
  await bar.getByRole('button', { name: 'Atualizar todas as fontes' }).click()
  await expect(page.locator('.u-toast').first()).toBeVisible()
})

test('the log streams large imports into a virtualized table', async ({
  page,
}) => {
  // Runs last: it adds a local ADIF source to the temporary data directory.
  const records = Array.from({ length: 450 }, (_, i) => {
    const call = `PY${i}TST`
    const day = String((i % 27) + 1).padStart(2, '0')
    const time = `${String(i % 24).padStart(2, '0')}${String(i % 60).padStart(2, '0')}00`
    return `<CALL:${call.length}>${call}<QSO_DATE:8>202611${day}<TIME_ON:6>${time}<BAND:3>20M<MODE:3>FT8<EOR>`
  })
  const content = '<ADIF_VER:5>3.1.0<EOH>\n' + records.join('\n')
  await page.request.put('/api/product/sources/HRD/scope', {
    data: { scope: 'ACTIVE' },
  })
  const imported = await page.request.put('/api/product/sources/HRD/adif', {
    data: { content, filename: 'e2e.adi' },
  })
  expect(imported.ok()).toBe(true)

  const pages = new Set()
  page.on('request', (r) => {
    const m = r.url().match(/\/api\/product\/log\?.*page=(\d+)/)
    if (m) pages.add(m[1])
  })
  await page.goto('/#/log')
  await expect(page.getByText(/450 QSO\(s\) consolidados/)).toBeVisible()
  const table = page.locator('.u-logx-table')
  const rendered = await table.locator('tbody tr:not([aria-hidden])').count()
  expect(rendered).toBeGreaterThan(5)
  expect(rendered).toBeLessThan(120)
  for (let i = 0; i < 6 && !pages.has('2'); i++) {
    await table.evaluate((el) => (el.scrollTop = el.scrollHeight))
    await page.waitForTimeout(400)
  }
  expect(pages.has('2')).toBe(true)
})
