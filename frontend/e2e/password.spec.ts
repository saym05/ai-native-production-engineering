import { expect, test } from "@playwright/test";

// The API under test must send its mail to Mailpit and build links for this server:
// TURAQ_SMTP_HOST=127.0.0.1 TURAQ_SMTP_PORT=1025 TURAQ_SMTP_SECURITY=none
// TURAQ_PUBLIC_URL=http://localhost:4173
const mailpit = process.env.MAILPIT_URL ?? "http://127.0.0.1:8025";

test("a forgotten password is replaced through the mailed link", async ({ page, request }) => {
  const email = `forgot-${String(Date.now())}@example.com`;
  const registered = await request.post("/api/v1/auth/register", {
    data: {
      email,
      password: "the-old-password",
      display_name: "Forgetful",
      role: "renter",
    },
  });
  expect(registered.status()).toBe(201);

  await page.goto("/login");
  await page.getByRole("link", { name: "Forgot password?" }).click();
  // The login form can still be mounted after the URL changes. Both forms have an Email field.
  const sendLink = page.getByRole("button", { name: "Send the link" });
  await page.locator("form").filter({ has: sendLink }).getByLabel("Email").fill(email);
  await sendLink.click();
  await expect(page.getByRole("status")).toContainText("If an account exists");

  let link = "";
  await expect
    .poll(async () => {
      const found = await request.get(`${mailpit}/api/v1/search`, {
        params: { query: `to:${email}` },
      });
      const { messages } = (await found.json()) as {
        messages: { ID: string }[];
      };
      if (messages[0] === undefined) return "";
      const mail = await request.get(`${mailpit}/api/v1/message/${messages[0].ID}`);
      const { Text } = (await mail.json()) as { Text: string };
      link = /https?:\/\/\S+\/reset-password#token=[\w-]+/.exec(Text)?.[0] ?? "";
      return link;
    })
    .toContain("/reset-password#token=");

  await page.goto(link);
  await expect(page).toHaveURL(/\/reset-password$/);
  await page.getByLabel("New password (at least 10 characters)").fill("the-new-password");
  await page.getByLabel("Repeat the new password").fill("the-new-password");
  await page.getByRole("button", { name: "Save password" }).click();
  await expect(page.getByRole("status")).toContainText("Password changed");

  await page.getByRole("status").locator("xpath=following::a[1]").click();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill("the-new-password");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("navigation").getByText("Log in")).toHaveCount(0);

  // The link is spent: a second use is refused.
  await page.goto(link);
  await page.getByLabel("New password (at least 10 characters)").fill("another-password");
  await page.getByLabel("Repeat the new password").fill("another-password");
  await page.getByRole("button", { name: "Save password" }).click();
  await expect(page.getByRole("alert")).toContainText("invalid or has expired");
});
