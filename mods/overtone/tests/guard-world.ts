// One repository on `main`, one commit ahead of a public GitHub `origin`, with
// git answered from memory: what the push and question tests run in.
import { mock } from 'claude-code/testing'
import type { On } from 'claude-code'

import { SAFE } from '../hooks/guard-logic'

export const REPO = '/Users/alex/code/app'
export const NOW = Date.parse('2026-12-24T12:00:00Z')
export const URL = 'git@github.com:alex/lasting.git'
export const A = 'a'.repeat(40)
export const B = 'b'.repeat(40)
export const LOG = 'log --root'
// A push the guard cannot read, in a repository it can name.
export const UNREAD = 'git push origin "HEAD:$BRANCH"'
export const REMOTES = `origin\t${URL} (fetch)\norigin\t${URL} (push)\n`
export type Reply = [string, number, boolean?] | 'throw'
export type W = {
  ran: string[]
  asked: { question: string; options: string[]; header: string }[]
  argv: string[][]
  cwds: string[]
  raw: string[][]
  logs: string[]
  answer: string | 'never'
  afterMs: number
  // Answers by the words after `git`, first match wins; before the defaults.
  git: Record<string, Reply>
  // How long a git read takes, by the words after `git`.
  slow: Record<string, number>
  // What happens while the question is on screen.
  onAsk: ((w: W) => void) | null
  // How far the clock reads ahead of the timers it has fired (a late timer).
  skew: number
  // The files a commit id brings to any `git log` that lists it.
  holds: Record<string, string>
  // Commits `git cat-file --batch-check` does not find here.
  missing: string[]
  files: Record<string, string>
  dirs: string[]
  real: boolean
  top: Record<string, string>
}

export function world(on: On, over: Partial<W> = {}) {
  const w: W = {
    ran: [], asked: [], argv: [], cwds: [], raw: [], logs: [], answer: SAFE, afterMs: 5_000, git: {}, files: {}, slow: {}, onAsk: null, skew: 0, holds: {}, missing: [],
    dirs: [REPO, '/Users/alex/code/two'], real: true, top: {}, ...over,
  }
  // The mock's own clock, read ahead by `skew`: a module may register each
  // hook once.
  const wrapped = ((name: string, ...rest: unknown[]) => {
    if (name === 'clock.now') return (on as never as (n: string, f: unknown) => unknown)(name, () => ({ value: clock.now() + w.skew }))
    return (on as never as (...a: unknown[]) => unknown)(name, ...rest)
  }) as never as On
  const clock = mock.clock(wrapped, { now: NOW })
  mock.env(on, { HOME: '/Users/alex' })
  mock.store(on)
  on('session.cwd', () => ({ value: REPO }))
  on('fs.exists', ($, e) => ({ value: w.dirs.includes(e.path) }))
  on('fs.stat', ($, e) => {
    if (!w.dirs.includes(e.path)) throw new Error('ENOENT')
    return { value: { kind: 'dir', size: 0, mtimeMs: 0, isLink: false, ...(w.real ? { realPath: e.path } : {}) } } as never
  })
  on('fs.read', ($, e) => {
    const text = w.files[e.path]
    if (text === undefined) throw new Error('ENOENT')
    return { value: text } as never
  })
  const defaults: Record<string, Reply> = {
    'remote -v': [REMOTES, 0],
    'status': ['', 0],
    'symbolic-ref -q HEAD': ['refs/heads/main\n', 0],
    'for-each-ref --format=%(refname) %(objectname) %(symref)': [`refs/remotes/origin/main ${A} \n`, 0],
    'for-each-ref --format=%(objectname) %(objecttype) %(*objecttype)': [`${B} commit  refs/heads/main\n`, 0],
    'ls-remote': [`${A}\trefs/heads/main\n`, 0],
    'rev-list': [`${B}\n`, 0],
    'ls-tree --full-tree': ['', 0],
    'ls-tree -d': ['', 0],
    'show': ['', 128],
    [LOG]: ['README.md\0', 0],
    'log': ['README.md\0', 0],
    'rev-parse -q --verify': [`${A}\n`, 0],
    'rev-parse --verify -q --symbolic-full-name': ['refs/heads/main\n', 0],
    'for-each-ref --format=%(push:remotename)': ['origin\n', 0],
    'for-each-ref --format=%(push)': ['refs/remotes/origin/main\n', 0],
  }
  on('process.run', async ($, e) => {
    // Reads that ignore `git replace` answer as any other; `raw` keeps the flag.
    w.raw.push([...e.argv])
    const argv = e.argv.filter(x => x !== '--no-replace-objects')
    w.argv.push(argv)
    w.cwds.push(e.init?.cwd ?? '')
    const a = argv.slice(1).join(' ')
    const out = (stdout: string, exitCode: number, cut = false) =>
      ({ value: { exitCode, stdout, stderr: '', isStdoutTruncated: cut, isStderrTruncated: false } })
    if (e.argv[0] !== 'git') {
      if (e.argv[0] !== 'gh') throw new Error('failed to start')
      const repo = e.argv[3]!
      return out(JSON.stringify({ isPrivate: repo.endsWith('/hidden'), url: `https://${repo}` }), 0)
    }
    if (a === 'rev-parse --show-toplevel' && !w.git[a]) {
      const cwd = e.init?.cwd ?? REPO
      return out(`${w.top[cwd] ?? cwd}\n`, 0)
    }
    const wait = Object.entries(w.slow).find(([k]) => a.startsWith(k))
    if (wait) await clock.sleep(wait[1])
    const brings = a.startsWith('log --root --format= ') ? Object.keys(w.holds).find(oid => argv.includes(oid)) : undefined
    if (brings) return out(w.holds[brings]!, 0)
    if (a === 'cat-file --batch-check' && !w.git[a]) {
      const oids = ((e.init as { stdin?: string } | undefined)?.stdin ?? '').split('\n').filter(Boolean)
      return out(oids.map(o => (w.missing.some(m => o.startsWith(m)) ? `${o} missing\n` : `${o.slice(0, 40)} commit 200\n`)).join(''), 0)
    }
    for (const table of [w.git, defaults]) {
      const hit = Object.entries(table).find(([k]) => a === k || a.startsWith(`${k} `))
      if (!hit) continue
      if (hit[1] === 'throw') throw new Error(`${a} timed out`)
      return out(...hit[1])
    }
    return out('', 1)
  })
  on('ui.open', () => ({ value: { isPlaced: false, reason: 'unasked' } }) as never)
  on('ui.close', () => ({ value: undefined }))
  on('ui.log', ($, e) => {
    if (e.to !== 'debug') w.logs.push(e.text)
    return { value: undefined }
  })
  on('tool.call', { tool: 'AskUserQuestion' }, async ($, e) => {
    const q = (e.questions as { question: string; header: string; options: { label: string }[] }[])[0]!
    w.asked.push({ question: q.question, options: q.options.map(o => o.label), header: q.header })
    w.onAsk?.(w)
    if (w.answer === 'never') return new Promise(() => {}) as never
    await clock.sleep(w.afterMs)
    return { result: { questions: e.questions, answers: { [q.question]: w.answer } } } as never
  })
  on('tool.call', { tool: 'Bash' }, ($, e) => {
    w.ran.push(e.command)
    return { result: { stdout: '', stderr: '', interrupted: false } } as never
  })
  on('command.register', ($, e) => ({ value: { command: e.name } }))
  on('ui.render', ($, e) => $.ui.resolve(e).Box({}))
  on('prompt.submit', ($, e) => ({ text: e.text }) as never)
  return { w, clock }
}

export const bash = (command: string) => ({ tool: 'Bash' as const, command })
export type Sim = { w: W; clock: { advance: (ms: number) => Promise<unknown> } }
export async function go($: { tool: { call: (c: never) => Promise<unknown> } }, s: Sim, command: string, ms = 5_000) {
  const call = $.tool.call(bash(command) as never)
  await s.clock.advance(ms)
  return (await call) as { deny?: string }
}
