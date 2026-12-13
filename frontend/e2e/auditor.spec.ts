import { expect, test } from "./fixtures";

test("AST analysis produces a finding, remediation and downloadable report", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByLabel("Nome do arquivo", { exact: true })
    .fill("e2e_service.py");
  await page
    .getByLabel("Código-fonte", { exact: true })
    .fill("def inspect(value):\n    return eval(value)\n");
  await page.getByRole("button", { name: "Executar auditoria" }).click();
  await expect(
    page.getByText("Dynamic code execution", { exact: true }),
  ).toBeVisible();
  await page.getByText("Dynamic code execution", { exact: true }).click();
  await expect(page.getByText(/e2e_service.py:2/)).toBeVisible();
  await page
    .getByRole("button", { name: "Explicar plano de correção" })
    .click();
  await expect(page.getByText(/\[deterministic\].*allowlist/)).toBeVisible();
  const downloadPromise = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "Exportar relatório", exact: true })
    .click();
  expect((await downloadPromise).suggestedFilename()).toBe("audit-report.json");
  await expect(page.getByRole("alert")).toHaveCount(0);
});

test("unsafe input path is rejected rather than analyzed", async ({ page }) => {
  await page.goto("/");
  await page
    .getByLabel("Nome do arquivo", { exact: true })
    .fill("../outside.py");
  await page.getByRole("button", { name: "Executar auditoria" }).click();
  await expect(page.getByRole("alert")).toContainText("Unsafe path");
});
