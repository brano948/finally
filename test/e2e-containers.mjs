/** Start or stop the two E2E containers: node e2e-containers.mjs up|down */
import { spawnSync } from "node:child_process";

const IMAGE = "localhost/finally-e2e:latest";
const CONTAINERS = [
  { name: "finally-e2e-app", port: 8001, mock: "true" },
  { name: "finally-e2e-app-nokey", port: 8002, mock: "false" },
];

/** Run one podman command, exiting nonzero when it fails. */
function podman(args) {
  const result = spawnSync("podman", args, { stdio: "inherit" });
  if (result.status !== 0) {
    console.error(`podman ${args.join(" ")} failed`);
    process.exit(result.status ?? 1);
  }
}

/** Remove the E2E containers by exact name; missing ones are ignored. */
function down() {
  for (const c of CONTAINERS) {
    spawnSync("podman", ["rm", "-f", "--ignore", c.name], { stdio: "inherit" });
  }
}

/** Build the image and start both containers on loopback ports. */
function up() {
  podman(["build", "-t", IMAGE, "-f", "Containerfile", ".."]);
  down();
  for (const c of CONTAINERS) {
    podman([
      "run", "-d", "--name", c.name,
      "-p", `127.0.0.1:${c.port}:8000`,
      "-e", `LLM_MOCK=${c.mock}`,
      IMAGE,
    ]);
  }
}

const command = process.argv[2];
if (command === "up") up();
else if (command === "down") down();
else {
  console.error("usage: node e2e-containers.mjs up|down");
  process.exit(2);
}
