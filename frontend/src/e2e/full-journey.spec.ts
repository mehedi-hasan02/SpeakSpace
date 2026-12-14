import { expect, test } from "@playwright/test";

import { useLearnerAudioAsMicrophone } from "./fake-microphone";
import { LEARNER_LINES } from "./learner-audio";
import { LEARNER_WAV } from "./paths";

const PASSWORD = "speak-english-daily";
const LEARNER_AUDIO_SECONDS = 110;
const DATA_CHANNEL_ERROR = /data ?channel/i;

test("a learner registers, talks with TechTalk, reads the report and sees progress", async ({
  page,
  context,
}) => {
  await useLearnerAudioAsMicrophone(context, LEARNER_WAV);
  const dataChannelErrors: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error" && DATA_CHANNEL_ERROR.test(message.text())) {
      dataChannelErrors.push(message.text());
    }
  });

  await test.step("register", async () => {
    await page.goto("/register");
    await page.getByLabel("Full name").fill("Rahim Uddin");
    await page.getByLabel("Email").fill(`e2e-${Date.now()}@example.com`);
    await page.getByLabel("Password").fill(PASSWORD);
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page).toHaveURL(/\/dashboard$/);
  });

  await test.step("create TechTalk from a template", async () => {
    await page.getByRole("link", { name: "Communities" }).click();
    await page.getByRole("link", { name: "New community" }).click();
    await page.getByRole("button", { name: "Use TechTalk" }).click();
    await expect(page).toHaveURL(/\/communities\/[0-9a-f-]{36}$/);
    await expect(page.getByText("Senior Software Engineer").first()).toBeVisible();
    await expect(page.getByText("Product Manager").first()).toBeVisible();
  });

  await test.step("talk in the voice room", async () => {
    await page.getByRole("button", { name: "Start a session" }).click();
    await expect(page).toHaveURL(/\/sessions\/[0-9a-f-]{36}$/);
    await page.getByRole("button", { name: "Join and unmute" }).click();

    await expect(page.getByTestId("room-status")).toHaveText(/(Alex|Sarah) is speaking/, {
      timeout: 45_000,
    });
    await page.waitForTimeout(LEARNER_AUDIO_SECONDS * 1000);

    const learnerLines = page.getByText(/^You$/).filter({ visible: true });
    expect(await learnerLines.count()).toBeGreaterThanOrEqual(LEARNER_LINES.length - 1);
    await expect(page.getByText("backend developer", { exact: false }).first()).toBeVisible();
  });

  await test.step("end the session and read the report", async () => {
    await page.getByRole("button", { name: "End session" }).click();
    await page.getByRole("alertdialog").getByRole("button", { name: "End session" }).click();
    await expect(page).toHaveURL(/\/report$/);
    expect(dataChannelErrors).toEqual([]);

    const overall = page.getByTestId("overall-score");
    await expect(overall).toHaveText(/^\d+$/, { timeout: 120_000 });
    await expect(page.getByText("Grammar").first()).toBeVisible();
    await page.getByRole("tab", { name: "Transcript" }).click();
    await expect(page.getByText("payment service").first()).toBeVisible();
  });

  await test.step("see the session on the progress page and dashboard", async () => {
    await page.getByRole("link", { name: "Progress" }).click();
    await expect(page.getByTestId("sessions-evaluated")).toHaveText("1");
    await page.getByRole("link", { name: "Dashboard" }).click();
    await expect(page.getByText("Report ready").first()).toBeVisible();
  });
});
