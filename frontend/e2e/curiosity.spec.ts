import { expect, test } from "@playwright/test";

function makeMockCard(id: string, concept: string, subject: string) {
  return {
    schema_version: 1,
    content_id: id,
    concept_id: concept.toLowerCase().replace(/\s+/g, "_"),
    concept,
    subject,
    difficulty: "intermediate",
    language: "en",
    summary_blurb: `${concept} explanation summary.`,
    design: {
      palette: id.endsWith("1") ? "ivory_charcoal" : "deep_teal_mint",
      composition: "editorial",
      heading_scale: "medium",
      density: "balanced",
      accent_emphasis: "editorial",
    },
    blocks: [
      { type: "heading", text: concept, eyebrow: subject },
      {
        type: "paragraph",
        text: `${concept} provides a foundational conceptual mechanism inside ${subject}. `.repeat(12),
      },
      {
        type: "example",
        title: "Practical illustration",
        body: `Concrete walkthrough of ${concept} in real-world systems.`,
      },
    ],
    related_concepts: ["Optimization", "Information Theory"],
    word_count: 140,
    estimated_read_seconds: 40,
    generation_model: "mock/e2e",
    created_at: new Date().toISOString(),
  };
}

function makeMockCarousel(topic: string) {
  const pages = Array.from({ length: 10 }, (_, idx) => ({
    page_index: idx,
    page_title: `Stage ${idx + 1}`,
    pedagogical_role: `Section ${idx + 1}`,
    design: {
      palette: idx % 2 === 0 ? "ivory_forest" : "midnight_navy",
      composition: "editorial",
      heading_scale: "medium",
      density: "balanced",
      accent_emphasis: "editorial",
    },
    blocks: [
      { type: "heading", text: `${topic} — Part ${idx + 1}` },
      {
        type: "paragraph",
        text: `Detailed conceptual explanation for page ${idx + 1} of ${topic}.`,
      },
    ],
    word_count: 60,
    estimated_read_seconds: 25,
  }));

  return {
    schema_version: 1,
    type: "carousel",
    carousel_id: "car_e2e_1",
    topic,
    subject: "Artificial Intelligence",
    difficulty: "intermediate",
    language: "en",
    pages,
    generation_model: "mock/e2e",
    created_at: new Date().toISOString(),
  };
}

test.describe("Curiosity end-to-end user journeys", () => {
  test("Onboarding -> Discover -> Fullscreen -> Knowledge 10-page carousel -> Personalize", async ({
    page,
  }) => {
    let onboardingDone = false;
    const prefs = {
      explicit_interests: ["Artificial Intelligence", "Economics"],
      excluded_subjects: [],
      subject_weights: {},
      complexity: "intermediate",
      preferred_length: "balanced",
      language: "en",
      personalization_enabled: true,
      onboarding_completed: false,
    };

    await page.route("**/api/session", async (route) => {
      const body = route.request().postDataJSON() || {};
      if (Array.isArray(body.initial_interests) && body.initial_interests.length > 0) {
        onboardingDone = true;
        prefs.explicit_interests = body.initial_interests;
        prefs.onboarding_completed = true;
      }
      await route.fulfill({
        json: {
          user_id: "usr_e2e_demo",
          is_new: !onboardingDone,
          preferences: prefs,
        },
      });
    });

    await page.route("**/api/subjects", async (route) => {
      await route.fulfill({
        json: { subjects: ["Artificial Intelligence", "Economics", "Physics", "History"] },
      });
    });

    await page.route("**/api/feed**", async (route) => {
      await route.fulfill({
        json: {
          items: [
            makeMockCard("cnt_e2e_1", "Virtual Memory", "Computer Science"),
            makeMockCard("cnt_e2e_2", "Opportunity Cost", "Economics"),
            makeMockCard("cnt_e2e_3", "Gradient Descent", "Artificial Intelligence"),
          ],
          next_cursor: "cnt_e2e_3",
          has_more: true,
        },
      });
    });

    await page.route("**/api/interactions", async (route) => {
      await route.fulfill({ json: { accepted: 1, duplicates_ignored: 0, profile_updated: true } });
    });

    await page.route("**/api/knowledge", async (route) => {
      await route.fulfill({ json: { items: [] } });
    });

    await page.route("**/api/knowledge/generate", async (route) => {
      const req = route.request().postDataJSON();
      await route.fulfill({ json: { carousel: makeMockCarousel(req.topic) } });
    });

    await page.route("**/api/preferences", async (route) => {
      if (route.request().method() === "PATCH") {
        const patch = route.request().postDataJSON();
        if (patch.add_interest) {
          prefs.explicit_interests = [...prefs.explicit_interests, patch.add_interest];
        }
      }
      await route.fulfill({ json: prefs });
    });

    await page.route("**/api/personalization", async (route) => {
      await route.fulfill({
        json: {
          personalization_enabled: true,
          interaction_count: 3,
          learned_topics: [
            { topic: "Computer Science", score: 0.62, interaction_count: 2, total_active_seconds: 58 },
          ],
          recent_concepts: ["virtual_memory"],
          short_term_active: true,
          long_term_active: true,
        },
      });
    });

    // 1. Onboarding
    await page.goto("/discover");
    await expect(page.getByRole("heading", { name: /What sparks your curiosity/i })).toBeVisible();
    await page.getByRole("button", { name: "Economics" }).click();
    await page.getByRole("button", { name: /Enter Discover/i }).click();

    // 2. Discover vertical snap feed
    await expect(page.getByRole("heading", { name: "Virtual Memory" })).toBeVisible();
    // Verify no navigation arrows or page counters exist
    await expect(page.getByText(/1 \/ 3/)).toHaveCount(0);

    // 3. Fullscreen mode hides header and bottom navigation
    await page.getByRole("button", { name: /Enter fullscreen reading mode/i }).click();
    await expect(page.getByRole("navigation", { name: "Primary navigation" })).toHaveCount(0);
    await page.keyboard.press("Escape");
    await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();

    // 4. Knowledge 10-page horizontal carousel
    await page.getByRole("link", { name: "Knowledge" }).click();
    await expect(page.getByRole("heading", { name: /What do you want to learn/i })).toBeVisible();
    await page.getByLabel("Topic to learn").fill("How does backpropagation work?");
    await page.getByRole("button", { name: "Generate" }).click();
    await expect(
      page.getByRole("heading", { name: "How does backpropagation work? — Part 1", exact: true })
    ).toBeVisible();
    // Verify all 10 carousel pages mounted horizontally and input & carousel never appear simultaneously
    await expect(page.locator("[data-page-index]")).toHaveCount(10);
    await expect(page.getByRole("heading", { name: /What do you want to learn/i })).toHaveCount(0);

    // Return to topic input
    await page.getByRole("button", { name: "Topics" }).click();
    await expect(page.getByRole("heading", { name: /What do you want to learn/i })).toBeVisible();
    await expect(page.getByText("Resume open sequence")).toBeVisible();

    // 5. Personalize
    await page.getByRole("link", { name: "Personalize" }).click();
    await expect(page.getByRole("heading", { name: "Personalize Curiosity" })).toBeVisible();
    await expect(page.getByText("2 interactions · 58s active reading")).toBeVisible();
  });
});
