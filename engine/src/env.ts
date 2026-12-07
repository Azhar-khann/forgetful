import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";

const ENV_FILE = fileURLToPath(new URL("../../.env", import.meta.url));

// A setting from the environment or, failing that, from .env at the repo root.
export function requireEnv(name: string): string {
  if (!process.env[name] && existsSync(ENV_FILE)) process.loadEnvFile(ENV_FILE);
  const value = process.env[name];
  if (!value) throw new Error(`${name} is not set. Add it to .env (see .env.example).`);
  return value;
}
