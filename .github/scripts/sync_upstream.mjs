// Only the trusted default-branch copy of this script runs in the writer.
// No candidate worktree, hooks, local actions or test artifacts are needed there.
import { spawnSync } from "node:child_process";
import { appendFileSync, mkdtempSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const repo = "Treasoni/hass-ttlock";
const fork = `https://github.com/${repo}.git`;
const upstream = "https://github.com/jbergler/hass-ttlock.git";
const base = "develop";
export const branch = "sync/upstream-develop";
const ref = name => `refs/heads/${name}`;
const guarded = [
  ".github/workflows", ".github/actions", ".github/scripts",
  "script/check", "script/lint-check", "script/type-check", "script/test",
];

function git(dir, args, { allow = [], env = {}, error } = {}) {
  const result = spawnSync("git", ["-C", dir, "-c", "core.hooksPath=/dev/null", ...args], {
    encoding: "utf8",
    env: {
      ...process.env,
      GH_TOKEN: "",
      GIT_TERMINAL_PROMPT: "0",
      GIT_CONFIG_NOSYSTEM: "1",
      GIT_CONFIG_GLOBAL: "/dev/null",
      ...env,
    },
  });
  if (result.error) throw result.error;
  if (allow.includes(result.status)) return null;
  if (result.status !== 0) {
    throw new Error(error || `Git ${args[0]} failed. Check network access and branch permissions.`);
  }
  return result.stdout.trim();
}

function tips(dir, url, names) {
  const rows = git(dir, ["ls-remote", "--refs", url, ...names.map(ref)]);
  const refs = new Map(rows.split("\n").map(line => line.split("\t").reverse()));
  if (!refs.has(ref(base))) throw new Error(`Missing ${url} branch ${base}.`);
  return names.map(name => refs.get(ref(name)) || null);
}

function requireUnchanged(dir, left, right) {
  git(dir, ["diff", "--quiet", left, right, "--", ...guarded], {
    error: "Workflows, actions or check scripts changed. Review and merge them manually.",
  });
}

function includes(dir, tip, ancestor) {
  return git(dir, ["merge-base", "--is-ancestor", ancestor, tip], { allow: [1] }) !== null;
}

function merge(dir, left, right, source) {
  if (includes(dir, left, right)) return left;
  const tree = git(dir, ["merge-tree", "--write-tree", left, right], {
    error: `Merge conflict or unrelated history in ${source}. Resolve manually and retry.`,
  });
  // Rebuild identical merge commits across runners without sharing a bundle.
  const epoch = Math.max(...[left, right].map(id => +git(dir, ["show", "-s", "--format=%ct", id]))) + 1;
  const env = {};
  for (const role of ["AUTHOR", "COMMITTER"]) {
    env[`GIT_${role}_NAME`] = "github-actions[bot]";
    env[`GIT_${role}_EMAIL`] = "41898282+github-actions[bot]@users.noreply.github.com";
    env[`GIT_${role}_DATE`] = `@${epoch} +0000`;
  }
  return git(dir, ["commit-tree", tree, "-p", left, "-p", right, "-m", `Merge ${source} into ${branch}`], { env });
}

export function prepare(dir, own = fork, source = upstream) {
  git(dir, ["init", "--bare", "--quiet"]);
  const [target, previous] = tips(dir, own, [base, branch]);
  const [incoming] = tips(dir, source, [base]);
  const fetch = ["fetch", "--quiet", "--no-tags", "--no-recurse-submodules"];
  git(dir, [...fetch, own, target, ...(previous ? [previous] : [])]);
  git(dir, [...fetch, source, incoming]);
  if (includes(dir, target, incoming)) return null;

  const common = git(dir, ["merge-base", target, incoming], {
    error: "No common ancestor with upstream. Review the remotes manually.",
  });
  requireUnchanged(dir, common, incoming);
  // Keep human edits on an open PR. Never reset its branch to develop.
  const start = previous && !includes(dir, target, previous)
    ? merge(dir, previous, target, "local develop")
    : target;
  const commit = merge(dir, start, incoming, "jbergler/hass-ttlock:develop");
  requireUnchanged(dir, target, commit);
  const tree = git(dir, ["rev-parse", `${commit}^{tree}`]);
  return { target, incoming, previous, commit, tree };
}

export function verify(snapshot, candidate) {
  if (!candidate || JSON.stringify(candidate) !== snapshot) {
    throw new Error("A branch tip, candidate SHA or tree changed. Start a fresh run.");
  }
}

export function checkout(dir, candidate, path) {
  git(dir, ["worktree", "add", "--quiet", "--detach", path, candidate.commit]);
}

function api(args, input) {
  const result = spawnSync("gh", ["api", ...args], { input, encoding: "utf8" });
  if (result.status !== 0) {
    throw new Error(
      "GitHub PR access failed. Check pull-requests: write and 'Allow GitHub Actions to create and approve pull requests'. " +
      "If the sync branch was pushed, leave it in place and rerun after resolving permissions.",
    );
  }
  return JSON.parse(result.stdout);
}

function latestPR() {
  const query = new URLSearchParams({
    head: `Treasoni:${branch}`, state: "all", sort: "created", direction: "desc", per_page: 1,
  });
  return api([`repos/${repo}/pulls?${query}`])[0];
}

function push(dir, { commit, previous }) {
  // The lease rejects even a concurrent reset or deletion. The separate
  // ancestry check in propose() forbids non-fast-forward updates.
  git(dir, [
    "-c", "credential.helper=!gh auth git-credential", "push",
    `--force-with-lease=${ref(branch)}:${previous || ""}`, fork, `${commit}:${ref(branch)}`,
  ], {
    env: { GH_TOKEN: process.env.GH_TOKEN },
    error: "Push rejected. Check contents: write, branch rules and concurrent updates. No PR was created.",
  });
}

// Branch links stay current as the PR grows. Never interpolate upstream file
// names, commit messages or authors into Markdown or overwrite reviewer notes.
function reviewDetails() {
  const url = `https://github.com/${repo}`;
  const compare = `${url}/compare/${base}...${branch}`;
  return {
    title: "Sync upstream develop",
    head: branch,
    base,
    body: [
      "Sync `jbergler/hass-ttlock:develop` into `develop`, retaining local changes.",
      "",
      `[Incoming commits and local edits](${compare}) · [Changed files and diff](${compare}.diff)`,
      "",
      "### Review the current PR head before merging",
      `- [ ] Find the [sync run](${url}/actions/workflows/sync_upstream.yml) whose candidate SHA matches this PR head. Confirm \`script/check\` passed (lint, types and tests).`,
      "- [ ] Check the diff for changes to local features, credentials, lock commands and migration or rollback behavior.",
      "- [ ] Record any outstanding device checks and resolve review comments. Recheck after each update.",
      "- [ ] Merge manually with a merge commit to preserve upstream history. This PR does not publish a release.",
    ].join("\n"),
  };
}

function openPR(details) {
  return api([`repos/${repo}/pulls`, "--method", "POST", "--input", "-"], JSON.stringify(details));
}

export function propose(dir, candidate, remote = { latestPR, push, openPR }) {
  const { previous, commit } = candidate;
  const pr = remote.latestPR();
  const active = pr?.state === "open";
  if (active && pr.auto_merge) {
    throw new Error("Disable auto-merge before updating the sync PR.");
  }
  if (active && (pr.head.repo?.full_name !== repo || pr.head.sha !== previous ||
    pr.base.ref !== base || pr.base.sha !== candidate.target)) {
    throw new Error("Unexpected PR head or target. Review the existing sync PR manually.");
  }
  if (pr?.state === "closed" && !pr.merged_at && pr.head.sha === commit) {
    throw new Error("This candidate was previously rejected. Review the closed PR manually.");
  }
  if (previous && !includes(dir, commit, previous)) throw new Error("Refusing to drop local work.");
  if (previous !== commit) remote.push(dir, candidate);
  return active ? pr.number : remote.openPR(reviewDetails()).number;
}

function report(text) {
  console.log(text);
  if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `${text}\n`);
}

function main(mode) {
  const root = process.env.RUNNER_TEMP;
  const dir = mkdtempSync(join(root, "upstream-git-"));
  const candidate = prepare(dir);
  if (mode === "plan") {
    if (!candidate) return report("All upstream commits are already in develop.");
    appendFileSync(process.env.GITHUB_OUTPUT, `snapshot=${JSON.stringify(candidate)}\n`);
    return report(`Upstream ${candidate.incoming}, local ${candidate.target}, candidate ${candidate.commit}, tree ${candidate.tree}.`);
  }
  verify(process.env.SNAPSHOT, candidate);
  if (mode === "checkout") {
    checkout(dir, candidate, join(root, "upstream-candidate"));
    return;
  }
  if (mode !== "propose") throw new Error("Unknown sync command.");
  const number = propose(dir, candidate);
  report(`Ready for manual review: https://github.com/${repo}/pull/${number}`);
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    main(process.argv[2]);
  } catch (error) {
    report(`Sync stopped. ${error.message}`);
    process.exitCode = 1;
  }
}
