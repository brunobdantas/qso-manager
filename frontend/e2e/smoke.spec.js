import { expect, test } from '@playwright/test'

const AREAS = [
  'Visão geral',
  'Log',
  'Pendências',
  'Integridade',
  'QSL',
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
  await expect(page.getByText(/1\.1\.3/).first()).toBeVisible()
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
