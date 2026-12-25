// When an add, a stage or a commit asks, and how long a question waits
// (2026-12-25): a real private path always asks; one the guard only could not
// read runs, unless the same line pushes or runs something that may.
import { describe, expect, test } from 'claude-code/testing'

import { EXPIRED_HEAD, GUARD, lostPush, parseGitOps, question, RUN, SAFE } from '../hooks/guard-logic'
import { bash, go, REPO, type Reply, UNREAD, type W, world } from './guard-world'

const ENV: Partial<W> = { git: { status: ['?? .env\0 M README.md\0', 0] } }
const STAGED: Partial<W> = { git: { status: ['A  .env\0', 0] } }
const HUSH: Partial<W> = { files: { [`${REPO}/kivna/vault.json`]: '{"private_paths":["hush.txt"]}' }, dirs: [REPO, `${REPO}/docs`] }

describe('a real private path asks, pushed or not', () => {
  for (const [command, over, names] of [
    ['git add -A', ENV, '.env'],
    ['git add .env', ENV, '.env'],
    ['git commit -m wip', STAGED, '.env'],
    ['git commit -am wip', STAGED, '.env'],
    ['git add -A && git commit -q -m release && ./deploy.sh', ENV, '.env'],
    ['git add -A && make -s release', ENV, '.env'],
    // C7: a stopped step taken up again commits what is staged.
    ...['rebase', 'merge', 'cherry-pick', 'revert', 'am'].map(s => [`git ${s} --continue`, STAGED, '.env'] as const),
    ['GIT_EDITOR=true git rebase --continue && git push --force-with-lease', STAGED, '.env'],
    ['git -c core.editor=true rebase --continue && git push -f origin main', STAGED, '.env'],
    ['git rebase --continue; gh pr create --fill', STAGED, '.env'],
    // C6: other steps that write the index, and files the line writes itself.
    ['git mv draft.txt hush.txt', HUSH, 'hush.txt'],
    ['git mv hush.txt docs && git commit -m x', { ...HUSH, files: { [`${REPO}/kivna/vault.json`]: '{"private_paths":["docs/hush.txt"]}' } }, 'docs/hush.txt'],
    ['git update-index --add hush.txt', HUSH, 'hush.txt'],
    [`git update-index --add --cacheinfo 100644,${'a'.repeat(40)},hush.txt`, HUSH, 'hush.txt'],
    // Saved here, not pushed.
    ['cp ../app.env .env && git add -A && git commit -m x', {}, '.env'],
    ['mv ../x hush.txt && git add hush.txt', HUSH, 'hush.txt'],
    ['cp ../app.env .env && git add -u && git commit -m x', { git: { 'ls-files --error-unmatch': ['.env\n', 0] } }, '.env'],
    ['cp ../app.env .env && git commit -am x', { git: { 'ls-files --error-unmatch': ['.env\n', 0] } }, '.env'],
    ...['echo KEY=1 > .env', 'echo KEY=1 >>.env', 'cat > .env <<EOF\nKEY=1\nEOF\n', 'cp ../env.backup .env', 'mv ../x .env', 'touch .env', 'cp ../.env .', 'cp -t . ../.env'].map(
      w => [`${w}${w.endsWith('\n') ? '' : ' && '}git add -A && git commit -m cfg && git push origin main`, {}, '.env'] as const,
    ),
  ] as [string, Partial<W>, string][]) {
    test(`\`${command}\``, async ($, on) => {
      const s = world(on, over)
      const r = await go($ as never, s, command)
      expect(s.w.asked).toHaveLength(1)
      expect(s.w.asked[0]!.header).toBe('Private path')
      expect(s.w.asked[0]!.options).toEqual([SAFE, RUN])
      expect(r.deny).toContain(names)
      expect(s.w.ran).toEqual([])
    })
  }
})

test('a private file a readable path takes in asks, beside a path it cannot read', async ($, on) => {
  const s = world(on, { git: { status: ['?? .env\0', 0] } })
  await go($ as never, s, 'git add . "$FILE" && python3 x.py')
  expect(s.w.asked).toHaveLength(1)
  expect(s.w.ran).toEqual([])
})

for (const [command, status] of [
  ['git commit --include -m wip -- "$FILE" && python3 x.py', 'A  .env\0 M README.md\0'],
  ['cp ../app.env .env && git add . "$FILE" && python3 x.py', ''],
] as const) {
  test(`\`${command}\` asks about .env`, async ($, on) => {
    const s = world(on, { git: { status: [status, 0] } })
    await go($ as never, s, command)
    expect(s.w.asked).toHaveLength(1)
    expect(s.w.asked[0]!.question).toContain('.env')
  })
}
// A private file the command surely takes in, by pattern or by name.
const LISTED = { [`${REPO}/kivna/vault.json`]: '{"private_paths":["docs/private.md","config/production.json"]}' }
for (const [command, over] of [
  ['git add -f ".env*" && npm test', { git: { 'ls-files -z --others --ignored': ['.env\0', 0] } }],
  ['git add -f "config/*.json" && npm test', { files: LISTED, git: { 'ls-files -z --others --ignored': ['config/production.json\0', 0] } }],
  ['git add -f ".playwright-mcp/*.png" && npm test', { git: { 'ls-files -z --others --ignored': ['.playwright-mcp/a.png\0', 0] } }],
  ['git add -- "docs/*.md" "$FILE" && npm test', { files: LISTED, git: { status: ['?? docs/private.md\0', 0] } }],
  ['git -C "$W" add .env && npm test', ENV],
  ...['git add -f . && npm test', 'git add -f -A && npm test', 'git add -f ".env*" && npm test'].map(c => [c, { git: { status: 'throw', 'ls-files -z --others --ignored': ['.env\0', 0] } }] as [string, Partial<W>]),
  ['FILE=.env; git update-index --add "$FILE" && npm test', ENV],
  ['FILE=README.md; git add -n -f . && git commit -m wip --include "$FILE" && npm test', { git: { status: [' M README.md\0', 0], 'ls-files -z --others --ignored': ['.env\0', 0] } }],
  ['cp ../app.env .env && git add . "$FILE" && npm test', {}],
  ['FILE=README.md; git commit --include -m config "$FILE" && npm test', { git: { status: ['R  .env.example\0.env\0 M README.md\0', 0] } }],
  ['FILE=README.md; git commit --include -m x "$FILE" && npm test', { files: { [`${REPO}/kivna/vault.json`]: '{"private_paths":["AM report.txt"]}' }, git: { status: ['R  A-public.txt\0AM report.txt\0 M README.md\0', 0] } }],
  ['FILE=A-public.txt; git add . "$FILE" && npm test', { git: { status: [' R A-public.txt\0README.md\0?? .env\0', 0] } }],
  ['git add -A', { files: { [`${REPO}/kivna/vault.json`]: '{"private_paths":["dev.env"]}' }, git: { status: [' R sample.env\0dev.env\0', 0] } }],
  ['FILE=README.md; git commit --include -m config "$FILE" && npm test', { git: { status: [' R A-public.txt\0.env\0 M README.md\0', 0] } }],
  ['FILE=docs/work/new/note.md; git add "$FILE" && git commit -m initial && npm test', { files: { [`${REPO}/kivna/vault.json`]: '{"work_notes":"vault","vault":"~/notes"}' }, git: { status: ['?? docs/work/new/note.md\0', 0], 'rev-parse -q --verify HEAD': ['', 1] } }],
  ['FILE=docs/work/new/note.md; git update-index --add "$FILE" && npm test', { files: { [`${REPO}/kivna/vault.json`]: '{"work_notes":"vault","vault":"~/notes"}' }, git: { status: ['?? docs/work/new/note.md\0', 0], 'ls-tree -d': 'throw' } }],
  ['FILE=.env; git reset HEAD~1 -- .env && git add -u -- "$FILE" && npm test', ENV],
  ['FILE=.env; git restore --source=HEAD~1 --staged -- .env && git add -u -- "$FILE" && npm test', ENV],
  ['GIT_INDEX_FILE=.git/other-index git add -u && npm test', ENV],
  ['GIT_INDEX_FILE=.git/other-index git commit -am x && npm test', ENV],
  ...['printf "y\\n" | git add -p', 'printf "y\\n" | git commit -p -m x', 'git update-index --again', 'git --icase-pathspecs add .ENV'].map(
    c => [`${c} && npm test`, { files: { [`${REPO}/kivna/vault.json`]: '{"priv' }, git: { status: ['MM .env\0', 0] } }] as [string, Partial<W>],
  ),
  ['FILE=.env; git update-index "$FILE" && npm test', { git: { status: [' M .env\0', 0] } }],
  ['git add -f "./.env*" && npm test', { git: { 'ls-files -z --others --ignored': ['.env\0', 0] } }],
  ['git add -f ":(literal).env" && npm test', { git: { 'ls-files -z --others --ignored': ['.env\0', 0] } }],
  ['git add -f ":/.env" && npm test', { git: { 'ls-files -z --others --ignored': ['.env\0', 0] } }],
  ['git add -f -A -- ":!dist" && npm test', { git: { 'ls-files -z --others --ignored': ['.env\0', 0] } }],
  ['git add -- "./docs/*.md" "$FILE" && npm test', { files: LISTED, git: { status: ['?? docs/private.md\0', 0] } }],
] as [string, Partial<W>][]) {
  test(`\`${command}\` asks: a private file by name or pattern`, async ($, on) => {
    const s = world(on, over)
    await go($ as never, s, command)
    expect(s.w.asked).toHaveLength(1)
    expect(s.w.ran).toEqual([])
  })
}
for (const [command, status] of [
  ['git add -n -- docs "$FILE"', '?? docs/private.md\0 M README.md\0'],
  ['git add -- docs "$FILE" ":(exclude)docs/private.md"', '?? docs/private.md\0 M README.md\0'],
  ['git add -- docs "$FILE" ":!docs/*.md"', '?? docs/private.md\0 M README.md\0'],
 ['git add --renormalize . "$FILE"', '?? docs/private.md\0 M README.md\0'],
  ['git add -p -- docs "$FILE"', '?? docs/private.md\0 M README.md\0'],
  ['git commit --dry-run --include -m wip -- "$FILE"', 'A  .env\0'],
  ['git commit --include --porcelain -- "$FILE"', 'A  .env\0'],
  ['cp ../app.env .env && git add -n . "$FILE"', ''],
  ['cp ../app.env .env && git add . "$FILE" ":!.env"', ''],
] as const) {
  test(`\`${command}\` runs: it saves nothing private`, async ($, on) => {
    const s = world(on, { files: LISTED, git: { status: [status, 0] } })
    await go($ as never, s, command)
    expect(s.w.asked).toEqual([])
  })
}
for (const command of ['git add "*.md" "$FILE"', 'git add ":(exclude).env" "$FILE"']) {
  test(`\`${command}\` runs: a pattern is not the folder it starts from`, async ($, on) => {
    const s = world(on, { git: { status: ['?? .env\0', 0] } })
    await go($ as never, s, command)
    expect(s.w.asked).toEqual([])
  })
}

describe('one it only could not read', () => {
  const unread: Partial<W> = { git: { status: [' M README.md\0', 0] } }
  const run = (command: string, over: Partial<W>, asks: boolean) =>
    test(`\`${command}\` ${asks ? 'asks' : 'runs, no question'}`, async ($, on) => {
      const s = world(on, over)
      await go($ as never, s, command)
      expect(s.w.asked.map(a => a.header)).toEqual(asks ? ["Can't tell"] : [])
      expect(s.w.ran).toEqual(asks ? [] : [command])
    })
  for (const command of [
    'cd "$DIR" && git add notes.md && git commit -m x',
    'git -C "$REPO" add -A',
    'git add "$FILE"',
    'cd /work/typo && git add -A && git commit -m x',
    'git ls-files -m | xargs git add',
    'find . -name "*.md" -exec git add {} +',
    'for f in *.md; do git add "$f"; done',
    'mkdir -p docs && cp a.md docs && git add "$FILE" && git commit -m "$(date)"',
    'git mv "$A" b.md',
    'git update-index --assume-unchanged .env',
    'git mv -n a.md .env',
    'cp ../app.env .env && git add README.md && git commit -m x',
    'cp ../app.env .env && git commit -am x',
    'cp ../app.env .env && git add -u && git commit -m x',
    'cp a.md b.md && git add -A && git commit -m x',
    'git rebase --empty=drop main',
  ]) run(command, unread, false)
  run('cp ../app.env .env && git add -A && git commit -m x', { git: { 'check-ignore': ['', 0] } }, false)
  run('git add -A', { git: { status: 'throw' } }, false)
  run('git add -A', { files: { [`${REPO}/kivna/vault.json`]: '{"priv' }, git: { status: [' M a.md\0', 0] } }, false)
  for (const next of [
    'git push origin main', 'git $VERB', '$CMD', 'eval "$NEXT"', 'git send-pack origin main', "git submodule foreach 'git push'",
    'git rebase --exec "./x" main', 'git bisect run ./x', 'git mystery', './deploy.sh', 'make -s release', 'bash deploy.sh',
    'npm publish', 'npm run release:beta', 'python3 tools/release.py ship', '"$BIN/publish"', 'watch git push',
  ]) run(`git add "$FILE" && ${next}`, unread, true)
  // A push the line shows, through a program the guard does not read.
  for (const next of [
    'echo "git push origin main" | sh', 'printf "git push\\0" | xargs -0 bash -c', 'uv run gh pr create --fill', 'uv run git $X', 'uv run git up',
    'uv run git send-pack origin main', 'ssh localhost gh pr create --fill', "python3 -c 'import os; os.system(\"git push\")'",
    'flock /tmp/repo.lock -c "$CMD origin main"', 'uv run bash -c "$CMD origin main"', 'watch "$CMD origin main"', 'ssh localhost "cd $PWD && $CMD"',
    'flock /tmp/repo.lock -c "./deploy.sh now"', 'yarn workspace app run deploy', 'make -C app -f Makefile -j 4 release', 'docker buildx build --push -t org/app .',
    'bash "$HOME/My Project/deploy.sh"', 'npm run deployProd', 'python3 handoff.py save --push',
    'echo "git push origin HEAD" | bash -euo pipefail', 'echo "git push origin HEAD" | bash -s -- main', 'bash -o pipefail scripts/deploy.sh', 'uv run ./deploy.sh',
    "python3 - <<'PY'\nimport os\nos.system(\"git push origin HEAD\")\nPY", "uv run python - <<'PY'\nsubprocess.run(['git', 'push'])\nPY", "node <<'E'\nexecSync('git push')\nE",
    'echo "git push origin HEAD" | uv run bash', 'echo "git push origin HEAD" | bash /dev/stdin', "uv run bash <<'SH'\ngit push origin HEAD\nSH", "poetry run bash <<'SH'\ngit push\nSH",
    "cat <<'PY' | python3 -\nimport subprocess\nsubprocess.run(['git', 'push', 'origin', 'HEAD'], check=True)\nPY", 'echo "git push origin HEAD" | "/bin/bash" /dev/stdin', 'echo "git push" | source /dev/stdin', 'source <(echo "git push")', 'echo "git push" | . /dev/stdin',
    "python3<<'PY'\nimport subprocess\nsubprocess.run(['git','push'], check=True)\nPY", "ruby <<'RB'\nsystem 'git push origin HEAD'\nRB",
    'uv run scripts/deploy.sh', 'uv run bash scripts/deploy.sh', 'uv run python tools/release.py', 'bash scripts/deploy-latest.sh',
    'flock /tmp/repo.lock -c "$CMD"', 'uv run bash -c "$CMD"', 'uv run bash -lc "$CMD"', 'watch "$CMD"', 'ssh localhost "$CMD"', 'flock /tmp/repo.lock -c "make release"',
  ]) run(`git add "$FILE" && git commit -m x && ${next}`, unread, true)
  // Words like those that publish nothing.
  for (const next of [
    'cmake --build build --config Release', 'meson setup build --buildtype release', 'cargo build --release', 'python3 -m pytest tests/test_push.py', 'node --test test/push.test.js',
    'npx prettier --check docs/release-notes.md', 'mytool "draft release notes"', 'make -n release', 'npm publish --dry-run', 'mytool --no-push', 'swift test --package-path /srv/release/app',
    'xcrun --find git', 'watch git status', 'uv run git diff --check', 'uv run gh pr view', 'docker buildx build --push=false .', 'cargo test --profile release', 'bash -n scripts/deploy.sh',
    'git commit -m "Fix bash completion for git push"', 'bash -c "git grep push"', 'bash -c "gh pr view"', "bash -c 'git commit -m \"Fix push notifications\"'",
    'ssh "$HOST" uptime', 'swift build -c "$CONFIG"', "python3 - <<'PY'\ntext = 'then git push it'\nPY",
  ]) run(`git add "$FILE" && ${next}`, unread, false)
  // A program the guard does not know, whose words name no publishing (seen
  // 22 to 25 December 2026: nearly every question was one of these).
  for (const next of [
    'python3 x.py', "python3 - <<'E'\nprint(1)\nE", './build.sh', 'bash scripts/ci/test-areas.sh', 'swift build -c release', 'xcodebuild -configuration Release build',
    'xcrun simctl shutdown "$U"', 'ffmpeg -i a.png b.png', 'node --test', 'make -s test', 'nice -n 15 npx vitest run', 'pgrep -fl swift-test',
  ]) run(`git add "$FILE" && ${next}`, unread, false)
  // An expansion inside text handed to a program is not itself a command.
  for (const next of ['swiftc -I "$(dirname "$M")" a.swift', 'mytool "ok lines: $(grep -c ok a.log)"', 'mytool "$S/tree/$(dirname "$f")"']) run(`git add "$FILE" && ${next}`, unread, false)
  run('git add "$FILE" && bash -c "$CMD x"', unread, true)
  // Quoted text is not read more freely than it was.
  for (const command of ['uv run bash -c "xcrun git add README.md"', 'uv run bash -c "xcrun git commit -m ok"', 'flock /tmp/repo.lock -c "uv run git add README.md"', 'uv run bash -c "uv run git push --dry-run"', 'uv run bash -c "mkdir -p git commit"', 'uv run bash -c "mkdir -p git push"', 'git add "$FILE" && set -- bash -c "$CMD"', 'git add "$FILE" && set -- bash -c ./deploy.sh']) run(command, unread, false)
  // The shape of those lines: folders in variables, a script, a save.
  run('W=/Users/me/other; S=/tmp/s; python3 $S/fix.py; git -C $W add a.md && git -C $W commit -qm "x"; git -C $W status --short', unread, false)
  run('W=/Users/me/other; python3 fix.py; cd $W && git add a.md && git commit -qm x && git push -q', unread, true)
  // Written, but nothing here saves and sends it.
  for (const command of ['echo KEY=1 > .env', 'touch .env && git push origin main', 'git add README.md && git commit -m x && echo KEY=1 > .env', 'cp ../.env /srv && git add README.md && git commit -m x && git push origin main']) run(command, unread, false)
})

const T = 'c'.repeat(40)
const IGNORED = 'ls-files -z --others --ignored'
test('a branch switch, then a sweep, with the status unread: the ignored .env still asks', async ($, on) => {
  const s = world(on, { git: { 'rev-parse -q --verify topic^{commit}': [`${T}\n`, 0], status: 'throw', [IGNORED]: ['.env\0', 0] } })
  await go($ as never, s, 'git switch topic && git add -A && npm test')
  expect(s.w.asked).toHaveLength(1)
})
test('a private file that is also the unreadable private list asks', async ($, on) => {
  const s = world(on, {
    files: { [`${REPO}/kivna/vault.json`]: '{"priv' },
    git: { status: [' M kivna/vault.json\0', 0], 'ls-tree': [`100644 blob ${'d'.repeat(40)}\tkivna/vault.json\n`, 0], show: ['{"private_paths":["kivna/"]}', 0] },
  })
  await go($ as never, s, 'git add . && npm test')
  expect(s.w.asked).toHaveLength(1)
  expect(s.w.asked[0]!.question).toContain('kivna/vault.json')
})
test('beside a program, a second private file comes in sight while it waits: refused', async ($, on) => {
  const s = world(on, { answer: RUN, git: { status: ['?? .env\0', 0] }, onAsk: w => void (w.git = { status: ['?? .env\0?? .playwright-mcp/a.png\0', 0] }) })
  await go($ as never, s, 'git add "$FILE" && npm test')
  expect(s.w.asked).toHaveLength(1)
  expect(s.w.ran).toEqual([])
})
test('a private file comes in sight of a step that raised nothing, while it waits: refused', async ($, on) => {
  const ignored = 'ls-files -z --others --ignored'
  const s = world(on, { answer: RUN, git: { status: [' M README.md\0', 0], [ignored]: ['.playwright-mcp/a.png\0', 0] }, onAsk: w => void (w.git = { status: [' M README.md\0', 0], [ignored]: ['.env\0.playwright-mcp/a.png\0', 0] }) })
  await go($ as never, s, 'git add -n -f . && git commit -m wip --include "$FILE" && npm test')
  expect(s.w.asked).toHaveLength(1)
  expect(s.w.asked[0]!.question).toContain('.playwright-mcp/a.png')
  expect(s.w.ran).toEqual([])
})
for (const [command, listing] of [['git add -A && git commit -m save && npm test', 'status'], ['git add -f . && npm test', 'ls-files -z --others --ignored']] as const) {
  test(`\`${command}\`: a yes, then the ${listing === 'status' ? 'status' : 'ignored listing'} cannot be read again: refused`, async ($, on) => {
    const first = { status: ['?? .env\0', 0] as Reply, 'ls-files -z --others --ignored': ['.playwright-mcp/a.png\0', 0] as Reply }
    const s = world(on, { answer: RUN, git: first, onAsk: w => void (w.git = { ...first, [listing]: 'throw' }) })
    await go($ as never, s, command)
    expect(s.w.asked).toHaveLength(1)
    expect(s.w.ran).toEqual([])
  })
}
test('the question also names a commit it cannot read beside a private file that goes in', async ($, on) => {
  const s = world(on, { git: { status: [' M docs/a.md\0', 0] } })
  await go($ as never, s, 'git update-index --add .env && git commit --include -m config "$FILE" && npm test')
  expect(s.w.asked).toHaveLength(1)
  expect(s.w.asked[0]!.question).toContain('commit')
  expect(s.w.asked[0]!.question).toContain('could not read')
})
test('a private file that surely goes in does not hide one that may', async ($, on) => {
  const s = world(on, { git: { status: ['?? .env\0?? .playwright-mcp/a.png\0', 0] } })
  await go($ as never, s, 'git update-index --add .playwright-mcp/a.png "$FILE" && npm test')
  expect(s.w.asked[0]!.question).toContain('It may take in .env (private).')
})
test('beside a program, nothing new while it waits: a yes runs it', async ($, on) => {
  const s = world(on, { answer: RUN, git: { status: ['?? .env\0', 0] } })
  await go($ as never, s, 'git add "$FILE" && npm test')
  expect(s.w.ran).toEqual(['git add "$FILE" && npm test'])
})

for (const command of ['git add "*.txt"', 'git add -A -- . ":(exclude).env"', 'git add --renormalize .']) {
  test(`\`${command}\` beside a rename in the working tree runs, as before`, async ($, on) => {
    const s = world(on, { git: { status: [' R A-public.txt\0README.md\0?? .env\0', 0] } })
    await go($ as never, s, command)
    expect(s.w.asked).toEqual([])
  })
}

describe('R1: an add after the line moves to another tree', () => {
  const over = (ignored: Reply): Partial<W> => ({ git: { 'rev-parse -q --verify topic^{commit}': [`${T}\n`, 0], 'rev-parse -q --verify new^{commit}': ['', 1], [IGNORED]: ignored } })
  for (const [command, ignored, asks] of [
    ['git switch -c new topic && git add -A && git commit -m x && git push -u origin new', ['.env\0', 0], true],
    ['git switch topic && git add . && git commit -m x && git push origin topic', ['.env\0', 0], true],
    ['git switch --orphan new && git add -A && git commit -m x && git push -u origin new', ['.env\0', 0], true],
    ['git switch topic && git add -A && git commit -m x && git push origin topic', 'throw', true],
    ['git switch topic && git add -A && git commit -m x && git push origin topic', ['', 0], false],
    ['git switch topic && git add -A && git commit -m x && echo "git push origin HEAD" | bash -euo pipefail', ['.env\0', 0], true],
    ["git switch topic && git add -A && git commit -m x && uv run bash <<'SH'\ngit push origin HEAD\nSH", ['.env\0', 0], true],
    ["git switch topic && git add -A && git commit -m x && python3 - <<'PY'\nos.system('git push origin HEAD')\nPY", ['.env\0', 0], true],
    ['git switch topic && git add docs && git commit -m x && git push origin topic', ['.env\0', 0], false],
    ['git switch -c new && git add -A && git commit -m x && git push -u origin new', ['.env\0', 0], false],
    ['git add -A && git switch topic', ['.env\0', 0], false],
    ['git switch topic && git add -A', ['.env\0', 0], false],
    ['git switch topic && npm test && git add -A', ['.env\0', 0], true],
    ['git switch topic && git add -A && git commit -m x && python3 -m pytest', ['.env\0', 0], true],
    ['git switch topic && git add -A && git commit -m x && python3 -m pytest', ['', 0], false],
    ['git switch topic && git add -A && git commit -m x && echo "git push origin HEAD" | source /dev/stdin', ['.env\0', 0], true],
  ] as [string, Reply, boolean][]) {
    test(`\`${command}\`, ignored: ${ignored === 'throw' ? 'unread' : ignored[0].replace(/\0/g, ' ')}`, async ($, on) => {
      const s = world(on, over(ignored))
      const r = await go($ as never, s, command)
      expect(s.w.asked).toHaveLength(asks ? 1 : 0)
      if (asks) expect(r.deny).toContain(ignored === 'throw' ? 'ignored files' : '.env')
      else expect(s.w.ran).toEqual([command])
    })
  }
})

describe('R2: `git mv` of a folder', () => {
  const vault = '{"private_paths":["config/production.json"]}'
  const moved = (files: Reply): Partial<W> => ({ files: { [`${REPO}/kivna/vault.json`]: vault }, dirs: [REPO, `${REPO}/drafts`], git: { 'ls-files -z': files } })
  const line = 'git switch -c review && git mv drafts config && git commit -am config && git push -u origin review'
  const run = (command: string, over: Partial<W>, says: string | null) => test(`\`${command}\` ${says ?? 'runs, no question'}`, async ($, on) => {
    const s = world(on, over)
    const r = await go($ as never, s, command)
    if (says === null) expect(s.w.ran).toEqual([command])
    else expect(r.deny).toContain(says)
  })
  run(line, moved(['a.md\0production.json\0', 0]), 'config/production.json')
  run('git mv drafts/ config', moved(['production.json\0', 0]), 'config/production.json')
  run('git mv drafts other', moved(['production.json\0', 0]), null)
  // Whether the target is a folder is known only once the line runs: both names.
  const inside = (files: Reply): Partial<W> => ({ ...moved(files), files: { [`${REPO}/kivna/vault.json`]: '{"private_paths":["config/drafts/production.json"]}' } })
  const made = 'git switch -c review && mkdir -p config && git mv drafts config && git commit -am config && git push -u origin review'
  run(made, inside(['production.json\0', 0]), 'config/drafts/production.json')
  run(made, inside(['a.md\0', 0]), null)
  run('mkdir -p config && git mv production.json config && git commit -m x', { ...moved(['', 0]), dirs: [REPO, `${REPO}/production.json`] }, 'config/production.json')
  run('mkdir -p config && cp ../production.json config && git add -A && git commit -m x', moved(['', 0]), 'config/production.json')
  run(line, moved(['a.md\0b/production.json\0', 0]), null)
  run(line, moved('throw'), 'could not list the files')
  run('git mv drafts config && git commit -m x', moved('throw'), null)
})

describe('C5: the branches a line moves between', () => {
  const topic: Partial<W> = { git: {
    status: ['?? hush.txt\0', 0], 'rev-parse -q --verify topic^{commit}': [`${'c'.repeat(40)}\n`, 0],
    [`ls-tree --full-tree ${'c'.repeat(40)}`]: [`100644 blob ${'d'.repeat(40)}\tkivna/vault.json\n`, 0], [`show ${'c'.repeat(40)}:kivna/vault.json`]: ['{"private_paths":["hush.txt"]}', 0],
  } }
  for (const command of ['git switch topic && git add -A', 'git add -A && git switch topic && git commit -m work', 'git switch topic && git add -A && git commit -m work && git push origin HEAD']) {
    test(`\`${command}\`: the other branch keeps it private`, async ($, on) => {
      const s = world(on, topic)
      expect((await go($ as never, s, command)).deny).toContain('hush.txt')
    })
  }
})

describe('C9: a check that fails before it reads anything', () => {
  for (const [command, asks] of [
    ['git push', true], ['git send-pack git@github.com:o/p.git main', true], ['git subtree push -P docs origin main', true], ['gh pr create --fill', true],
    ['git publish', true], ['git $VERB', true], ['git push --dry-run', false], ['git add -A && git commit -m "git push"', false], ['ls', false],
  ] as const) test(`\`${command}\` ${asks ? 'asks' : 'runs'}`, () => expect(lostPush(command) !== null).toBe(asks))
  test('an alias it could not read may push: it asks', async ($, on) => {
    const s = world(on, { git: { 'config --get alias.publish': 'throw' } })
    await go($ as never, s, 'git publish')
    expect(s.w.asked).toHaveLength(1)
    expect(parseGitOps('git publish', REPO)[0]!.kind).toBe('push')
  })
  test('nor where no remote is public', async ($, on) => {
    const s = world(on, { git: { 'config --get alias.publish': ['', 1] as Reply, 'remote -v': ['origin\t/srv/x.git (fetch)\norigin\t/srv/x.git (push)\n', 0] } })
    await go($ as never, s, 'git publish')
    expect(s.w.asked).toEqual([])
  })
})

describe('the question waits five minutes', () => {
  const band = ($: { ui: { mount: (m: never) => Promise<{ find: (q: never) => Promise<unknown>; unmount: () => Promise<void> }> } }) =>
    $.ui.mount({
      plugin: 'overtone', surface: 'terminal', component: 'AbovePrompt',
      props: { hasSurvey: false, isWorking: true, maxRows: 20, bodyColumns: 200 },
    } as never)
  const shows = async ($: never) => {
    const ui = await band($)
    const hit = await ui.find({ type: 'Text', text: /Expired: press Esc/ } as never)
    await ui.unmount()
    return hit !== undefined && hit !== null
  }

  test('still waiting at 4:59, refused at 5:00; the band says it expired until the next prompt', async ($, on) => {
    const s = world(on, { answer: 'never' })
    let done = false
    const call = ($.tool.call(bash(UNREAD)) as Promise<unknown>).then(r => {
      done = true
      return r as { deny?: string }
    })
    await s.clock.advance(299_000)
    expect(done).toBe(false)
    expect(await shows($ as never)).toBe(false)
    await s.clock.advance(1_000)
    expect((await call).deny).toContain('no answer in 5 min')
    expect(GUARD.timeoutMs).toBe(300_000)
    expect(EXPIRED_HEAD.startsWith('Expired: press Esc')).toBe(true)
    expect(await shows($ as never)).toBe(true)
    await $.prompt.submit({ text: 'next' } as never)
    expect(await shows($ as never)).toBe(false)
    expect(s.w.ran).toEqual([])
  })

  test('the next guard question replaces the notice', async ($, on) => {
    const s = world(on, { answer: 'never' })
    const call = $.tool.call(bash(UNREAD))
    await s.clock.advance(300_000)
    await call
    expect(await shows($ as never)).toBe(true)
    s.w.answer = SAFE
    await go($ as never, s, UNREAD)
    expect(await shows($ as never)).toBe(false)
  })

  test('the refusal reaches the session while the dialog is still open, and its own words say it is over', async ($, on) => {
    // 'never': the dialog stays on screen and is never answered.
    const s = world(on, { answer: 'never' })
    const call = $.tool.call(bash(UNREAD) as never) as Promise<{ deny?: string }>
    await s.clock.advance(300_000)
    const r = await call
    expect(r.deny).toContain('no answer in 5 min')
    expect(r.deny).toContain('may still be open on screen')
    expect(s.w.asked).toHaveLength(1)
    expect(s.w.asked[0]!.question).toContain(
      'No answer within 5 minutes counts as no. After that this question is over and answering it does nothing.',
    )
    expect(s.w.ran).toEqual([])
  })
  test('the question still ends by asking', () => expect(question('git push', []).endsWith('Run it?')).toBe(true))
})
