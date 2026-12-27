// Offline rehearsal. All refs belong to disposable local repositories.
// No GitHub CLI, remote credentials, Home Assistant or actual push is used.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";

import { branch, checkout, prepare, propose, verify } from "./sync_upstream.mjs";

function git(dir, args, input) {
  return execFileSync("git", ["-C", dir, "-c", "core.hooksPath=/dev/null", ...args], {
    env: {
      ...process.env,
      GIT_CONFIG_NOSYSTEM: "1",
      GIT_CONFIG_GLOBAL: "/dev/null",
      GIT_AUTHOR_NAME: "Fixture",
      GIT_AUTHOR_EMAIL: "fixture@example.invalid",
      GIT_COMMITTER_NAME: "Fixture",
      GIT_COMMITTER_EMAIL: "fixture@example.invalid",
      GIT_INDEX_FILE: join(dir, "fixture-index"),
    },
    encoding: "utf8",
    input,
  }).trim();
}

function change(dir, parent, file, text, name = "develop") {
  git(dir, ["read-tree", parent || "--empty"]);
  const blob = git(dir, ["hash-object", "-w", "--stdin"], text);
  git(dir, ["update-index", "--add", "--cacheinfo", "100644", blob, file]);
  const tree = git(dir, ["write-tree"]);
  const id = git(dir, ["commit-tree", tree, ...(parent ? ["-p", parent] : []), "-m", file]);
  git(dir, ["update-ref", `refs/heads/${name}`, id]);
  return id;
}

function fixture(t) {
  const root = mkdtempSync(join(tmpdir(), "ttlock-sync-test-"));
  t.after(() => rmSync(root, { force: true, recursive: true }));
  const create = () => mkdtempSync(join(root, "git-"));
  const own = create();
  const upstream = create();
  for (const dir of [own, upstream]) git(dir, ["init", "--bare", "--quiet"]);
  const initial = change(own, null, "common", "before");
  git(upstream, ["fetch", "--quiet", own, "develop:develop"]);
  const plan = () => {
    const dir = create();
    return { dir, candidate: prepare(dir, own, upstream) };
  };
  return { root, own, upstream, initial, plan };
}

test("no changes, independent rebuild, stale tips and branch reuse", t => {
  const { root, own, upstream, initial, plan } = fixture(t);
  assert.equal(plan().candidate, null);
  const target = change(own, initial, "local", "preserve");
  const incoming = change(upstream, initial, "upstream", "new");
  const { dir, candidate } = plan();
  const snapshot = JSON.stringify(candidate);
  const check = plan();
  verify(snapshot, check.candidate);
  const path = join(root, "check");
  checkout(check.dir, check.candidate, path);
  assert.equal(git(path, ["rev-parse", "HEAD"]), candidate.commit);
  assert.equal(git(path, ["rev-parse", "--is-bare-repository"]), "false");
  assert.throws(() => verify(snapshot, { ...candidate, tree: target }), /tree changed/);
  assert.equal(git(dir, ["show", "-s", "--format=%P", candidate.commit]), `${target} ${incoming}`);

  let opened = 0;
  let pushed = 0;
  let pr;
  const remote = {
    latestPR: () => pr,
    push: (source, { commit }) => {
      git(own, ["fetch", "--quiet", source, commit]);
      git(own, ["update-ref", `refs/heads/${branch}`, commit]);
      pushed++;
    },
    openPR: ({ body, base, head }) => {
      assert.equal(base, "develop");
      assert.equal(head, branch);
      const compare = `https://github.com/Treasoni/hass-ttlock/compare/develop...${branch}`;
      assert.ok(body.includes(`](${compare})`));
      assert.ok(body.includes(`](${compare}.diff)`));
      assert.ok(body.includes("/actions/workflows/sync_upstream.yml"));
      assert.match(body, /- \[ \].*candidate SHA.*script\/check/);
      assert.doesNotMatch(body, /[0-9a-f]{40}|@/);
      opened++;
      return { number: 42 };
    },
  };
  assert.equal(propose(dir, candidate, remote), 42);
  const manual = change(own, candidate.commit, "review", "keep this edit", branch);
  pr = {
    state: "open", number: 42, base: { ref: "develop", sha: target },
    head: { sha: manual, repo: { full_name: "Treasoni/hass-ttlock" } },
    body: "Manual review notes",
  };
  const unchanged = plan();
  assert.equal(unchanged.candidate.commit, manual);
  assert.equal(propose(unchanged.dir, unchanged.candidate, remote), 42);
  assert.equal(pushed, 1);

  pr.base.sha = change(own, target, "local", "preserve latest");
  change(upstream, incoming, "upstream", "newer");
  const next = plan();
  assert.throws(() => verify(snapshot, next.candidate), /fresh run/);
  pr.auto_merge = {};
  assert.throws(() => propose(next.dir, next.candidate, remote), /auto-merge/);
  pr.auto_merge = null;
  assert.equal(propose(next.dir, next.candidate, remote), 42);
  assert.equal(pr.body, "Manual review notes");
  assert.equal(opened, 1);
  assert.equal(pushed, 2);
  const tip = next.candidate.commit;
  for (const [file, content] of [["review", "keep this edit"], ["local", "preserve latest"], ["upstream", "newer"]]) {
    assert.equal(git(own, ["show", `${tip}:${file}`]), content);
  }
  assert.throws(() => propose(next.dir, { ...next.candidate, commit: target }, remote), /drop local work/);
  assert.equal(pushed, 2);
});

test("halt on conflict or a change to CI or script/check", t => {
  const { own, upstream, initial, plan } = fixture(t);
  change(own, initial, "common", "local");
  change(upstream, initial, "common", "incoming");
  assert.throws(plan, /conflict/);
  for (const file of [".github/workflows/extra.yml", ".github/scripts/sync_upstream.mjs", "script/check"]) {
    change(upstream, initial, file, "unreviewed");
    assert.throws(plan, /manually/);
  }
});

test("report permission failures and preserve a rejected PR", t => {
  const { upstream, initial, plan } = fixture(t);
  change(upstream, initial, "new", "incoming");
  const { dir, candidate } = plan();
  let writes = 0;
  const denied = () => { throw new Error("denied"); };
  const remote = { latestPR: denied, push: () => writes++, openPR: denied };
  assert.throws(() => propose(dir, candidate, remote), /denied/);
  remote.latestPR = () => ({ state: "closed", head: { sha: candidate.commit } });
  assert.throws(() => propose(dir, candidate, remote), /rejected/);
  assert.equal(writes, 0);
  remote.latestPR = () => null;
  assert.throws(() => propose(dir, candidate, remote), /denied/);
  assert.equal(writes, 1);
});
