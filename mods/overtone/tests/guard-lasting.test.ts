// The guard asks less (2026-12-24): add and commit open no question, a push
// the guard cannot read can be allowed for a project after a clean wider look,
// the question waits five minutes, and `/overtone guard` lists and withdraws.
import { describe, expect, test } from 'claude-code/testing'

import { ALWAYS, EXPIRED_HEAD, GUARD, RUN, SAFE } from '../hooks/guard-logic'
import { REPO, TODAY, A, B, KEY, TIPS, LOG, UNREAD, CHOICE, type Reply, type W, world, bash, go } from './guard-world'

// A commit that holds kivna/vault.json.
const HELD: Reply = [`100644 blob ${'d'.repeat(40)}\tkivna/vault.json\n`, 0]
const PRIVATE = { status: ['?? .env\0 M README.md\0', 0] as Reply }

describe('add and commit open no question', () => {
  for (const command of [
    'git add -A',
    'git add .env',
    'git commit -am wip',
    'git add -A && git commit -m wip',
    'git add -A && git status && git log --oneline && git pull --rebase',
    // The real refusals: a folder in a variable, a cd into a missing folder.
    'cd "$DIR" && git add notes.md && git commit -m x',
    'git -C "$REPO" add -A',
    'git add "$FILE"',
    'cd /work/typo && git add -A && git commit -m x',
    'git ls-files -m | xargs git add',
    'find . -name "*.md" -exec git add {} +',
    'python3 "$S/run.py"; git add -A',
  ]) {
    test(`\`${command}\` runs, no question`, async ($, on) => {
      const s = world(on, { git: { ...PRIVATE } })
      await go($ as never, s, command)
      expect(s.w.asked).toEqual([])
      expect(s.w.ran).toEqual([command])
    })
  }

  test('a real private file toward a public repo: one line names it and says a push will ask', async ($, on) => {
    const s = world(on, { git: { ...PRIVATE } })
    await go($ as never, s, 'git add -A && git commit -am wip')
    expect(s.w.logs).toHaveLength(1)
    expect(s.w.logs[0]).toContain('.env')
    expect(s.w.logs[0]).toContain('a push toward')
    expect(s.w.logs[0]).toContain('will ask')
    expect(s.w.logs[0]).toContain('github.com/alex/lasting')
  })

  test('nothing private, only "could not tell", or a private repo: no line', async ($, on) => {
    const s = world(on, { git: { ...PRIVATE } })
    await go($ as never, s, 'git add README.md')
    await go($ as never, s, 'git add "$FILE"')
    s.w.git['remote -v'] = ['origin\tgit@github.com:alex/hidden.git (fetch)\norigin\tgit@github.com:alex/hidden.git (push)\n', 0]
    await go($ as never, s, 'git add -A')
    expect(s.w.logs).toEqual([])
    expect(s.w.ran).toHaveLength(3)
  })

  for (const command of [
    'git add -A && git commit -m wip && git push origin main',
    'git add .env; git push --dry-run',
    'git add -A && git push origin --delete old',
    'git add -A && git $VERB',
    'git add -A && $CMD',
    'git add -A && eval "$NEXT"',
    'git add -A && git send-pack origin main',
    "git add -A && git submodule foreach 'git push'",
    'git add -A && git rebase --exec "./x" main',
    'git add -A && git bisect run ./x',
    'git add -A && git mystery',
  ]) {
    test(`\`${command}\`: a push, or a git step it cannot call local: the add still asks`, async ($, on) => {
      const s = world(on, { git: { ...PRIVATE } })
      const r = await go($ as never, s, command)
      expect(s.w.asked).toHaveLength(1)
      expect(s.w.asked[0]!.options).toEqual([SAFE, RUN])
      expect(r.deny).toContain('.env')
      expect(s.w.ran).toEqual([])
      expect(s.w.logs).toEqual([])
    })
  }

  test('a file in a vault inside the repo, added with only a line, still asks at the push', async ($, on) => {
    const s = world(on, { files: { [`${REPO}/kivna/vault.json`]: JSON.stringify({ vault: `${REPO}/notes` }) } })
    await go($ as never, s, 'git add notes/a.md')
    expect(s.w.ran).toHaveLength(1)
    s.w.git['log'] = ['notes/a.md\0', 0]
    const r = await go($ as never, s, 'git push origin main')
    expect(r.deny).toContain('notes/a.md')
    expect(s.w.asked[0]!.options).toEqual([SAFE, RUN])
  })
})

describe('Always allow for this project', () => {
  test('offered on a push it could not read, in a named repo with a clean look; choosing it runs once and is kept', async ($, on) => {
    const s = world(on, { answer: ALWAYS })
    await go($ as never, s, UNREAD)
    expect(ALWAYS).toBe('Always allow for this project')
    expect(s.w.asked[0]!.options).toEqual([SAFE, RUN, ALWAYS])
    expect(s.w.ran).toEqual([UNREAD])
    // Next time: no question, after the look is made again.
    const before = s.w.argv.length
    await go($ as never, s, UNREAD)
    expect(s.w.asked).toHaveLength(1)
    expect(s.w.ran).toEqual([UNREAD, UNREAD])
    const again = s.w.argv.slice(before).map(a => a.join(' '))
    expect(again.some(a => a.startsWith('git log --root') && a.endsWith('HEAD --not --remotes=origin --'))).toBe(true)
  })

  test('the look lists branches, tags and HEAD, merges included, less what the remote has', async ($, on) => {
    // Readable refs, unreadable reason (the remote moved): no wider than asked.
    const s = world(on, { git: { 'ls-remote': [`${'c'.repeat(40)}\trefs/heads/main\n`, 0] } })
    await go($ as never, s, 'git push origin main')
    const look = s.w.argv.find(a => a[2] === '--root')!
    // Tracking refs that are not what the remote has are not trusted: nothing left out.
    expect(look).toEqual(['git', 'log', '--root', '--format=', '--name-only', '-z', '--diff-merges=separate', '--branches', '--tags', 'HEAD', 'main', '--'])
    expect(s.w.asked[0]!.options).toContain(ALWAYS)
  })

  test('"Run it" on the same dialog keeps nothing', async ($, on) => {
    const s = world(on, { answer: RUN })
    await go($ as never, s, UNREAD)
    await go($ as never, s, UNREAD)
    expect(s.w.asked).toHaveLength(2)
    expect(s.w.ran).toHaveLength(2)
  })

  test('typed ahead: refused, nothing kept', async ($, on) => {
    const s = world(on, { answer: ALWAYS, afterMs: 100 })
    const r = await go($ as never, s, UNREAD, 100)
    expect(r.deny).toContain('typed-ahead')
    s.w.answer = SAFE
    s.w.afterMs = 5_000
    await go($ as never, s, UNREAD)
    expect(s.w.asked).toHaveLength(2)
    expect(s.w.ran).toEqual([])
  })

  test('typed under Other where it was not offered: refused', async ($, on) => {
    const s = world(on, { answer: ALWAYS, git: { [LOG]: ['.env\0', 0] } })
    const r = await go($ as never, s, UNREAD)
    expect(s.w.asked[0]!.options).toEqual([SAFE, RUN])
    expect(r.deny).toContain('did not run')
    expect(s.w.ran).toEqual([])
  })

  const dirty: [string, Partial<W>][] = [
    ['.env in an unpublished commit', { git: { [LOG]: ['a.md\0.env\0', 0] } }],
    ['a file under a repo private path', {
      files: { [`${REPO}/kivna/vault.json`]: '{"private_paths":["secret/"]}' }, git: { [LOG]: ['secret/x\0', 0] },
    }],
    ["a private path only another branch's copy names", {
      git: { [`ls-tree --full-tree ${B}`]: HELD, [`show ${B}:kivna/vault.json`]: ['{"private_paths":["hush.txt"]}', 0], [LOG]: ['hush.txt\0', 0] },
    }],
    ["a private path only the remote's copy names", {
      git: { [`ls-tree --full-tree ${A}`]: HELD, [`show ${A}:kivna/vault.json`]: ['{"private_paths":["hush.txt"]}', 0], [LOG]: ['hush.txt\0', 0] },
    }],
    ['a new work folder', {
      files: { [`${REPO}/kivna/vault.json`]: '{"vault":"~/v","work_notes":"vault"}' }, git: { [LOG]: ['docs/work/fresh/x.md\0', 0] },
    }],
    ['a policy file it cannot read', { git: { [`ls-tree --full-tree ${B}`]: HELD, [`show ${B}:kivna/vault.json`]: 'throw' } }],
    ['a policy file that is broken', { files: { [`${REPO}/kivna/vault.json`]: '{"private_paths":' } }],
    ['the listing fails', { git: { [LOG]: ['', 128] } }],
    ['the listing is cut', { git: { [LOG]: ['README.md\0', 0, true] } }],
    ['the listing times out', { git: { [LOG]: 'throw' } }],
    ['the refs cannot be listed', { git: { [TIPS]: ['', 128] } }],
    ['a tag that is no commit', { git: { [TIPS]: [`${B} blob   refs/tags/odd\n`, 0] } }],
    ['the commits cannot be listed', { git: { 'rev-list': ['', 0, true] } }],
    ['more ref tips than it reads', {
      git: {
        [TIPS]: [Array.from({ length: 205 }, (_, i) => `${i.toString(16).padStart(40, '0')} commit   refs/heads/b${i}\n`).join(''), 0],
        'rev-list': [Array.from({ length: 205 }, (_, i) => `${i.toString(16).padStart(40, '0')}\n`).join(''), 0],
      },
    }],
    ['a submodule, whose repository the push can send too', { git: { 'config --get-regexp': ['submodule.lib.url x\n', 0] } }],
    ['the folder cannot be named for certain', { real: false }],
  ]
  for (const [what, over] of dirty) {
    test(`${what}: no third option, and a stored choice does not pass it`, async ($, on) => {
      const s = world(on, over, { [KEY]: CHOICE })
      const r = await go($ as never, s, UNREAD)
      expect(s.w.asked).toHaveLength(1)
      expect(s.w.asked[0]!.options).toEqual([SAFE, RUN])
      expect(r.deny).toBeDefined()
      expect(s.w.ran).toEqual([])
    })
  }

  test('the destination is not known, so every work folder is new, one its branches have included', async ($, on) => {
    const s = world(on, {
      files: { [`${REPO}/kivna/vault.json`]: '{"vault":"~/v","work_notes":"vault"}' },
      git: { [LOG]: ['docs/work/old/x.md\0', 0], 'ls-tree -d': ['docs/work/old\0', 0] },
    })
    await go($ as never, s, UNREAD)
    expect(s.w.asked[0]!.options).not.toContain(ALWAYS)
  })

  test('a named private file in the push always asks and never offers it', async ($, on) => {
    const s = world(on, { git: { log: ['.env\0', 0], [LOG]: ['README.md\0', 0] } }, { [KEY]: CHOICE })
    await go($ as never, s, 'git push origin main')
    expect(s.w.asked[0]!.options).toEqual([SAFE, RUN])
    expect(s.w.ran).toEqual([])
  })

  for (const command of [
    'cd "$DIR" && git push origin main',
    'git -C "$REPO" push',
    'cd /work/typo && git push origin main',
    // Another repository, its own config, or arguments nobody can list.
    'git --git-dir=/x/.git push origin "$BRANCH"',
    'GIT_DIR=/x/.git git push origin "$BRANCH"',
    'git -c remote.origin.url=y push origin "$BRANCH"',
    'sudo git push origin "$BRANCH"',
    'echo main | xargs git push origin',
    'echo main | xargs -I{} git push origin {}',
    'git subtree push -P docs origin main',
    'git push --recurse-submodules=on-demand origin "$BRANCH"',
    'git $VERB origin main',
    // Commits or refs this line makes, which no look made before it can list.
    'git add a.md && git commit -m x && git push origin "$BRANCH"',
    'git merge side && git push origin "$BRANCH"',
    'git remote set-url origin git@github.com:o/r.git && git push origin "$BRANCH"',
    `cd ${REPO} || cd /Users/alex/code/two; git push origin "$BRANCH"`,
  ]) {
    test(`\`${command}\`: always asks, no lasting choice, stored or not`, async ($, on) => {
      const s = world(on, {}, { [KEY]: CHOICE, 'guard-always:/Users/alex/code/two': CHOICE })
      await go($ as never, s, command)
      expect(s.w.asked).toHaveLength(1)
      expect(s.w.asked[0]!.options).toEqual([SAFE, RUN])
      expect(s.w.ran).toEqual([])
    })
  }

  test('git unreachable: a push it cannot read asks, never the third option', async ($, on) => {
    const s = world(on, { git: { 'rev-parse --show-toplevel': 'throw' } }, { [KEY]: CHOICE })
    await go($ as never, s, UNREAD)
    expect(s.w.asked[0]!.options).toEqual([SAFE, RUN])
  })

  test('an unreadable destination: the look leaves nothing out and takes every ref', async ($, on) => {
    const s = world(on)
    await go($ as never, s, 'git push "$REMOTE" main')
    const look = s.w.argv.find(a => a[2] === '--root')!
    expect(look.slice(7)).toEqual(['--all', '--reflog', 'HEAD', 'main', '--'])
    expect(s.w.asked[0]!.options).toContain(ALWAYS)
  })

  test('two projects in one line: no single project to allow, so it is not offered', async ($, on) => {
    const s = world(on)
    await go($ as never, s, 'git push origin "HEAD:$B"; git -C /Users/alex/code/two push origin "HEAD:$B"')
    expect(s.w.asked[0]!.options).toEqual([SAFE, RUN])
  })

  test('a stored value that is no date is no choice', async ($, on) => {
    const s = world(on, {}, { [KEY]: { yes: true } })
    await go($ as never, s, UNREAD)
    expect(s.w.asked).toHaveLength(1)
    expect(s.w.ran).toEqual([])
  })

  test('a store that cannot be read is no choice', async ($, on) => {
    const s = world(on, {}, null)
    await go($ as never, s, UNREAD)
    expect(s.w.asked).toHaveLength(1)
    expect(s.w.ran).toEqual([])
  })

  test('another project is not covered', async ($, on) => {
    const s = world(on, {}, { 'guard-always:/Users/alex/code/two': CHOICE })
    await go($ as never, s, UNREAD)
    expect(s.w.asked).toHaveLength(1)
  })
})

describe('/overtone guard', () => {
  const run = ($: { command: { run: (c: never) => Promise<{ text: string }> } }, args: string) =>
    $.command.run({ command: 'overtone', args, origin: { kind: 'composer' }, presentation: { isFullscreen: false, columns: 100 } } as never)
  const TWO = {
    [KEY]: CHOICE, 'guard-failures': 3,
    'guard-always:/srv/app': { ...CHOICE, date: '2026-12-01' }, 'guard-always:/srv/other': { ...CHOICE, date: '2026-11-02' },
  }

  test('lists each project with its date', async ($, on) => {
    world(on, {}, TWO)
    const { text } = await run($ as never, 'guard')
    expect(text).toContain(`${REPO} · ${TODAY}`)
    expect(text).toContain('/srv/other · 2026-11-02')
    expect(text).not.toContain('guard-failures')
  })

  test('none: says so', async ($, on) => {
    world(on)
    expect((await run($ as never, ' guard ')).text).toContain('No project')
  })

  test('forget by path, by ~/ path, or by a name only one has; the question comes back', async ($, on) => {
    const s = world(on, {}, TWO)
    expect((await run($ as never, 'guard forget other')).text).toContain('/srv/other')
    expect((await run($ as never, 'guard forget ~/code/app/')).text).toContain(REPO)
    const { text } = await run($ as never, 'guard')
    expect(text).toContain('/srv/app')
    expect(text).not.toContain('/srv/other')
    expect(text).not.toContain(REPO)
    await go($ as never, s, UNREAD)
    expect(s.w.asked).toHaveLength(1)
  })

  test('a name two share, no match, or no name: says so and withdraws nothing', async ($, on) => {
    world(on, {}, TWO)
    const both = (await run($ as never, 'guard forget app')).text
    expect(both).toContain(REPO)
    expect(both).toContain('/srv/app')
    expect((await run($ as never, 'guard forget nope')).text).toContain('nope')
    expect((await run($ as never, 'guard forget')).text).toContain('/overtone guard forget <project>')
    expect((await run($ as never, 'guard')).text.match(/ · /g)).toHaveLength(3)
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
})
