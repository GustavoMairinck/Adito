import { expect, test } from '@playwright/test'
import { installTauriMock } from './helpers/tauriMock'
test('Chat — abrir o SQL de uma mensagem lá em cima não rola até o fim', async ({ page }) => {
  await installTauriMock(page, { chatData: [{ grande_area: 'A', total: 1 }, { grande_area: 'B', total: 2 }] })
  await page.goto('/#/chat')
  const input = page.getByLabel('Pergunta sobre pesquisa e extensão')
  for (let i = 0; i < 4; i++) { await input.fill(`P ${i}`); await input.press('Enter'); await page.locator('.apexcharts-canvas').nth(i).waitFor() }
  await page.waitForTimeout(1200)
  const first = page.getByRole('button', { name: /SQL/ }).first()
  await first.scrollIntoViewIfNeeded()
  await page.waitForTimeout(600)
  const before = await first.boundingBox()
  await first.click()
  await page.waitForTimeout(900)
  const after = await first.boundingBox()
  expect(Math.abs(before!.y - after!.y)).toBeLessThan(5)
})
