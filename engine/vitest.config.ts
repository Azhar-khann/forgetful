import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    include: ["tests/**/*.test.ts"],
    // Test files share the forgetful_test database, so they run one at a time.
    fileParallelism: false,
    // No test can reach OpenAI.
    env: { MODEL_MODE: "fake" },
  },
});
