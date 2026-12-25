// What a push sends and where, against what the same line does before it, a remote that moved, and reads that fail. Each
// group names the review finding it answers (2026-12-24).
import { describe, expect, test } from 'claude-code/testing'

import { CHANGED, EXPIRED_NOTE, parseGitOps, RUN, SAFE } from '../hooks/guard-logic'
import { A, B, bash, go, LOG, REMOTES, REPO, UNREAD, URL, world, type Reply, type W } from './guard-world'

const TWO = '/Users/alex/code/two'
const C = 'c'.repeat(40)
const HIDDEN = 'git@github.com:alex/hidden.git'
const remotes = (...r: [string, string][]): Reply => [r.map(([n, u]) => `${n}\t${u} (fetch)\n${n}\t${u} (push)\n`).join(''), 0]
const HELD: Reply = [`100644 blob ${'d'.repeat(40)}\tkivna/vault.json\n`, 0]

type Case = [what: string, command: string, over: Partial<W>, says: string]
// Each asks and runs nothing.
const asks = (name: string, cases: Case[]) =>
  describe(name, () => {
    for (const [what, command, over, says] of cases) {
      test(`${what}: \`${command}\` asks`, async ($, on) => {
        const s = world(on, over)
        const r = await go($ as never, s, command)
        expect(s.w.asked).toHaveLength(1)
        expect(s.w.asked[0]!.options).toEqual([SAFE, RUN])
        expect(r.deny).toContain(says)
        expect(s.w.ran).toEqual([])
      })
    }
  })
const quiet = (name: string, cases: [string, string, Partial<W>?][]) =>
  describe(name, () => {
    for (const [what, command, over] of cases) {
      test(`${what}: \`${command}\` runs, no question`, async ($, on) => {
        const s = world(on, over)
        await go($ as never, s, command)
        expect(s.w.asked).toEqual([])
        expect(s.w.ran).toEqual([command])
      })
    }
  })

const NO_REPO: Partial<W> = { git: { 'rev-parse --show-toplevel': ['', 128] } }
const GOES = 'cannot tell where this push goes'
asks('1, 2: steps that change where a push goes, and no work tree', [
  ['1', 'git remote add public git@github.com:o/public.git && git push public main', {}, GOES],
  ['1, the old one private', 'git remote set-url origin git@github.com:o/public.git && git push origin main', { git: { 'remote -v': remotes(['origin', HIDDEN]) } }, GOES],
  ['1', 'git config remote.origin.pushurl git@github.com:o/p.git && git push origin main', {}, GOES],
  ['1', 'git config set push.default matching; git push', {}, GOES],
  ['1', 'git branch -u other/main && git push', {}, GOES],
  ['2', 'git init && git add -A && git commit -m first && git push git@github.com:o/public.git HEAD:main', NO_REPO, GOES],
  ['2, bare', 'git push origin main', NO_REPO, 'no work tree'],
  ['2, bare, a mirror', 'git push --mirror', NO_REPO, 'no work tree'],
  ['2', 'git --git-dir=/x/a.git push origin main', NO_REPO, 'git'],
])
quiet('1: settings that change nothing a push reads', [
  ['a name', 'git config user.name Alex && git push origin main'],
  ['a read', 'git config --get remote.origin.url; git remote -v; git push origin main'],
  ['nothing to push', 'git add -A && git commit -m x', NO_REPO],
])

// A name git does not resolve yet, and shows nothing at.
const ABSENT = (name: string): Record<string, Reply> => ({
  [`rev-parse -q --verify ${name}`]: ['', 1], [`rev-parse -q --verify ${name}^{commit}`]: ['', 1],
  [`rev-parse --verify -q --symbolic-full-name ${name}`]: ['', 1], [`ls-tree --full-tree ${name}`]: ['', 128],
})
// `side`, `feature` and the stash hold .env; what is pushed now does not.
const SIDE: Partial<W> = { holds: { [C]: '.env\0' }, git: Object.fromEntries(['side', 'feature', 'refs/stash'].map((n): [string, Reply] => [`rev-parse -q --verify ${n}^{commit}`, [`${C}\n`, 0]])) }
asks('3: a step that moves what the push sends', [
  ...['git merge --ff-only side && git push origin main', 'git switch feature && git push origin HEAD', 'git reset --hard side && git push origin main',
    'git checkout side && git push origin main', 'git rebase side && git push origin main', 'git cherry-pick side && git push origin main',
    'git stash pop && git push origin main', 'git branch -f main side && git push origin main', 'git tag v9 side && git push origin main',
    'git switch feature && git push',
  ].map((c): Case => ['3', c, SIDE, '.env']),
  ['3, the look fails', 'git merge side && git push origin main', { git: { [LOG]: ['', 128] } }, 'could not list the files'],
  ['3, moved by hand', 'git update-ref refs/heads/main side && git push origin main', {}, 'cannot see before it runs'],
  ['3, a name it cannot read', 'git merge gone && git push origin main', { git: ABSENT('gone') }, 'brings in `gone`, which the guard could not read'],
  ['3, the rest of a series', 'git cherry-pick --continue && git push origin main', {}, 'cannot see before it runs'],
  ['3, made from something unread', 'git switch -c new gone && git push origin new', { git: { ...ABSENT('new'), ...ABSENT('gone') } }, 'could not read what it will be made from'],
  ['3, made by nothing here', 'git merge side && git push origin gone', { git: ABSENT('gone') }, 'could not read what it will be made from'],
  ['3, made from a private one', 'git switch -c new && git push origin new', { git: { ...ABSENT('new'), [LOG]: ['.env\0', 0] } }, '.env'],
  ['3, a branch two remotes have', 'git checkout topic && git push origin topic', { git: {
    ...ABSENT('topic'), 'for-each-ref --format=%(refname) refs/remotes/*/topic': ['refs/remotes/a/topic\nrefs/remotes/b/topic\n', 0],
  } }, 'could not read what it will be made from'],
  ['3, any commit', 'git reset --hard "$SHA" && git push origin main', {}, 'may be any commit'],
  ['3, a patch', 'git am < fix.patch; git push origin main', {}, 'cannot see before it runs'],
  ['3, another remote', 'git pull upstream main && git push origin main', { git: { 'remote -v': remotes(['origin', URL], ['upstream', 'git@github.com:o/up.git']) } }, 'cannot see before it runs'],
  ['3, what it fetched', 'git fetch upstream && git merge upstream/main && git push origin main', { git: { 'remote -v': remotes(['origin', URL], ['upstream', 'git@github.com:o/up.git']) } }, 'cannot see before it runs'],
  ['3, a checked out pull request', 'gh pr checkout 7 && git push origin main', {}, 'cannot see before it runs'],
  ['3, a branch that may go elsewhere', 'git switch feature && git push', { git: { 'remote -v': remotes(['origin', HIDDEN], ['public', URL]) } }, 'another remote'],
])
quiet('3: everyday lines with nothing private in reach', [
  ['a push', 'git push'],
  ['a push', 'git push origin main'],
  ['a push', 'git push -u origin HEAD'],
  ['add, commit, push', 'git add README.md && git commit -m x && git push origin main', { git: { status: [' M README.md\0', 0] } }],
  ['merge', 'git merge --ff-only side && git push origin main'],
  ['switch', 'git switch feature && git push origin HEAD'],
  ['a new branch', 'git switch -c new && git push -u origin new', { git: { ...ABSENT('new'), 'rev-parse -q --verify refs/remotes/origin/new^{commit}': ['', 1] } }],
  ['a new tag', 'git tag v1 && git push origin v1', { git: ABSENT('v1') }],
  ['a tag from a commit', `git tag -a v1 -m one ${C} && git push origin v1`, { git: ABSENT('v1') }],
  ['a branch from the remote\'s', 'git checkout topic && git push origin topic', { git: {
    ...ABSENT('topic'), 'rev-parse -q --verify refs/remotes/origin/topic^{commit}': [`${A}\n`, 0],
    'for-each-ref --format=%(refname) refs/remotes/*/topic': ['refs/remotes/origin/topic\n', 0],
  } }],
  ['pull from where it pushes', 'git pull --rebase && git push', { git: { 'for-each-ref --format=%(upstream:remotename)': ['origin\n', 0] } }],
  ['pull from where it pushes', 'git pull origin main && git push origin main'],
  ['fetch first', 'git fetch && git push origin main'],
  ['fetch elsewhere, nothing taken', 'git fetch upstream; git push origin main'],
  ['stash around a pull', 'git stash && git pull --rebase origin main && git stash pop && git push origin main'],
  ['rebase', 'git fetch origin && git rebase origin/main && git push --force-with-lease'],
  ['a commit taken back', `git revert --no-edit ${C} && git push`],
  ['a tag', 'git tag -a v1 -m "release $X" && git push --tags'],
  ['a new branch named by the shell', 'git checkout -b "feat/$X" && git push -u origin HEAD'],
  ['tests first', 'npm test && git push'],
  ['tests, a folder, a push', `npm test && cd ${TWO} && git push origin main`],
  ['a message with git words', 'git commit -m "git merge, git reset" && git push'],
  ['a chain of folders', `cd ${REPO} && git push origin main`],
  ['a chain of folders', `cd ${REPO} && git add README.md && git commit -m x && git push`],
])
test('3: a merge is judged with the commit it names, less what the remote has', async ($, on) => {
  const s = world(on, { git: { [`rev-parse -q --verify ${C}^{commit}`]: [`${C}\n`, 0] } })
  await go($ as never, s, `git merge ${C} && git push origin main`)
  expect(s.w.argv.find(a => a.join(' ').startsWith(`git ${LOG}`))!.slice(7)).toEqual(['main', C, '--not', '--remotes=origin', '--'])
})

const UNSURE = 'may or may not have changed folder'
asks('4, 5: more than one folder possible', [
  ['4', `cd ${REPO} || cd ${TWO}; git push origin main`, {}, UNSURE],
  ['4', `false && cd ${TWO}; git push origin main`, {}, UNSURE],
  ['4', `false && cd ${TWO}; git push origin "$BRANCH"`, {}, UNSURE],
  ['4', `cd ${TWO} | cat; git push origin main`, {}, UNSURE],
  ['4', `if test -f x; then cd ${TWO}; fi; git push origin main`, {}, UNSURE],
  ['5', 'cd -P sub/.. && git push origin main', {}, 'names'],
  ['5, a link', `git -C ${REPO}/link/.. push origin main`, { git: { [`-C ${REPO} rev-parse --show-toplevel`]: [`${REPO}\n`, 0], [`-C ${REPO}/link/.. rev-parse --show-toplevel`]: ['/srv\n', 0] } }, 'a link may land'],
  ['5, not readable', 'cd /srv/gone && git push origin main', {}, 'not a folder the guard can see'],
])
quiet('4, 5: one folder', [
  ['a plain cd', `cd ${TWO} && git push origin main`],
  ['a later certain cd', `false || cd ${TWO}; cd ${REPO}; git push origin main`],
  ['a subshell', `(cd ${TWO} && ls); git push origin main`],
  ['the same place both ways', `git -C ${REPO}/docs/.. push origin main`, { git: { '-C': [`${REPO}\n`, 0] } }],
])
test('5: only git\'s own final newline is cut from the folder it names', async ($, on) => {
  const s = world(on, { top: { [REPO]: `${REPO} ` } })
  await go($ as never, s, 'git push origin main')
  const cwds = s.w.cwds.filter(d => d.startsWith(REPO))
  expect(cwds).toContain(`${REPO} `)
})

const SUBS = 'config --get-regexp ^(push\\.recursesubmodules|submodule\\.(recurse|.*\\.(url|active)))$'
asks('6: submodules sent too', [
  ['6, the option', 'git push --recurse-submodules=on-demand origin main', { git: { [SUBS]: ['submodule.lib.url x\n', 0] } }, 'submodules too'],
  ['6, the setting', 'git push origin main', { git: { [SUBS]: ['push.recursesubmodules on-demand\nsubmodule.lib.url x\n', 0] } }, 'submodules too'],
  ['6, to a private remote', 'git push --recurse-submodules=only origin main', { git: { 'remote -v': remotes(['origin', HIDDEN]), [SUBS]: ['submodule.lib.url x\n', 0] } }, 'submodules too'],
  ['6, unread', 'git push origin main', { git: { [SUBS]: 'throw' } }, 'submodules too'],
])
quiet('6: none sent', [
  ['not asked for', 'git push origin main', { git: { [SUBS]: ['submodule.lib.url x\n', 0] } }],
  ['off for this push', 'git push --no-recurse-submodules origin main', { git: { [SUBS]: ['push.recursesubmodules on-demand\nsubmodule.lib.url x\n', 0] } }],
  ['no submodule here', 'git push --recurse-submodules=on-demand origin main'],
])

asks('7, 8: other commands that push', [
  ['7', 'git send-pack git@github.com:o/p.git main', {}, 'may send commits'],
  ['7', "git submodule foreach 'git push origin main'", {}, 'git'],
  ['7', 'git for-each-repo --config=workspace.repo push origin main', {}, 'may send commits'],
  ['8', 'gh repo create o/public --public --source=. --push', {}, 'gh repo create'],
  ['8', 'git add -A && git commit -m work && gh pr create --fill', { git: { status: ['?? .env\0', 0] } }, '.env'],
  ['8', 'gh pr create --fill', { git: { [LOG]: ['.env\0', 0] } }, '.env'],
])
quiet('7, 8: and that do not', [
  ['7', "git submodule foreach 'git status'"],
  ['7', 'git submodule update --init && git maintenance run'],
  ['8, already on the remote', 'gh pr create --fill', { git: { [LOG]: ['', 0] } }],
  ['8, a branch named', 'gh pr create --head me:x --fill', { git: { [LOG]: ['.env\0', 0] } }],
  ['8', 'gh pr view 7 && gh repo view'],
])

describe('9, 11: the reads', () => {
  for (const command of ['git push origin main', 'git push --all origin', 'git merge side && git push origin main', UNREAD, 'git add -A && git push origin main']) {
    test(`\`${command}\`: every history, tree, object and policy read ignores git replace`, async ($, on) => {
      const s = world(on)
      await go($ as never, s, command)
      const reads = s.w.raw.filter(a => a.some(x => ['log', 'show', 'ls-tree', 'rev-list', 'cat-file'].includes(x)) || (a.includes('rev-parse') && a.some(x => x.includes('^{commit}'))))
      expect(reads.length).toBeGreaterThan(1)
      expect(reads.filter(a => a[1] !== '--no-replace-objects')).toEqual([])
      // A first commit's files too, whatever log.showRoot says.
      expect(reads.filter(a => a.includes('log') && !a.includes('--root'))).toEqual([])
    })
  }
})

describe('10, 45: only what the remote is known to hold now is left out', () => {
  const TRACK = 'for-each-ref --format=%(refname) %(objectname) %(symref)'
  const listed = async ($: never, s: ReturnType<typeof world>) => {
    await go($, s, 'git push origin main')
    return s.w.argv.find(a => a.join(' ').startsWith('git log --root --format= '))!.slice(7)
  }
  test('all as the remote says, its HEAD included: --remotes', async ($, on) => {
    const s = world(on, { git: { [TRACK]: [`refs/remotes/origin/HEAD ${A} refs/remotes/origin/main\nrefs/remotes/origin/main ${A} \n`, 0] } })
    expect(await listed($ as never, s)).toEqual(['main', '--not', '--remotes=origin', '--'])
  })
  test('another branch is stale: its tracking ref hides nothing', async ($, on) => {
    const s = world(on, { git: {
      [TRACK]: [`refs/remotes/origin/HEAD ${C} refs/remotes/origin/old\nrefs/remotes/origin/main ${A} \nrefs/remotes/origin/old ${C} \n`, 0],
      'ls-remote': [`${A}\trefs/heads/main\n`, 0],
    } })
    expect(await listed($ as never, s)).toEqual(['main', '--not', A, '--'])
  })
  test('the tracking refs cannot be listed: only the destination, read live', async ($, on) => {
    const s = world(on, { git: { [TRACK]: 'throw' } })
    expect(await listed($ as never, s)).toEqual(['main', '--not', A, '--'])
  })
})

asks('13, 14, 15: remotes and settings', [
  ['13', 'git push --all', { git: {
    'symbolic-ref -q HEAD': ['', 1], 'config --get remote.pushDefault': ['public\n', 0], [LOG]: ['.env\0', 0],
    'remote -v': remotes(['origin', HIDDEN], ['public', URL]),
    'for-each-ref --format=%(refname) %(objectname) %(symref)': [`refs/remotes/public/main ${A} \n`, 0],
  } }, '.env'],
  ['14', 'git push origin main && git -c remote.origin.pushurl=git@github.com:o/p.git push origin main', { git: { 'remote -v': remotes(['origin', HIDDEN]) } }, 'config for this push only'],
  ['14', 'git push origin main && git --git-dir=/x/.git push origin main', { git: { 'remote -v': remotes(['origin', HIDDEN]) } }, 'git'],
  ['15', 'sudo git push origin main', {}, 'another user or environment'],
  ['15', 'env -u HOME git push origin main', {}, '`HOME` is set'],
  ['15, a nested shell', "env GIT_DIR=/x/.git bash -c 'git push origin main'", {}, '`GIT_DIR` is set'],
  ['15, a nested shell', "sudo -u builder bash -c 'git push origin main'", {}, 'another user or environment'],
  ['15, a nested shell', "sudo sh <<'EOF'\ngit push origin main\nEOF", {}, 'another user or environment'],
  ['15, through xargs', 'echo x | env HOME=/x xargs git push origin main', {}, '`HOME` is set'],
  ['15', 'export GIT_DIR=/x/.git; git push origin main', {}, '`GIT_DIR`'],
])
quiet('15: a harmless setting', [
  ['no prompt', 'GIT_TERMINAL_PROMPT=0 git push origin main'],
  ['env', 'env LANG=C git push origin main'],
  ['no environment', 'env -i git push origin main'],
  ...['GIT_SSH_COMMAND="ssh -F x"', 'GIT_ASKPASS=/x', 'GIT_CURL_VERBOSE=1'].map((v): [string, string] => ['signing in', `${v} git push origin main`]),
])

asks('16, 20-23, 26, 25, 27: a push survives failed reads, and hits stand', [
  ['16, git cannot say where', 'git push origin main', { git: { 'rev-parse --show-toplevel': 'throw' } }, 'could not run git'],
  ['16, a hit before it', `git add .env && cd ${TWO} && git push origin main`, { git: { status: ['?? .env\0', 0], 'remote -v': [`origin\t${URL} (fetch)\norigin\t${URL} (push)\n`, 0] , 'ls-remote': 'throw' } }, '.env'],
  ['20, broken', 'git push origin main', { files: { [`${REPO}/kivna/vault.json`]: '{"priv' } }, 'kivna/vault.json'],
  ['20, a list', 'git push origin main', { files: { [`${REPO}/kivna/vault.json`]: '[]' } }, 'kivna/vault.json'],
  ['20, there but not read', 'git push origin main', { dirs: [REPO, TWO, `${REPO}/kivna/vault.json`] }, 'kivna/vault.json'],
  ['21', 'git push origin main', { git: {
    'ls-tree -d': ['', 128], 'ls-tree --full-tree refs/remotes/origin/main': HELD,
    'show refs/remotes/origin/main:kivna/vault.json': ['{"private_paths":["hush.txt"]}', 0], [LOG]: ['hush.txt\0', 0],
  } }, 'hush.txt'],
  ['22', 'git push --all origin', { git: {
    'ls-tree --full-tree refs/remotes/origin/main': HELD, 'show refs/remotes/origin/main:kivna/vault.json': ['{"private_paths":["hush.txt"]}', 0], [LOG]: ['hush.txt\0', 0],
    'for-each-ref --format=%(objectname) %(objecttype) %(*objecttype)': [`${B} commit  refs/heads/main\n`, 0],
  } }, 'hush.txt'],
  ['23', 'git push origin main', { git: {
    'log --root --full-history --format=%H': [`${C}\n${B}\n`, 0], [LOG]: ['hush.txt\0kivna/vault.json\0', 0],
    [`ls-tree --full-tree ${C}`]: HELD, [`show ${C}:kivna/vault.json`]: ['{"private_paths":["hush.txt"]}', 0],
  } }, 'hush.txt'],
  ['26, cut', 'git add -A && git commit -m x && git push origin main', { git: { status: [' M a.md\0', 0, true] } }, 'could not read which files'],
  ['26, failed', 'git add -A && git commit -m x && git push origin main', { git: { status: ['', 128] } }, 'could not read which files'],
  ['26, thrown', 'git add -A && git commit -m x && git push origin main', { git: { status: 'throw' } }, 'could not read which files'],
  ['25', 'git push origin main', { git: { [LOG]: ['notes:secret.md\0', 0] } }, 'notes:secret.md'],
  ['27', 'git push origin refs/tags/snapshot', { git: { 'rev-parse -q --verify refs/tags/snapshot^{commit}': ['', 1] } }, 'not a commit the guard can read'],
  ['27, in a set', 'git push --tags origin', { git: { 'for-each-ref --format=%(objectname) %(objecttype) %(*objecttype)': [`${C} tree \n`, 0] } }, 'not a commit'],
  ['17', 'git push origin "$SHA:refs/heads/recovery"', {}, 'shell expansion'],
  ['17', 'git push "$REMOTE" abcdef123:refs/heads/recovery', { git: { 'rev-parse -q --verify abcdef123^{commit}': ['', 1] } }, 'shell expansion'],
  ['18', 'git push origin "HEAD:$BRANCH"', { git: { 'ls-remote': ['', 128] } }, 'shell expansion'],
])

describe('F2: a push it cannot read names the private file waiting here', () => {
  for (const command of [UNREAD, 'git push origin "$(git branch --show-current)"', 'git push origin "$BRANCH"', 'sudo git push origin main', 'git push "$REMOTE" main', 'echo main | xargs git push origin']) {
    test(`\`${command}\``, async ($, on) => {
      const s = world(on, { git: { [LOG]: ['.env\0', 0] } })
      const r = await go($ as never, s, command)
      expect(s.w.asked).toHaveLength(1)
      expect(s.w.asked[0]!.header).toBe('Private path')
      expect(s.w.asked[0]!.question).toContain('It could push a private path (.env)')
      expect(r.deny).toContain('not pushed yet')
      expect(s.w.ran).toEqual([])
    })
  }
})

describe('a check that runs out of time', () => {
  // These reads have a stricter way on, and the check still finishes: the
  // tracking refs and how they map (more commits are listed), and the remote's
  // work folders (every one counts as new).
  const harmless = /^(?:config --get-all remote\.origin\.fetch|for-each-ref --format=%\(refname\) %\(objectname\) %\(symref\))/
  const NOTES = { [`${REPO}/kivna/vault.json`]: '{"vault":"~/v","work_notes":"vault"}' }
  for (const [read, listed, files] of [
    ['for-each-ref --format=%(refname) %(objectname) %(symref)', '.env', {}],
    ['ls-tree -d', '.env', {}], ['ls-tree -d', 'docs/work/old/a.md', NOTES],
  ] as [string, string, Record<string, string>][]) {
    test(`\`${read}\` times out: ${listed} still asks`, async ($, on) => {
      const s = world(on, { git: { [read]: 'throw', [LOG]: [`${listed}\0`, 0] }, files })
      expect((await go($ as never, s, 'git push origin main')).deny).toContain(listed)
      expect(s.w.ran).toEqual([])
    })
  }
  for (const command of ['git push origin main', 'git merge side && git push origin main', 'git switch -c new && git push origin new']) {
    test(`\`${command}\`: any one read that times out asks, and the push never runs`, async ($, on) => {
      const s = world(on, { git: command.includes('new') ? ABSENT('new') : {} })
      await go($ as never, s, command)
      expect(s.w.ran).toEqual([command])
      const usual = { ...s.w.git }
      const reads = [...new Set(s.w.argv.filter(a => a[0] === 'git').map(a => a.slice(1).join(' ')))].filter(a => !harmless.test(a))
      expect(reads.length).toBeGreaterThan(8)
      s.w.ran.length = 0
      for (const read of reads) {
        s.w.asked.length = 0
        s.w.git = { [read]: 'throw', ...Object.fromEntries(Object.entries(usual).filter(([k]) => k !== read)) }
        await go($ as never, s, command)
        expect([read, s.w.asked.length, s.w.ran]).toEqual([read, 1, []])
      }
    })
  }
  for (const slow of ['remote -v', 'ls-remote', 'log --root', 'rev-list --boundary', 'ls-tree --full-tree']) {
    test(`\`${slow}\` past the one deadline: asks, and nothing more is read`, async ($, on) => {
      const s = world(on, { slow: { [slow]: 31_000 } })
      await go($ as never, s, 'git merge side && git push origin main', 40_000)
      expect(s.w.asked).toHaveLength(1)
      expect(s.w.ran).toEqual([])
      expect(s.w.argv.slice(s.w.argv.findIndex(a => a.slice(1).join(' ').startsWith(slow)) + 1)).toEqual([])
    })
  }
  test('many slow reads share the deadline: no read is given time past it', async ($, on) => {
    const s = world(on, { slow: { 'ls-tree': 9_000, 'rev-parse': 9_000, 'config': 9_000 } })
    await go($ as never, s, 'git push origin main', 60_000)
    expect(s.w.asked).toHaveLength(1)
    expect(s.w.argv.length).toBeLessThan(12)
  })
})

describe('R3: every list at the tips a ref set sends', () => {
  const tags: Record<string, Reply> = { 'for-each-ref --format=%(objectname) %(objecttype) %(*objecttype)': [`${C} commit  refs/tags/v1\n${B} commit  refs/tags/v2\n`, 0], [LOG]: ['hush.txt\0', 0] }
  for (const command of ['git push origin --tags', 'git push --all origin', 'git push --mirror origin']) {
    test(`\`${command}\`: an old tip keeps it private`, async ($, on) => {
      const s = world(on, { git: { ...tags, [`ls-tree --full-tree ${C}`]: HELD, [`show ${C}:kivna/vault.json`]: ['{"private_paths":["hush.txt"]}', 0] } })
      expect((await go($ as never, s, command)).deny).toContain('hush.txt')
    })
    test(`\`${command}\`: no tip does, no question`, async ($, on) => {
      const s = world(on, { git: tags })
      await go($ as never, s, command)
      expect(s.w.ran).toEqual([command])
    })
  }
})

describe('a remote set to the address it has', () => {
  for (const [url, asks] of [[URL, false], ['git@github.com:alex/other.git', true]] as const) {
    test(`\`git remote set-url origin ${url}\` ${asks ? 'asks' : 'runs'}`, async ($, on) => {
      const s = world(on)
      await go($ as never, s, `git remote set-url origin ${url} && git push origin main`)
      expect(s.w.asked).toHaveLength(asks ? 1 : 0)
    })
  }
})

describe('C2, C4, C12: the branches the remote has now', () => {
  const both = (oid: string): Partial<W> => ({ git: { 'ls-remote': [`${A}\trefs/heads/main\n${oid}\trefs/heads/topic\n`, 0], [LOG]: ['hush.txt\0', 0],
    'for-each-ref --format=%(objectname) %(objecttype) %(*objecttype)': [`${B} commit  refs/heads/main\n${B} commit  refs/heads/topic\n`, 0] } })
  test('--all, a branch here that the remote moved on and nobody fetched: asks', async ($, on) => {
    const s = world(on, { ...both(C), missing: [C] })
    expect((await go($ as never, s, 'git push --all origin')).deny).toContain('which this clone does not have')
  })
  test('--all, its commit here: its own private list holds, untracked or not', async ($, on) => {
    const over = both(C)
    const s = world(on, { git: { ...over.git, [`ls-tree --full-tree ${C}`]: HELD, [`show ${C}:kivna/vault.json`]: ['{"private_paths":["hush.txt"]}', 0] } })
    expect((await go($ as never, s, 'git push --all origin')).deny).toContain('hush.txt')
  })
  test('a forced push over a commit that is not here: asks', async ($, on) => {
    const s = world(on, { git: { 'ls-remote': [`${C}\trefs/heads/main\n`, 0] }, missing: [C] })
    expect((await go($ as never, s, 'git push --force origin main')).deny).toContain('which this clone does not have')
  })
  test('the commits it asks about go in one read', async ($, on) => {
    const s = world(on, { git: { 'ls-remote': [`${C}\trefs/heads/main\n${'e'.repeat(40)}\trefs/heads/old\n`, 0],
      'for-each-ref --format=%(refname) %(objectname) %(symref)': [`refs/remotes/origin/main ${A} \nrefs/remotes/origin/old ${A} \n`, 0] } })
    await go($ as never, s, 'git push origin main')
    expect(s.w.argv.filter(a => a[1] === 'cat-file')).toHaveLength(1)
  })
})

describe('C1: the private lists along the way', () => {
  const list = (rev: string): Record<string, Reply> => ({ [`ls-tree --full-tree ${rev}`]: HELD, [`show ${rev}:kivna/vault.json`]: ['{"private_paths":["hush.txt"]}', 0], [LOG]: ['hush.txt\0', 0] })
  test('the commit just before the ones it sends', async ($, on) => {
    const s = world(on, { git: { ...list(C), 'rev-list': [`${B}\n-${C}\n`, 0] } })
    expect((await go($ as never, s, 'git push -u origin topic')).deny).toContain('hush.txt')
  })
  test("the remote's default branch", async ($, on) => {
    const s = world(on, { git: { ...list('refs/remotes/origin/main'), 'ls-remote': [`${A}\trefs/heads/main\n`, 0] } })
    expect((await go($ as never, s, 'git push origin HEAD:refs/heads/topic')).deny).toContain('hush.txt')
  })
  test("the default branch as the remote has it now", async ($, on) => {
    const s = world(on, { git: { ...list(C), 'ls-remote': [`${C}\trefs/heads/main\n`, 0] } })
    expect((await go($ as never, s, 'git push origin HEAD:refs/heads/topic')).deny).toContain('hush.txt')
  })
  test('F2: a push it cannot read, a file only its own branch keeps private', async ($, on) => {
    const s = world(on, { git: { ...list(C), 'for-each-ref --format=%(objectname)': [`${C}\n`, 0] } })
    expect((await go($ as never, s, UNREAD)).deny).toContain('hush.txt')
  })
  test('one file in many revisions is read once', async ($, on) => {
    const s = world(on, { git: { 'ls-tree --full-tree': HELD, show: ['{}', 0], 'rev-list': [Array.from({ length: 205 }, (_, k) => `-${k.toString(16).padStart(40, '0')}\n`).join(''), 0] } })
    await go($ as never, s, 'git push origin main')
    expect(s.w.asked).toEqual([])
    expect(s.w.argv.filter(a => a[1] === 'show')).toHaveLength(1)
  })
})

describe('C10: a yes is for what was checked', () => {
  for (const [what, change] of [
    ['a private commit came in', (w: W) => void (w.git[LOG] = ['.env\0', 0])],
    ['the push setting now sends every branch', (w: W) => void (w.git['config --get-all remote.origin.push'] = ['refs/heads/*:refs/heads/*\n', 0])],
    ['the working copy keeps another path private', (w: W) => void (w.files[`${REPO}/kivna/vault.json`] = '{"private_paths":["README.md"]}')],
    ['it cannot be read again', (w: W) => void (w.git['remote -v'] = 'throw')],
  ] as [string, (w: W) => void][]) {
    test(`${what} while the question waited: refused`, async ($, on) => {
      const s = world(on, { answer: RUN, git: { 'ls-remote': [`${C}\trefs/heads/main\n`, 0] }, missing: [C], onAsk: change })
      expect((await go($ as never, s, 'git push origin')).deny).toBe(CHANGED)
      expect(s.w.asked).toHaveLength(1)
      expect(s.w.ran).toEqual([])
    })
  }
  test('it would go to another repository while the question waited: refused', async ($, on) => {
    const s = world(on, { answer: RUN, git: { [LOG]: ['.env\0', 0] }, onAsk: w => void (w.git['remote -v'] = [REMOTES.replaceAll('lasting', 'other'), 0]) })
    expect((await go($ as never, s, 'git push origin main')).deny).toBe(CHANGED)
  })
  test('only the add asked, and the push after it now goes elsewhere: refused', async ($, on) => {
    const two = remotes(['origin', URL], ['fork', URL.replace('lasting', 'fork')])
    const s = world(on, { answer: RUN, git: { 'remote -v': two, status: ['?? .env\0', 0] }, onAsk: w => void (w.git['for-each-ref --format=%(push:remotename)'] = ['fork\n', 0]) })
    expect((await go($ as never, s, 'git add -A && git commit -m x && git push')).deny).toBe(CHANGED)
  })
  test('two pushes, and the last one now goes where the first did: refused', async ($, on) => {
    const two = remotes(['origin', URL], ['fork', URL.replace('lasting', 'fork')])
    const line = 'git push fork main && git add -A && git commit -m x && git push'
    const git = { 'remote -v': two, status: ['?? .env\0', 0] as [string, number], 'config --get push.default': ['current\n', 0] as [string, number] }
    const s = world(on, { answer: RUN, git, onAsk: w => {
      w.git['for-each-ref --format=%(push:remotename)'] = ['fork\n', 0]
      w.git['for-each-ref --format=%(push)'] = ['refs/remotes/fork/main\n', 0]
    } })
    expect((await go($ as never, s, line)).deny).toBe(CHANGED)
    expect(s.w.ran).toEqual([])
  })
  test('two pushes and nothing changed: it runs', async ($, on) => {
    const two = remotes(['origin', URL], ['fork', URL.replace('lasting', 'fork')])
    const line = 'git push fork main && git add -A && git commit -m x && git push'
    const s = world(on, { answer: RUN, git: { 'remote -v': two, status: ['?? .env\0', 0], 'config --get push.default': ['current\n', 0] } })
    await go($ as never, s, line)
    expect(s.w.ran).toEqual([line])
  })
  test('the same place, the same file: it runs', async ($, on) => {
    const s = world(on, { answer: RUN, git: { [LOG]: ['.env\0', 0] } })
    await go($ as never, s, 'git push origin main')
    expect(s.w.ran).toEqual(['git push origin main'])
  })
  test('an add too: a private file appears while it waits', async ($, on) => {
    const s = world(on, { answer: RUN, git: { status: ['?? .env\0', 0] }, onAsk: w => void (w.git.status = ['?? .env\0?? .env/x\0', 0]) })
    expect((await go($ as never, s, 'git add -A')).deny).toBe(CHANGED)
  })
  test('something ordinary came in: checked again, and it runs', async ($, on) => {
    const s = world(on, { answer: RUN, onAsk: w => void (w.git[LOG] = ['a.md\0', 0]) })
    await go($ as never, s, UNREAD)
    expect(s.w.ran).toEqual([UNREAD])
  })
})

describe('36, 37, 39, 47: the question', () => {
  const mount = ($: never, surface = 'terminal') =>
    ($ as { ui: { mount: (m: never) => Promise<{ find: (q: never) => Promise<{ text?: string } | undefined>; unmount: () => Promise<void> }> } }).ui.mount({
      plugin: 'overtone', surface, component: 'AbovePrompt', props: { hasSurvey: false, isWorking: true, maxRows: 40, bodyColumns: 200 },
    } as never)
  const sees = async ($: never, text: RegExp) => {
    const ui = await mount($)
    const hit = await ui.find({ type: 'Text', text } as never)
    await ui.unmount()
    return hit !== undefined && hit !== null
  }
  test('"Run it" at 301 s, before a late timer: refused', async ($, on) => {
    const s = world(on, { answer: RUN, onAsk: w => void (w.skew = 301_000) })
    expect((await go($ as never, s, UNREAD)).deny).toContain('no answer in 5 min')
    expect(s.w.ran).toEqual([])
  })
  test('two at once: each keeps its own evidence and its own expiry', async ($, on) => {
    const s = world(on, { answer: 'never', git: { [LOG]: ['.env\0', 0] } })
    const one = $.tool.call(bash('git push origin main') as never) as Promise<{ deny?: string }>
    await s.clock.advance(100_000)
    const two = $.tool.call(bash('git push origin HEAD') as never) as Promise<{ deny?: string }>
    await s.clock.advance(1_000)
    expect(await sees($ as never, /git push origin main/)).toBe(true)
    expect(await sees($ as never, /git push origin HEAD/)).toBe(true)
    await s.clock.advance(199_500)
    expect((await one).deny).toContain('no answer')
    // The first has expired; the second still waits, and both are drawn.
    expect(await sees($ as never, /^⚠ Expired: press Esc/)).toBe(true)
    expect(await sees($ as never, /waiting on your answer/)).toBe(true)
    await s.clock.advance(101_000)
    expect((await two).deny).toContain('no answer')
    expect(await sees($ as never, /waiting on your answer/)).toBe(false)
    expect(s.w.ran).toEqual([])
  })
  test('what the expired notice says first is Esc; why comes on its own line', () => {
    expect(EXPIRED_NOTE).toContain('did not run')
  })
})

describe('38, 40, 41, 48: the words', () => {
  test('a push it could not read is never called a private path', async ($, on) => {
    const s = world(on)
    const r = await go($ as never, s, UNREAD)
    expect(s.w.asked[0]!.question).not.toContain('private path')
    expect(s.w.asked[0]!.header).toBe("Can't tell")
    expect(r.deny).not.toContain('private paths')
    s.w.git[LOG] = ['.env\0', 0]
    await go($ as never, s, 'git push origin main')
    expect(s.w.asked[1]!.question).toContain('a private path (.env)')
    expect(s.w.asked[1]!.header).toBe('Private path')
  })
  test('a user or password in a URL is never shown or logged', async ($, on) => {
    const url = 'https://alex:hunter2@github.com/alex/lasting.git'
    const s = world(on, { git: { 'remote -v': remotes(['origin', url]), status: ['?? .env\0', 0] } })
    await go($ as never, s, 'git add -A')
    const no = await go($ as never, s, 'git push https://alex:hunter2@github.com/o/p.git main:x')
    const r = await go($ as never, s, UNREAD)
    expect(JSON.stringify([s.w.logs, s.w.asked, r, no])).not.toContain('hunter2')
    expect(s.w.asked.length).toBeGreaterThan(1)
  })
})

describe('42, 43: literal pushes beside the ones it cannot read', () => {
  for (const push of ['git push origin main', 'git push origin HEAD', 'git push', 'git push origin "$BRANCH"', 'git push origin "HEAD:$BRANCH"']) {
    test(`\`${push}\` with .env in it asks`, async ($, on) => {
      const s = world(on, { git: { [LOG]: ['.env\0', 0] } })
      await go($ as never, s, push)
      expect(s.w.asked).toHaveLength(1)
      expect(s.w.asked[0]!.options).toEqual([SAFE, RUN])
      expect(s.w.ran).toEqual([])
    })
  }
  test('what the reader notes of the steps before a push', () => {
    const last = (c: string) => parseGitOps(c, REPO, '/Users/alex').pop()!.before
    expect(last('git push')).toEqual({ named: [], from: [] })
    expect(last('git pull --rebase up main && git push')).toEqual({ named: [], from: [{ remote: 'up', merged: true }] })
    expect(last(`git cherry-pick -m 1 ${C} && git push`)).toEqual({ named: [{ name: C }], from: [], shift: 'git cherry-pick', trees: [C] })
    expect(last('git commit -m "git merge x" && git push')).toEqual({ named: [], from: [] })
  })
})
