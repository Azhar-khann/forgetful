import { connect } from "../db/connect.ts";
import { optionalEnv } from "../env.ts";
import { createModels } from "../models/client.ts";
import { createApp } from "./app.ts";

const port = Number(optionalEnv("PORT") ?? 3000);
const { db } = connect();
const app = createApp({ db, models: createModels({ db }) });

// Only reachable from this machine: the service has no sign-in, and it spends money.
app.listen(port, "127.0.0.1", (error) => {
  if (error) throw error;
  console.log(`Memory service on http://127.0.0.1:${port}`);
});
