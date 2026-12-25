// The guard against real git, in throwaway repositories under the system's
// temporary folder (TMPDIR names another). `claude plugin test` cannot run git, so this is a script:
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
      run: async (argv: string[], init: { cwd?: string; stdin?: string } = {}) => {
        const out = (stdout: string, exitCode: number) => ({ stdout, stderr: '', exitCode, isStdoutTruncated: false, isStderrTruncated: false })
        if (argv[0] !== 'git') return out(JSON.stringify({ isPrivate: false, url: `https://${argv[3]}` }), 0)
        const args = argv.slice(1).map(a => (argv.includes('ls-remote') && a.startsWith('git@github.com:') ? r.bare : a))
        const done = spawnSync('git', args, { cwd: init.cwd ?? cwd, env: ENV, encoding: 'utf8', input: init.stdin })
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

type Case = [name: string, make: () => { r: Repo; command: string; cwd?: string }, want: string]
const base = () => {
  const r = repo()
  r.commit('README.md')
  publish(r)
  return r
}
// A branch beside main, with one ordinary commit or .env on it.
function aside(r: Repo, name: string, isSecret: boolean) {
  r.git('switch', '-q', '-c', name)
  if (isSecret) secret(r)
  else r.commit(`${name}.md`)
  r.git('switch', '-q', 'main')
}
// A step stopped on a conflict, now resolved and staged, with .env or not.
function conflict(r: Repo, step: string, isSecret: boolean) {
  r.git('switch', '-q', '-c', 'topic')
  r.commit('same.md')
  r.git('switch', '-q', 'main')
  r.commit('same.md')
  publish(r)
  if (step === 'rebase') r.git('switch', '-q', 'topic')
  spawnSync('git', step === 'rebase' ? ['rebase', 'main'] : [step, 'topic'], { cwd: r.dir, env: ENV })
  r.write('same.md', 'both')
  if (isSecret) r.write('.env')
  r.git('add', '-A', '-f')
}
// kivna/vault.json, with these private paths.
const policy = (r: Repo, ...paths: string[]) => {
  r.write('kivna/vault.json', JSON.stringify({ private_paths: paths }))
  r.git('add', '-A')
  r.git('commit', '-q', '-m', `policy ${paths.join(' ')}`)
}
// Someone else's commit on a branch of the remote, not fetched here.
function theirs(r: Repo, branch: string, put: (away: string) => void) {
  const away = join(ROOT, `away${++made}`)
  r.git('clone', '-q', r.bare, away)
  r.git('-C', away, 'switch', '-q', branch)
  put(away)
  r.git('-C', away, 'add', '-A')
  r.git('-C', away, 'commit', '-q', '-m', 'theirs')
  r.git('-C', away, 'push', '-q', 'origin', branch)
}
// What an add or commit takes in, and what the same line goes on to do.
function saves(): Case[] {
  const plain = (command: string, want: string): Case => [command, () => { const r = base(); r.write('work.md'); return { r, command } }, want]
  const env = (command: string, put?: (r: Repo) => void): Case => [command, () => { const r = base(); r.write('draft.txt'); r.git('add', '-A'); r.git('commit', '-q', '-m', 'draft'); policy(r, 'hush.txt'); publish(r); put?.(r); return { r, command } }, 'hush.txt']
  return [
    plain('git add "$FILE"', 'runs'),
    plain('cd "$DIR" && git add work.md && git commit -m x', 'runs'),
    plain('git add "$FILE" && git commit -m x && git push origin main', 'asks'),
    plain('git add "$FILE" && ./deploy.sh', 'asks'),
    plain('git add "$FILE" && make -s release', 'asks'),
    plain('git add "$FILE" && python3 fix.py', 'runs'),
    plain('W=/srv/app; python3 fix.py; git -C $W add work.md && git -C $W commit -m x; swift build -c release', 'runs'),
    env('python3 fix.py; git add hush.txt && git commit -m x', r => r.write('hush.txt')),
    env('git add -A', r => r.write('hush.txt')),
    env('git mv draft.txt hush.txt && git commit -m work && git push'),
    env('git update-index --add hush.txt && git commit -m work && git push', r => r.write('hush.txt')),
    env('cp ../hush.txt . && git add -A && git commit -m work && git push'),
    env('touch hush.txt && git add -A && git commit -m work && git push'),
    ['a switch, then an add the other branch keeps private', () => {
      const r = base()
      r.git('switch', '-q', '-c', 'topic')
      policy(r, 'hush.txt')
      r.git('switch', '-q', 'main')
      r.write('hush.txt')
      return { r, command: 'git switch topic && git add -A && git commit -m work && git push origin HEAD' }
    }, 'hush.txt'],
    ['an add, then a switch to the branch that keeps it private', () => {
      const r = base()
      r.git('switch', '-q', '-c', 'topic')
      policy(r, 'hush.txt')
      r.git('switch', '-q', 'main')
      r.write('hush.txt')
      return { r, command: 'git add -A && git switch topic && git commit -m work && git push origin HEAD' }
    }, 'hush.txt'],
  ]
}
// Where the push goes and which rules hold there.
function reach(): Case[] {
  // .env only on a branch the line never names, and in the reflog.
  const elsewhere = (command: string): Case => [`.env only on another branch: ${command}`, () => {
    const r = base()
    r.git('config', 'branch.main.remote', 'origin')
    r.git('config', 'branch.main.merge', 'refs/heads/main')
    aside(r, 'other', true)
    aside(r, 'side', false)
    return { r, command }
  }, 'runs']
  const unread = (command: string): Case => [`it cannot read \`${command}\`, and names what it found`, () => {
    const r = base()
    secret(r)
    return { r, command }
  }, '.env']
  const many = (r: Repo, n: number) => {
    policy(r, 'hush.txt')
    publish(r)
    const at = r.git('rev-parse', 'HEAD')
    const refs = Array.from({ length: n }, (_, k) => k)
    for (const [cwd, prefix] of [[r.bare, 'refs/heads/b'], [r.dir, 'refs/remotes/origin/b']] as const) {
      spawnSync('git', ['update-ref', '--stdin'], { cwd, env: ENV, input: refs.map(k => `create ${prefix}${k} ${at}\n`).join('') })
    }
  }
  return [
    ...['git merge --ff-only side && git push', 'git switch side && git push', 'git switch -c x && git push -u origin HEAD', 'git tag v1 && git push origin v1'].map(elsewhere),
    ...['git push origin "HEAD:$BRANCH"', 'git push origin "$(git branch --show-current)"', 'git push origin "$BRANCH"', 'sudo git push origin main'].map(unread),
    ['a new branch that lost its rule', () => {
      const r = base()
      policy(r, 'hush.txt')
      publish(r)
      r.git('switch', '-q', '-c', 'topic')
      r.git('rm', '-q', 'kivna/vault.json')
      r.write('hush.txt')
      r.git('add', '-A')
      r.git('commit', '-q', '-m', 'work')
      return { r, command: 'git push -u origin topic' }
    }, 'hush.txt'],
    // R1: .env is ignored here and not on the remote's main.
    ...([['.env', '.env'], ['cache.log', 'runs']] as const).map(([file, want]): Case => [`a new branch from the remote's main, ${file} ignored only here`, () => {
      const r = base()
      r.write('.gitignore', `${file}\n`)
      r.git('add', '-A')
      r.git('commit', '-q', '-m', 'ignore')
      r.write(file)
      return { r, command: 'git switch -c review origin/main && git add -A && git commit -m updates && git push -u origin review' }
    }, want]),
    ['a new branch from here, .env ignored on it too', () => {
      const r = base()
      r.write('.gitignore', '.env\n')
      r.git('add', '-A')
      r.git('commit', '-q', '-m', 'ignore')
      publish(r)
      r.write('.env')
      return { r, command: 'git switch -c review && git add -A && git commit -m updates && git push -u origin review' }
    }, 'runs'],
    // R2: a folder moved onto a private name, or beside it.
    ...([['production.json', 'config/production.json'], ['notes.json', 'runs']] as const).map(([file, want]): Case => [`git mv of a folder that holds ${file}`, () => {
      const r = base()
      r.write(`drafts/${file}`)
      policy(r, 'config/production.json')
      publish(r)
      r.write(`drafts/${file}`, 'KEY=1')
      return { r, command: 'git switch -c review && git mv drafts config && git commit -am config && git push -u origin review' }
    }, want]),
    // The target folder is made by the line itself.
    ...([['production.json', 'config/drafts/production.json'], ['notes.json', 'runs']] as const).map(([file, want]): Case => [`git mv of a folder that holds ${file} into one the line makes`, () => {
      const r = base()
      r.write(`drafts/${file}`)
      policy(r, 'config/drafts/production.json')
      publish(r)
      r.write(`drafts/${file}`, 'KEY=1')
      return { r, command: 'git switch -c review && mkdir -p config && git mv drafts config && git commit -am config && git push -u origin review' }
    }, want]),
    // R3: a rule only an old tag still holds.
    ...([['hush.txt', 'hush.txt'], ['open.txt', 'runs']] as const).flatMap(([file, want]) => ['git push origin --tags', 'git push --mirror origin'].map((command): Case => [`${command}, an old tag's rule, ${file}`, () => {
      const r = base()
      policy(r, 'hush.txt')
      r.git('tag', 'v1')
      policy(r)
      publish(r)
      r.commit(file)
      r.git('tag', 'v2')
      return { r, command }
    }, want])),
    ['the default branch moved on and keeps it private, its commit here', () => {
      const r = base()
      r.git('switch', '-q', '-c', 'newer')
      policy(r, 'hush.txt')
      r.git('push', '-q', r.bare, 'newer:refs/heads/main')
      r.git('switch', '-q', '-c', 'topic', 'main')
      r.commit('hush.txt')
      return { r, command: 'git push -u origin topic' }
    }, 'hush.txt'],
    ['a push it cannot read, a file only that branch keeps private', () => {
      const r = base()
      r.git('switch', '-q', '-c', 'topic')
      policy(r, 'hush.txt')
      r.commit('hush.txt')
      r.git('switch', '-q', 'main')
      return { r, command: 'git push origin "$BRANCH"' }
    }, 'hush.txt'],
    ...([['', '.env'], ['.env\n', 'runs']] as const).map(([ignore, want]): Case => [`a copy to .env and a save, ${ignore ? 'ignored' : 'not ignored'}`, () => {
      const r = base()
      r.write('.gitignore', ignore)
      return { r, command: 'cp ../app.env .env && git add -A && git commit -m config' }
    }, want]),
    ['a remote set to the address it has', () => {
      const r = base()
      return { r, command: `git remote set-url origin ${r.git('remote', 'get-url', 'origin')} && git push origin main` }
    }, 'runs'],
    ['git rebase --empty=drop main && git push', () => { const r = base(); r.git('config', 'branch.main.remote', 'origin'); r.git('config', 'branch.main.merge', 'refs/heads/main'); return { r, command: 'git rebase --empty=drop main && git push' } }, 'runs'],
    ['a forced push over a commit that is not here', () => {
      const r = base()
      theirs(r, 'main', away => writeFileSync(join(away, 'theirs.md'), 'x'))
      r.commit('mine.md')
      return { r, command: 'git push --force origin main' }
    }, 'asks'],
    ['a configured source that is not there', () => {
      const r = base()
      r.git('config', 'remote.origin.push', 'FETCH_HEAD:refs/heads/recovery')
      return { r, command: 'git push origin' }
    }, 'asks'],
    ['every branch, one of them on the remote and never fetched', () => {
      const r = base()
      r.git('push', '-q', r.bare, 'main:refs/heads/topic')
      theirs(r, 'topic', away => { mkdirSync(join(away, 'kivna')); writeFileSync(join(away, 'kivna/vault.json'), '{"private_paths":["hush.txt"]}') })
      r.git('switch', '-q', '-c', 'topic')
      r.commit('hush.txt')
      return { r, command: 'git push --all origin' }
    }, 'asks'],
    ['205 branches on the remote, a merge', () => { const r = base(); many(r, 205); aside(r, 'side', false); return { r, command: 'git merge side && git push origin main' } }, 'runs'],
    ['205 branches on the remote, a tag', () => { const r = base(); many(r, 205); r.commit('a.md'); r.git('tag', 'v1'); return { r, command: 'git push origin v1' } }, 'runs'],
    ['205 branches here', () => {
      const r = base()
      many(r, 205)
      const at = r.commit('a.md')
      spawnSync('git', ['update-ref', '--stdin'], { cwd: r.dir, env: ENV, input: Array.from({ length: 205 }, (_, k) => `create refs/heads/b${k} ${at}\n`).join('') })
      return { r, command: 'git push --all origin' }
    }, 'runs'],
    ...['env GIT_DIR=/srv/other/.git bash -c \'git push origin main\'', 'sudo -u builder bash -c \'git push origin main\'', 'git publish'].map((command): Case => [
      command, () => ({ r: base(), command }), 'asks',
    ]),
    ['git mystery, in a repository with no public remote', () => { const r = base(); r.git('remote', 'set-url', 'origin', '/srv/plain.git'); return { r, command: 'git mystery' } }, 'runs'],
  ]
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
      // From the remote's commit, main's own .env does not go.
      work(r, s)
      if (s) return { command: 'git switch -c x main && git push -u origin x' }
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
    ['git merge --ff-only topic && git push', (r, s) => { upstream(r); aside(r, 'topic', s) }],
    ['git switch topic && git push', (r, s) => { upstream(r); aside(r, 'topic', s) }],
    ['git switch - && git push origin HEAD', (r, s) => { aside(r, 'topic', s) }],
    ['git cherry-pick topic && git push', (r, s) => {
      upstream(r)
      aside(r, 'topic', s)
      if (s) return { command: 'git cherry-pick topic~1 && git push' }
    }],
    ['git reset --hard topic && git push', (r, s) => { upstream(r); aside(r, 'topic', s) }],
    ['git revert --no-edit HEAD && git push', (r, s) => { upstream(r); work(r, s) }],
    ['git branch -M trunk && git push -u origin trunk'],
    ['git stash && git pull --rebase && git stash pop && git push', (r, s) => { upstream(r); work(r, s) }],
    ['GIT_SSH_COMMAND="ssh -i key" git push origin main'],
    ['env -i git push origin main'],
    ['git add . && git commit -m work', (r, s) => r.write(s ? '.env' : 'work.md')],
    ['git commit -am work', (r, s) => { r.write(s ? '.env' : 'work.md'); r.git('add', '-A') }],
    ['git add -A && git commit -q -m release && ./deploy.sh', (r, s) => r.write(s ? '.env' : 'work.md')],
    ['git rebase --continue', (r, s) => conflict(r, 'rebase', s)],
    ['git rebase --continue && git push --force-with-lease', (r, s) => conflict(r, 'rebase', s)],
    ['GIT_EDITOR=true git rebase --continue; git push -f origin topic', (r, s) => conflict(r, 'rebase', s)],
    ['git merge --continue && git push', (r, s) => conflict(r, 'merge', s)],
    ['git cherry-pick --continue', (r, s) => conflict(r, 'cherry-pick', s)],
    ['git mv README.md READ.md && git commit -m work && git push origin main', (r, s) => {
      if (s) return { command: 'git mv README.md .env && git commit -m work && git push origin main' }
    }],
    ['echo x > notes.md && git add -A && git commit -m cfg && git push origin main', (r, s) => {
      if (s) return { command: 'echo KEY=1 > .env && git add -A && git commit -m cfg && git push origin main' }
    }],
    ['cp README.md docs && git add . && git commit -m work && git push origin main', (r, s) => {
      mkdirSync(join(r.dir, 'docs'))
      if (s) return { command: 'cp ../.env . && git add . && git commit -m work && git push origin main' }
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
  ['the same id in a variable', () => {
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
  ['only the reflog still holds it', () => {
    const r = base()
    secret(r)
    r.git('reset', '-q', '--hard', 'origin/main')
    return { r, command: 'git push origin "HEAD:$BRANCH"' }
  }, 'asks'],
  ['a push it cannot read, nothing private anywhere', () => { const r = base(); r.commit('d.md'); return { r, command: 'git push origin "HEAD:$BRANCH"' } }, 'asks'],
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
  ...saves(),
  ...reach(),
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
    console.log(`${command}: ${took.join(', ')} ms; ${s!.ran ? 'ran' : `asked: ${s!.asked}`}`)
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
        : !s.ran && s.options.length === 2 && s.options.includes(RUN) && (want === 'asks' || s.asked.includes(want))
      if (!ok) failed++
      console.log(`${ok ? 'pass' : 'FAIL'}  ${name}${ok ? '' : `\n      wanted ${want}; ${JSON.stringify(s)}`}`)
    }
    console.log(`${cases.length - failed} of ${cases.length} pass`)
  }
} finally {
  rmSync(ROOT, { recursive: true, force: true })
}
process.exit(failed ? 1 : 0)
