// The guard against real git, in throwaway repositories under the system's
// temporary folder. `claude plugin test` cannot run git, so this is a script:
//
//   node mods/overtone/tests/real-git.ts          run every case
//   node mods/overtone/tests/real-git.ts --load   only load the guard, no git
//   node mods/overtone/tests/real-git.ts --time <repository>
//                                                 time it in a copy of that one
//
// It loads guard.tsx (Node 22.13 or later), answers its `$` from the real file
// system and real git, and asks it about one command a case. Nothing it asks
// about runs. `origin` is spelled as a GitHub address; what the guard would
// read from it (`git ls-remote`) comes from a bare repository beside the clone.
// Nothing leaves this machine, and your git settings are not read.
import { spawnSync } from 'node:child_process'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, statSync, symlinkSync, writeFileSync } from 'node:fs'
import { stripTypeScriptTypes } from 'node:module'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const HOOKS = join(dirname(fileURLToPath(import.meta.url)), '..', 'hooks')
const ROOT = realpathSync(mkdtempSync(join(tmpdir(), 'overtone-guard-')))
const RUN = 'Run it'
const ALWAYS = 'Always allow for this project'
const ENV = {
  PATH: process.env.PATH, HOME: ROOT, GIT_CONFIG_GLOBAL: '/dev/null', GIT_CONFIG_NOSYSTEM: '1', GIT_TERMINAL_PROMPT: '0',
  GIT_AUTHOR_NAME: 'a', GIT_AUTHOR_EMAIL: 'a@example.com', GIT_COMMITTER_NAME: 'a', GIT_COMMITTER_EMAIL: 'a@example.com',
}

// The drawing half of guard.tsx is JSX, which Node cannot read; the check is not.
async function load(): Promise<Function> {
  const source = readFileSync(join(HOOKS, 'guard.tsx'), 'utf8')
  const mark = '  // ---- the evidence: one drawing for the pane and the band'
  const at = source.indexOf(mark)
  if (at < 0) throw new Error('guard.tsx no longer has the line that starts its drawing: update real-git.ts')
  const logic = pathToFileURL(join(HOOKS, 'guard-logic.ts')).href
  const js = stripTypeScriptTypes(`${source.slice(0, at)}}\n`).replace(/from '\.\/guard-logic'/g, `from '${logic}'`)
  const file = join(ROOT, 'guard.mjs')
  writeFileSync(file, js)
  const { register } = await import(pathToFileURL(file).href)
  let hook: Function | undefined
  register((name: string, ...rest: unknown[]) => {
    if (name === 'tool.call') hook = rest[rest.length - 1] as Function
    return { catch() {} }
  }, {})
  if (!hook) throw new Error('guard.tsx registered no tool.call hook')
  return hook
}

type Repo = { dir: string; bare: string; git: (...args: string[]) => string; write: (path: string, text?: string) => void; commit: (path: string) => string }
let made = 0
function repo(): Repo {
  const dir = join(ROOT, `r${++made}`)
  const bare = join(ROOT, `github-${made}.git`)
  const run = (cwd: string, args: string[]) => {
    const r = spawnSync('git', args, { cwd, env: ENV, encoding: 'utf8' })
    if (r.status !== 0) throw new Error(`setup: git ${args.join(' ')}: ${r.stderr}`)
    return r.stdout.trim()
  }
  run(ROOT, ['init', '-q', '--bare', '-b', 'main', bare])
  run(ROOT, ['init', '-q', '-b', 'main', dir])
  const git = (...args: string[]) => run(dir, args)
  const write = (path: string, text = path) => {
    mkdirSync(dirname(join(dir, path)), { recursive: true })
    writeFileSync(join(dir, path), text)
  }
  const commit = (path: string) => {
    write(path, `${path} ${++made}`)
    git('add', '-f', path)
    git('commit', '-q', '-m', path)
    return git('rev-parse', 'HEAD')
  }
  git('remote', 'add', 'origin', `git@github.com:alex/r${made}.git`)
  return { dir, bare, git, write, commit }
}
// The branch as it stands is on the remote, and this clone knows it.
function publish(r: Repo, branch = 'main') {
  r.git('push', '-q', r.bare, `${branch}:refs/heads/${branch}`)
  r.git('update-ref', `refs/remotes/origin/${branch}`, branch)
}
// A commit that adds .env, and one that takes it out again: the tip is clean.
function secret(r: Repo): string {
  const oid = r.commit('.env')
  r.git('rm', '-q', '.env')
  r.git('commit', '-q', '-m', 'out')
  return oid
}

type Said = { asked: string; options: string[]; ran: boolean; deny: string }
async function ask(hook: Function, r: Repo, command: string, cwd = r.dir): Promise<Said> {
  const said: Said = { asked: '', options: [], ran: false, deny: '' }
  let now = Date.now()
  const store = new Map<string, unknown>()
  const $ = {
    clock: { now: async () => now, after: () => ({ cancel() {} }) },
    env: { get: async (k: string) => (k === 'HOME' ? ROOT : undefined) },
    session: { cwd: async () => cwd },
    store: {
      get: async (k: string) => store.get(k), set: async (k: string, v: unknown) => void store.set(k, v),
      delete: async (k: string) => void store.delete(k), keys: async () => [...store.keys()],
    },
    fs: {
      exists: async (p: string) => existsSync(p),
      read: async (p: string) => readFileSync(p, 'utf8'),
      stat: async (p: string) => ({ kind: statSync(p).isDirectory() ? 'dir' : 'file', realPath: realpathSync(p) }),
    },
    process: {
      run: async (argv: string[], init: { cwd?: string } = {}) => {
        const out = (stdout: string, exitCode: number) => ({ stdout, stderr: '', exitCode, isStdoutTruncated: false, isStderrTruncated: false })
        if (argv[0] !== 'git') return out(JSON.stringify({ isPrivate: false, url: `https://${argv[3]}` }), 0)
        const args = argv.slice(1).map(a => (argv.includes('ls-remote') && a.startsWith('git@github.com:') ? r.bare : a))
        const done = spawnSync('git', args, { cwd: init.cwd ?? cwd, env: ENV, encoding: 'utf8' })
        if (done.error) throw done.error
        return out(done.stdout, done.status ?? 1)
      },
    },
    ui: {
      ask: async (q: string, o: { options: string[] }) => {
        said.asked = q
        said.options = o.options
        now += 5_000
        return "Don't run it"
      },
      open: async () => ({ isPlaced: false }), close: async () => {}, invalidate() {}, log() {},
    },
  }
  const result = await hook($, { tool: 'Bash', command, tool_use_id: `t${++made}` }, async () => {
    said.ran = true
    return {}
  })
  said.deny = (result as { deny?: string })?.deny ?? ''
  return said
}

type Case = [name: string, make: () => { r: Repo; command: string; cwd?: string }, want: 'runs' | 'asks' | '.env' | 'offers']
const base = () => {
  const r = repo()
  r.commit('README.md')
  publish(r)
  return r
}
// Everyday lines, each twice: ordinary work, which runs with no question, and
// the same line with .env in what it sends, which asks and names it.
function everyday(): Case[] {
  const work = (r: Repo, isSecret: boolean) => void (isSecret ? secret(r) : r.commit('work.md'))
  const upstream = (r: Repo) => {
    r.git('config', 'branch.main.remote', 'origin')
    r.git('config', 'branch.main.merge', 'refs/heads/main')
  }
  const lines: [string, ((r: Repo, isSecret: boolean) => { command?: string; cwd?: string } | void)?][] = [
    ['git switch -c x && git push -u origin x'],
    ['git checkout -b x && git push -u origin x'],
    ['git switch -c x origin/main && git push -u origin x', (r, s) => {
      // The start is on the remote; with .env, it is on another branch here.
      if (s) work(r, true)
    }],
    ['git branch x && git push origin x'],
    ['git tag v1 && git push origin v1'],
    ['git tag -a v1 -m one && git push origin v1'],
    ['git add work.md && git commit -m work && git push origin main', (r, s) => {
      if (!s) return r.write('work.md')
      r.write('.env')
      return { command: 'git add -A && git commit -m work && git push origin main' }
    }],
    ['git pull && git push', (r, s) => { upstream(r); work(r, s) }],
    ['git pull --rebase && git push', (r, s) => { upstream(r); work(r, s) }],
    ['git push', (r, s) => { upstream(r); work(r, s) }],
    ['git push origin topic', (r, s) => {
      const tree = join(ROOT, `tree${++made}`)
      r.git('worktree', 'add', '-q', '-b', 'topic', tree)
      r.git('-C', tree, 'commit', '-q', '--allow-empty', '-m', 'topic')
      if (s) {
        writeFileSync(join(tree, '.env'), 'x')
        r.git('-C', tree, 'add', '-f', '.env')
        r.git('-C', tree, 'commit', '-q', '-m', 'env')
      }
      return { cwd: tree }
    }],
    ['git push --tags', (r, s) => { upstream(r); work(r, s); r.git('tag', 'v1') }],
    ['git push -u origin HEAD', (r, s) => { r.git('switch', '-q', '-c', 'topic'); work(r, s) }],
    ['git push -u origin topic', (r, s) => { r.git('switch', '-q', '-c', 'topic'); work(r, s) }],
    ['gh pr create --fill', (r, s) => {
      r.git('switch', '-q', '-c', 'topic')
      r.git('config', 'branch.topic.remote', 'origin')
      r.git('config', 'branch.topic.merge', 'refs/heads/topic')
      r.commit('topic.md')
      publish(r, 'topic')
      // Everything is pushed; with .env, there is more to push.
      if (s) secret(r)
    }],
    ['git fetch && git rebase origin/main && git push --force-with-lease', (r, s) => { upstream(r); work(r, s) }],
    ['git commit --amend --no-edit && git push --force-with-lease', (r, s) => {
      upstream(r)
      r.commit('first.md')
      publish(r)
      r.write(s ? '.env' : 'first.md', 'again')
      r.git('add', '-f', s ? '.env' : 'first.md')
    }],
    ['git checkout main && git merge topic && git push', (r, s) => {
      upstream(r)
      r.git('switch', '-q', '-c', 'topic')
      work(r, s)
    }],
  ]
  return lines.flatMap(([line, make]) => [false, true].map((isSecret): Case => [
    `${isSecret ? '.env: ' : ''}${line}`,
    () => {
      const r = base()
      const more = make ? make(r, isSecret) : work(r, isSecret)
      return { r, command: line, ...(more ?? {}) }
    },
    isSecret ? '.env' : 'runs',
  ]))
}

const cases: Case[] = [
  ['an ordinary commit', () => { const r = base(); r.commit('a.md'); return { r, command: 'git push origin main' } }, 'runs'],
  ['.env in the middle of the range', () => { const r = base(); secret(r); return { r, command: 'git push origin main' } }, '.env'],
  ['a tracking ref of a branch the remote no longer has does not hide it', () => {
    const r = base()
    r.git('update-ref', 'refs/remotes/origin/old', secret(r))
    return { r, command: 'git push origin main' }
  }, '.env'],
  ['nor does the symbolic HEAD that points at it', () => {
    const r = base()
    r.git('update-ref', 'refs/remotes/origin/old', secret(r))
    r.git('symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/old')
    return { r, command: 'git push origin main' }
  }, '.env'],
  ['a replace ref that hides it', () => {
    const r = base()
    const parent = r.git('rev-parse', 'HEAD')
    const bad = secret(r)
    r.git('replace', bad, r.git('commit-tree', `${parent}^{tree}`, '-p', parent, '-m', 'clean'))
    return { r, command: 'git push origin main' }
  }, '.env'],
  ['the first commit, with log.showRoot off', () => {
    const r = repo()
    r.git('config', 'log.showRoot', 'false')
    secret(r)
    return { r, command: 'git push origin main' }
  }, '.env'],
  ['a commit no branch holds, by its id', () => {
    const r = base()
    const oid = secret(r)
    r.git('reset', '-q', '--hard', 'origin/main')
    r.git('reflog', 'expire', '--expire=now', '--all')
    return { r, command: `git push origin ${oid}:refs/heads/recovery` }
  }, '.env'],
  ['the same id in a variable: asks, with no lasting choice', () => {
    const r = base()
    secret(r)
    r.git('reset', '-q', '--hard', 'origin/main')
    r.git('reflog', 'expire', '--expire=now', '--all')
    return { r, command: 'git push origin "$SHA:refs/heads/recovery"' }
  }, 'asks'],
  ['a merge that brings it', () => {
    const r = base()
    r.git('switch', '-q', '-c', 'side')
    secret(r)
    r.git('switch', '-q', 'main')
    return { r, command: 'git merge --ff-only side && git push origin main' }
  }, '.env'],
  ['a merge that brings nothing private', () => {
    const r = base()
    r.git('switch', '-q', '-c', 'side')
    r.commit('b.md')
    r.git('switch', '-q', 'main')
    return { r, command: 'git merge --ff-only side && git push origin main' }
  }, 'runs'],
  ['only the reflog still holds it: no lasting choice', () => {
    const r = base()
    secret(r)
    r.git('reset', '-q', '--hard', 'origin/main')
    return { r, command: 'git push origin "HEAD:$BRANCH"' }
  }, 'asks'],
  ['a push it cannot read, nothing private anywhere: the lasting choice', () => { const r = base(); r.commit('d.md'); return { r, command: 'git push origin "HEAD:$BRANCH"' } }, 'offers'],
  ['a tag of a file', () => {
    const r = base()
    r.git('tag', 'blob', r.git('rev-parse', 'HEAD:README.md'))
    return { r, command: 'git push origin refs/tags/blob' }
  }, 'asks'],
  ['a folder through a link', () => {
    const r = base()
    const other = base()
    mkdirSync(join(other.dir, 'sub'))
    symlinkSync(join(other.dir, 'sub'), join(r.dir, 'link'))
    return { r, command: `git -C ${r.dir}/link/.. push origin main` }
  }, 'asks'],
  ...everyday(),
  ['a branch made from one that cannot be read', () => ({ r: base(), command: 'git switch -c new gone && git push -u origin new' }), 'asks'],
  ['a source nothing in the line makes', () => ({ r: base(), command: 'git merge main && git push origin gone' }), 'asks'],
  ['a branch made from another with it', () => {
    const r = base()
    r.git('branch', 'side')
    r.git('switch', '-q', 'side')
    secret(r)
    r.git('switch', '-q', 'main')
    return { r, command: 'git switch -c new side && git push -u origin new' }
  }, '.env'],
  ['a pull when the remote has moved on', () => {
    const r = base()
    const away = join(ROOT, `away${++made}`)
    r.git('clone', '-q', r.bare, away)
    writeFileSync(join(away, 'theirs.md'), 'x')
    r.git('-C', away, 'add', 'theirs.md')
    r.git('-C', away, 'commit', '-q', '-m', 'theirs')
    r.git('-C', away, 'push', '-q', 'origin', 'main')
    r.git('config', 'branch.main.remote', 'origin')
    r.git('config', 'branch.main.merge', 'refs/heads/main')
    return { r, command: 'git pull && git push' }
  }, 'asks'],
  ['a bare repository', () => { const r = base(); return { r, command: 'git push origin main', cwd: r.bare } }, 'asks'],
]

// How long the check takes in a repository of a real size, one commit ahead.
async function time(hook: Function, from: string) {
  const r = repo()
  rmSync(r.dir, { recursive: true, force: true })
  rmSync(r.bare, { recursive: true, force: true })
  const copy = (args: string[]) => {
    const done = spawnSync('git', ['clone', '-q', '--no-hardlinks', ...args], { cwd: ROOT, env: ENV, encoding: 'utf8' })
    if (done.status !== 0) throw new Error(done.stderr)
  }
  copy(['--bare', from, r.bare])
  copy([r.bare, r.dir])
  const branch = r.git('symbolic-ref', '--short', 'HEAD')
  r.git('remote', 'set-url', 'origin', 'git@github.com:alex/big.git')
  r.commit('timing.md')
  console.log(`${r.git('rev-list', '--all', '--count')} commits, ${r.git('ls-files').split('\n').length} files`)
  for (const command of [`git push origin ${branch}`, `git merge ${branch} && git push origin ${branch}`, `git push origin "HEAD:$B"`]) {
    const took: number[] = []
    let s: Said | undefined
    for (let k = 0; k < 5; k++) {
      const at = performance.now()
      s = await ask(hook, r, command)
      took.push(Math.round(performance.now() - at))
    }
    console.log(`${command}: ${took.join(', ')} ms; ${s!.ran ? 'ran' : `asked${s!.options.includes(ALWAYS) ? ', with the lasting choice' : ''}: ${s!.asked}`}`)
  }
}

let failed = 0
try {
  const hook = await load()
  const timed = process.argv.indexOf('--time')
  if (process.argv.includes('--load')) console.log('loaded')
  else if (timed > 0) await time(hook, process.argv[timed + 1]!)
  else {
    for (const [name, make, want] of cases) {
      const { r, command, cwd } = make()
      const s = await ask(hook, r, command, cwd)
      const ok =
        want === 'runs' ? s.ran && !s.asked
        : want === 'offers' ? s.options.includes(ALWAYS)
        : !s.ran && s.options.includes(RUN) && !s.options.includes(ALWAYS) && (want === 'asks' || s.asked.includes(want))
      if (!ok) failed++
      console.log(`${ok ? 'pass' : 'FAIL'}  ${name}${ok ? '' : `\n      wanted ${want}; ${JSON.stringify(s)}`}`)
    }
    console.log(`${cases.length - failed} of ${cases.length} pass`)
  }
} finally {
  rmSync(ROOT, { recursive: true, force: true })
}
process.exit(failed ? 1 : 0)
