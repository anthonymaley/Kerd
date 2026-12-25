// overtone guard (idea 5): before Claude runs a Bash command that stages,
// commits or pushes a private path toward a public repo, or a push the guard
// cannot read, show the evidence and ask. The decision is the engine's own
// dialog ($.ui.ask: it takes the keyboard at any width, in tmux too); the
// evidence is a pane where one is placed, else the band above the prompt.
//
// Contract:
// - Observe, then ask. A command with no private path passes untouched,
//   `next(e)`, the same object.
// - An add or commit asks when a private file is found. When the guard only
//   cannot tell, it runs with no question: it stays on this computer. If its
//   line also pushes, or runs a program that looks as if it publishes
//   (mayPublish: `./deploy.sh`), not being able to tell asks too; beside any
//   other program it does not know, only when a private file may go in
//   (opensQuestion).
// - A push asks when it holds a private path or when any read of it fails,
//   whatever failed (observe, unreadPush). Only a command with no push it can
//   see fails OPEN: that is logged to the debug log and counted in $.store
//   `guard-failures`, never toasted.
// - Every read is made before the command runs, under one deadline for the
//   line (LINE_MS). What the line's own steps change (Steps) is read from the
//   source and destination it names, or asks.
// - After a yes the same reads are made again (stillStands), and anything the
//   person was not asked about refuses. A change in the moment between that and git's
//   own start is not seen.
// - Fail CLOSED on the decision: dismissal, no answer in 5 minutes, an error in
//   the dialog, or an interrupt refuses, and the deny tells Claude what to do.
//   Plugins have no call that closes a `$.ui.ask`, so after a timeout the
//   dialog may stay on screen; its late answer is ignored and runs nothing.
//   Its own text says so, and the pane or band does until the next prompt or
//   guard question. The
//   host allows the wait: a hook's time stands still while `$.ui.ask` is in
//   flight (HookBudget; a live 300 s wait on 2.1.358 used 6 ms of it).
// - `next(e)` is called in one place, once, after every check. A failure
//   before it is the guard's; once it is entered, `.catch` never calls it
//   again (the call's own result or rejection stands).
// - `$` never goes into a closure: the timer's callback and every render
//   hook use their own.
// - The private-path list is GUARD, at the top of guard-logic.ts.
//
// Not seen: a GitHub address behind an SSH alias or a git URL shorthand, any
// other host, a repository made public within five minutes (`seen`), a script
// or shell alias that pushes by itself, and a private file made earlier in the
// same line by a program the guard cannot read.
//
// Module state: `holds` (each waiting question's evidence, by its own id),
// `expired` (the questions nobody answered, while their dialogs may linger),
// `asking` (commands that hold a push, or wait on the dialog or its decision), `entered` (calls whose `next`
// was entered and did not settle cleanly) and `seen` (what GitHub said about
// each remote URL, and when). A reload drops them; a wait in flight
// still ends in its own hook.

import type { Elements, EngineInterface, Register, RenderSurface } from 'claude-code'

import {
  CHANGED,
  EXPIRED_HEAD,
  EXPIRED_NOTE,
  GH_WAIT_MS,
  GUARD,
  LATE_NOTE,
  PUSH_DST,
  RUN,
  SAFE,
  STATUS_UNREAD,
  aliasKey,
  assess,
  decide,
  denyMessage,
  destinationBase,
  destinationCandidates,
  evidence,
  expandHome,
  ghFailure,
  githubRepo,
  hasExpansion,
  header,
  heldNow,
  heldRange,
  liveCheck,
  liveSource,
  lostPush,
  needsPushConfig,
  onlyRemote,
  parseGitOps,
  publicRemotes,
  pushPlan,
  pushRemoteName,
  question,
  readVault,
  refSetStaleWhy,
  remotePushUrls,
  scrub,
  sendsFetched,
  sendsSubmodules,
  shortDestination,
  sourceDestination,
  stagesIgnored,
  trackingSources,
  unbasedDestination,
  vaultFrom,
  waitText,
  writtenDestination,
  type Aliases,
  type Evidence,
  type Finding,
  type GitOp,
  type LiveRead,
  type Outcome,
  type PushConfig,
  type PushPlan,
  type PushTarget,
  type RepoFacts,
  type Spec,
  type VaultFacts,
  type VaultRead,
  type Visibility,
  toAsk,
} from './guard-logic'

export const PANE_ID = 'overtone-guard'
const FAILURES_KEY = 'guard-failures'
const MAX_ROWS = 6
// One git read, and every read a command line needs together: what is not read
// by then counts as unread.
const READ_MS = 10_000
const LINE_MS = 30_000

type Hold = Evidence & { where: 'pane' | 'band' }
const holds = new Map<string, Hold>()
// The questions nobody answered, each by its own id, while its dialog may
// still be on screen.
const expired = new Map<string, { command: string; where: 'pane' | 'band' }>()
let questions = 0
// usage.tsx drops the notice at the next prompt (the engine takes one
// unmatched prompt.submit hook per plugin): whether there was one to redraw.
export const dropExpired = (): boolean => {
  const was = expired.size > 0 && !holds.size
  expired.clear()
  return was
}
const asking = new Set<string>()
const entered = new Set<string>()
// Definite answers only: a failed ask is asked again next time. 'public' is
// kept for the session (it only ever asks more). 'private' is kept for
// PRIVATE_MS, so a repo made public mid-session is guarded again within
// five minutes. Accepted residual: for up to those five minutes such a repo
// passes as private and can take private paths unguarded.
const seen = new Map<string, { said: 'public' | 'private'; at: number }>()
const PRIVATE_MS = 5 * 60_000


const WORK_ROOT = GUARD.newWorkFolders.root
// `git ls-tree -z` output: NUL-separated, so a name git would quote
// (`docs/work/é`) comes through as written.
const slugsFrom = (lsTree: string): string[] =>
  lsTree
    .split('\0')
    .filter(Boolean)
    .map(p => p.slice(WORK_ROOT.length).split('/')[0] ?? '')

// `gh` may not be on the hook's PATH: the usual installs, in order.
const GH = ['gh', '/opt/homebrew/bin/gh', '/usr/local/bin/gh']

// What GitHub says about each URL, from `seen` or `gh repo view`. A URL gh
// could not answer for (none installed, offline, not signed in, a cut or
// unreadable answer) is left out: the guard could not confirm it private.
// One GitHub did not answer in time reads 'slow' (unconfirmed, never kept),
// so the words can say why.
// The host is named (`github.com/o/r`) so GH_HOST cannot send the question
// elsewhere, and an answer counts only when its url is that repo's.
async function askGithub($: EngineInterface, until: number, urls: readonly string[]): Promise<Visibility> {
  const now = await $.clock.now()
  const slow = new Set<string>()
  for (const url of urls) {
    const repo = githubRepo(url)
    const known = seen.get(url)
    if (known && (known.said === 'public' || now - known.at < PRIVATE_MS)) continue
    seen.delete(url) // an expired 'private' is unconfirmed until gh answers again
    if (repo === null) continue
    for (const gh of GH) {
      let r: Awaited<ReturnType<EngineInterface['process']['run']>>
      const asked = await $.clock.now()
      if (asked >= until) break
      try {
        r = await $.process.run([gh, 'repo', 'view', `github.com/${repo}`, '--json', 'isPrivate,url'], {
          timeoutMs: Math.min(GH_WAIT_MS, until - asked),
        })
      } catch (err) {
        const why = ghFailure(err instanceof Error ? err.message : String(err), (await $.clock.now()) - asked)
        if (why === 'absent') continue // not at this path: try the next
        if (why === 'timeout') slow.add(url)
        break // gh ran: another path is the same gh, so stop, unconfirmed
      }
      if (r.exitCode === 127) continue // a shell's "command not found": try the next
      try {
        const answer: unknown = r.exitCode === 0 && !r.isStdoutTruncated ? JSON.parse(r.stdout) : undefined
        const { isPrivate, url: said } = (answer ?? {}) as { isPrivate?: unknown; url?: unknown }
        const same = typeof said === 'string' && said.toLowerCase() === `https://github.com/${repo}`.toLowerCase()
        if (same && typeof isPrivate === 'boolean') seen.set(url, { said: isPrivate ? 'private' : 'public', at: now })
      } catch {
        // unreadable: unconfirmed
      }
      break
    }
  }
  return new Map<string, 'public' | 'private' | 'slow'>([
    ...[...seen].map(([url, v]) => [url, v.said] as const),
    ...[...slow].map(url => [url, 'slow'] as const),
  ])
}

// The vault as kivna/vault.json and the person's vault_path setting say,
// plus where each path really lands when it is a link (a vault reached by its
// link and by its target is one vault).
async function resolveVault(
  $: EngineInterface,
  reads: readonly VaultRead[],
  own: string,
  home: string | undefined,
): Promise<VaultFacts> {
  const facts = vaultFrom(reads, own)
  const landed = async (list: readonly string[]) => {
    const out = [...list]
    for (const p of list) {
      try {
        const real = (await $.fs.stat(expandHome(p, home), { resolve: true }))?.realPath
        if (real && !out.includes(real)) out.push(real)
      } catch {
        // not there, or no file access: the path as written still counts
      }
    }
    return out
  }
  return { ...facts, paths: await landed(facts.paths), own: await landed(facts.own) }
}

// Each pathspec with where it lands when a folder on its way is a link, so a
// vault named by its target still catches a path spelled through the link.
// Only when there is a vault to compare with.
async function landSpecs($: EngineInterface, op: GitOp, vault: VaultFacts): Promise<GitOp> {
  if (!vault.paths.length && !vault.own.length) return op
  const specs: Spec[] = []
  for (const s of op.specs) {
    if (s.unreadable || s.raw.startsWith(GUARD.notesPrefix) || !s.abs.startsWith('/')) {
      specs.push(s)
      continue
    }
    const cut = s.abs.lastIndexOf('/')
    const dir = cut <= 0 ? '/' : s.abs.slice(0, cut)
    try {
      const real = (await $.fs.stat(dir, { resolve: true }))?.realPath
      const landed = real ? `${real.replace(/\/$/, '')}/${s.abs.slice(cut + 1)}` : undefined
      specs.push(landed && landed !== s.abs ? { ...s, real: landed } : s)
    } catch {
      specs.push(s)
    }
  }
  return { ...op, specs }
}

// What a kivna/vault.json file says: null only when it is not there; there
// but not read: 'unreadable', which asks at a push.
async function readVaultFile($: EngineInterface, path: string): Promise<VaultRead> {
  try {
    return readVault(await $.fs.read(path))
  } catch {
    try {
      return (await $.fs.exists(path)) ? 'unreadable' : null
    } catch {
      return 'unreadable'
    }
  }
}

type Read = { exitCode: number; stdout: string }

// Every git read: from `cwd`, within the line's one deadline (`until`). null:
// it failed to start, was cut, timed out or came after the deadline, so
// nothing it said counts. `--no-replace-objects`: a `git replace` object
// changes what git shows here, never what a push sends.
async function git($: EngineInterface, until: number, cwd: string, argv: readonly string[], stdin?: string): Promise<Read | null> {
  try {
    const left = until - (await $.clock.now())
    if (left <= 0) return null
    const r = await $.process.run(['git', '--no-replace-objects', ...argv], {
      cwd,
      timeoutMs: Math.min(READ_MS, left),
      ...(stdin === undefined ? {} : { stdin }),
    })
    return r.isStdoutTruncated || (await $.clock.now()) > until ? null : { exitCode: r.exitCode, stdout: r.stdout }
  } catch {
    return null
  }
}
// What a read printed, when git also said it went well.
const said = (r: Read | null): string | null => (r?.exitCode === 0 ? r.stdout : null)
const rows = (text: string): string[] => text.split('\n').map(l => l.trim()).filter(Boolean)

// The git ops in a command, with its git aliases read (`git config --get
// alias.<name>` where git runs): parse, read the aliases it names, parse
// again, a few rounds for an alias of an alias. An alias whose read fails
// (or an answer git gives for neither set nor unset) stays unread, and its op
// asks as it stands.
async function readOps($: EngineInterface, until: number, command: string, cwd: string, home: string | undefined): Promise<GitOp[]> {
  const aliases = new Map<string, string | null>()
  // Where git runs a shell alias from: the top of the work tree it is in.
  const tops = new Map<string, string>()
  const tried = new Set<string>()
  let ops = parseGitOps(command, cwd, home, aliases, tops)
  for (let round = 0; round < 4; round++) {
    const want = ops.filter(o => o.alias !== undefined && !tried.has(aliasKey(o.cwd, o.alias)))
    if (!want.length) break
    for (const o of want) {
      const key = aliasKey(o.cwd, o.alias!)
      if (tried.has(key)) continue
      tried.add(key)
      const r = await git($, until, o.cwd, ['config', '--get', `alias.${o.alias}`])
      if (r?.exitCode === 1) aliases.set(key, null)
      if (r?.exitCode !== 0) continue
      const value = r.stdout.trim()
      aliases.set(key, value)
      // A shell alias runs from the top of the work tree, not where git was
      // run. No top read (not a work tree, a bare repo, a failure) leaves the
      // key out, and the alias asks.
      const top = value.startsWith('!') ? said(await git($, until, o.cwd, ['rev-parse', '--show-toplevel']))?.replace(/\n$/, '') : undefined
      if (top?.startsWith('/')) tops.set(key, top)
    }
    ops = parseGitOps(command, cwd, home, aliases as Aliases, tops)
  }
  return ops
}

const REFUSED_IN_CATCH =
  'overtone guard: did not run this command: the guard failed while waiting on the person. ' +
  'It may stage, commit or push a private path toward a public repo. Stage files by name, never the private path, ' +
  'and ask the person how they want it done.'

// What `git ls-remote <url> <patterns>` says now, by ref name; undefined when
// it could not be read (never a partial answer).
async function liveRefs($: EngineInterface, until: number, root: string, url: string, patterns: readonly string[]): Promise<Map<string, string> | undefined> {
  const ls = said(await git($, until, root, ['ls-remote', url, ...patterns]))
  if (ls === null) return undefined
  const refs = new Map<string, string>()
  for (const line of ls.split('\n')) {
    const [oid, ref] = line.split('\t')
    if (oid && ref) refs.set(ref.trim(), oid.trim())
  }
  return refs
}

// Which of these reads' live commits this clone has (`here`), in one read;
// failed, all of them are `unchecked` (liveCheck).
async function liveHere($: EngineInterface, until: number, root: string, reads: readonly LiveRead[]) {
  const oids = [...new Set(reads.flatMap(r => r.live.filter((o): o is string => typeof o === 'string' && o !== r.tracking)))]
  if (!oids.length) return { here: new Set<string>(), unchecked: new Set<string>() }
  const r = said(await git($, until, root, ['cat-file', '--batch-check'], oids.map(o => `${o}^{commit}\n`).join('')))
  const answers = r === null ? [] : rows(r)
  if (answers.length !== oids.length) return { here: new Set<string>(), unchecked: new Set(oids) }
  return { here: new Set(oids.filter((_, k) => / commit \d+$/.test(answers[k]!))), unchecked: new Set<string>() }
}

// Every tracking ref of a remote, with what each push URL of it has now
// (`said`: each URL's whole answer), or why that cannot be read. `main`: the
// one that stands for the remote's default branch. No tracking refs: nothing
// read, nothing to leave out.
type Tracking = { reads: LiveRead[]; said: (Map<string, string> | undefined)[]; main?: string }
async function readTracking(
  $: EngineInterface,
  until: number,
  root: string,
  remote: string,
  urls: readonly string[],
  also: readonly string[],
): Promise<Tracking | { why: string }> {
  const prefix = `refs/remotes/${remote}/`
  const unlisted = "the guard could not list this clone's tracking refs for the remote, so it cannot tell what the push republishes"
  const list = said(await git($, until, root, ['for-each-ref', '--format=%(refname) %(objectname) %(symref)', prefix]))
  if (list === null) return { why: unlisted }
  const reads: LiveRead[] = []
  let main: string | undefined
  for (const line of rows(list)) {
    const [ref, oid, symref] = line.split(' ')
    if (!ref || !oid || !ref.startsWith(prefix)) return { why: unlisted }
    // `origin/HEAD` and the like: the ref it points at is read as itself.
    if (symref) {
      if (ref === `${prefix}HEAD`) main = symref
      if (symref.startsWith(prefix)) continue
      return { why: `the tracking ref ${ref.slice('refs/remotes/'.length)} points outside the remote, so the guard cannot tell what the push republishes` }
    }
    reads.push({ base: ref, tracking: oid, live: [] })
  }
  // No tracking refs: nothing is excluded, so nothing is trusted.
  if (!reads.length) return { reads, said: [] }
  main = [main, `${prefix}main`, `${prefix}master`].find(m => reads.some(r => r.base === m))
  // Each tracking ref is read live as the ref it was fetched from (a custom
  // fetch refspec: `origin/pr/1` is the remote's `refs/pull/1/head`). Unset
  // reads exit 1; anything else is unreadable: ask.
  const f = await git($, until, root, ['config', '--get-all', `remote.${remote}.fetch`])
  if (f === null || f.exitCode > 1) return { why: "the guard could not read the remote's fetch settings, so it cannot tell what the push republishes" }
  const mapped = trackingSources(remote, f.exitCode === 0 ? rows(f.stdout) : [], reads.map(r => r.base))
  if ('why' in mapped) return { why: mapped.why }
  // `also`: branches the caller asks about, when no pattern covers them.
  const patterns = [...mapped.patterns, ...also.filter(a => !mapped.patterns.some(p => p === a || (p === 'refs/heads/*' && a.startsWith('refs/heads/'))))]
  const answers: (Map<string, string> | undefined)[] = []
  for (const url of urls) {
    const now = await liveRefs($, until, root, url, patterns)
    answers.push(now)
    for (const r of reads) {
      const live = liveSource(r.base, mapped.sources.get(r.base)!, now)
      if (live !== null && typeof live === 'object') return { why: live.why }
      r.live.push(live)
    }
  }
  return { reads, said: answers, ...(main ? { main } : {}) }
}

// The commit a name stands for once the line's own steps have run, and the ref
// it is: what is here now, else what a step creates it from (a start it names,
// the ref an earlier step creates, or the one remote branch of its name git
// takes when `switch` or `checkout` names none). null: it cannot be settled.
async function commitOf(
  $: EngineInterface,
  until: number,
  root: string,
  name: string,
  steps: readonly { ref: string; start: string | null }[],
): Promise<{ ref: string | null; oid: string } | null> {
  // null: no such commit; undefined: not read, which settles nothing.
  const commit = async (rev: string) => {
    const r = await git($, until, root, ['rev-parse', '-q', '--verify', `${rev}^{commit}`])
    return r === null ? undefined : said(r)?.trim() || null
  }
  const isNamed = (want: string, ref: string) => [ref, ref.replace(/^refs\//, ''), ref.replace(/^refs\/(?:heads|tags)\//, '')].includes(want)
  let want = name
  let left = steps
  let ref: string | null = null
  for (;;) {
    const now = await commit(want)
    if (now === undefined) return null
    if (now !== null) return { ref, oid: now }
    const hits = left.filter(m => isNamed(want, m.ref))
    const hit = hits[hits.length - 1]
    // Nothing makes it; or a branch and a tag of one name: which is sent is
    // not certain.
    if (!hit || hits.some(m => m.ref !== hit.ref)) return null
    ref ??= hit.ref
    if (hit.start === null) {
      const found = rows(said(await git($, until, root, ['for-each-ref', '--format=%(refname)', `refs/remotes/*/${hit.ref.slice('refs/heads/'.length)}`])) ?? '')
      const oid = found.length === 1 ? await commit(found[0]!) : null
      return oid ? { ref, oid } : null
    }
    left = left.slice(0, left.lastIndexOf(hit))
    want = hit.start
  }
}

// The commits the steps before an op name (Steps), or the one name the guard
// could not read. A stash that is not there and a file bring in nothing;
// what a fetch in the same line brings is on the remote it came from (readPush
// checks which).
async function broughtIn($: EngineInterface, until: number, root: string, op: GitOp): Promise<{ oids: string[]; unread?: string }> {
  const oids: string[] = []
  for (const { name, may } of op.before?.named ?? []) {
    const at = await commitOf($, until, root, name, op.before?.made ?? [])
    if (at) oids.push(at.oid)
    else if (may === 'stash' || (may === 'file' && (await $.fs.exists(`${op.cwd}/${name}`).catch(() => false)))) continue
    else if (op.before!.from.length && (name === 'FETCH_HEAD' || name.includes('/'))) continue
    else return { oids, unread: name }
  }
  return { oids: [...new Set(oids)] }
}

// The committed kivna/vault.json at each revision, each distinct file read
// once. 'unreadable' unless git shows it or its tree says it is not there.
async function policiesAt($: EngineInterface, until: number, root: string, revs: readonly string[]): Promise<VaultRead[]> {
  const file = GUARD.newWorkFolders.file
  const files = new Map<string, VaultRead>()
  const unread: VaultRead[] = []
  for (const rev of new Set(revs)) {
    const listed = said(await git($, until, root, ['ls-tree', '--full-tree', rev, '--', file]))
    if (listed?.trim() === '') continue
    const id = /^\d+ blob ([0-9a-f]+)\t/.exec(listed ?? '')?.[1]
    if (id === undefined) unread.push('unreadable')
    if (id === undefined || files.has(id)) continue
    const text = said(await git($, until, root, ['show', `${rev}:${file}`]))
    files.set(id, text === null ? 'unreadable' : readVault(text))
  }
  return [...unread, ...files.values()]
}

// What a push sends and where, before it runs.
type PushRead = {
  plan: PushPlan
  // The files in the commits it publishes; for one that cannot be read, in
  // every branch and tag here that is not pushed yet. null: not listed.
  paths: string[] | null
  // The destination branches as the remote has them now.
  bases: string[]
  // A destination whose work folders the guard cannot read.
  baseUnknown: boolean
  // The revisions whose private lists hold for it.
  policies: string[]
  // The addresses and branches it goes to, to compare after a yes.
  to: string
}
async function readPush(
  $: EngineInterface,
  until: number,
  root: string,
  op: GitOp,
  listed: string | null,
  visibility: Visibility,
): Promise<PushRead> {
  const t = op.push!
  const steps = op.before ?? { named: [], from: [] }
  const remotes = listed ?? ''
  const read = (...argv: string[]) => git($, until, root, argv)
  // The first read that failed and decides where or what the push sends.
  let unread: string | null = listed === null ? "the guard could not read the repo's remotes" : null
  let baseUnknown = false

  // The branch it runs on (null: detached; symbolic-ref exits 1), which the
  // line's own `switch` may have changed by then.
  const head = await read('symbolic-ref', '-q', 'HEAD')
  if (head === null || head.exitCode > 1) unread ??= 'the guard could not read the current branch'
  const startRef = said(head)?.trim() || null
  let headRef = startRef
  let isNew = false
  for (const name of steps.on ?? []) {
    if (name === null) {
      headRef = null
      continue
    }
    const full = await read('rev-parse', '--verify', '-q', '--symbolic-full-name', name)
    if (full === null) unread ??= 'the guard could not read the branch this line changes to'
    const ref = said(full)?.trim()
    // `checkout x`, where x is a file: no change of branch.
    if (!ref && (await commitOf($, until, root, name, steps.made ?? [])) === null) continue
    isNew = !ref
    headRef = !ref ? `refs/heads/${name}` : ref.startsWith('refs/heads/') ? ref : null
  }

  // Where a bare push goes from that branch, as git names it.
  let defaultRemote: string | null = null
  if (t.remote === null) {
    const d = headRef === null ? await read('config', '--get', 'remote.pushDefault') : await read('for-each-ref', '--format=%(push:remotename)', headRef)
    // Empty: no push remote configured (then `origin`).
    if (d?.exitCode === 0) defaultRemote = d.stdout.trim() || null
    else if (headRef !== null || d?.exitCode !== 1) unread ??= 'the guard could not read which remote this branch pushes to'
  }
  defaultRemote ??= onlyRemote(remotes)
  // No refspec and no ref set: git config decides what goes. Unset reads exit
  // 1; any other failure leaves it null, which asks.
  let config: PushConfig | null = null
  if (needsPushConfig(t)) {
    const name = pushRemoteName(t, defaultRemote)
    const push = await read('config', '--get-all', `remote.${name}.push`)
    const usual = await read('config', '--get', 'push.default')
    // --type=bool: git reads its own bool forms (yes, on, 1, a bare key).
    const mirror = await read('config', '--type=bool', '--get', `remote.${name}.mirror`)
    if ([push, usual, mirror].every(r => r !== null && r.exitCode <= 1)) {
      config = { remotePush: rows(said(push) ?? ''), pushDefault: said(usual)?.trim() || null, mirror: said(mirror)?.trim() === 'true' }
    }
  }
  let plan = pushPlan(t, remotes, defaultRemote, config, visibility)
  const urlsOf = (p: PushPlan) => (p.kind !== 'none' && p.urls ? { urls: p.urls } : {})
  const opaque = (why: string): PushPlan => ({ kind: 'opaque', why, ...urlsOf(plan) })

  // Several remotes, and a branch this line makes or leaves unnamed: which one
  // it will push to is not known. So too where one of them is public.
  const several = t.remote === null && onlyRemote(remotes) === null
  if (several && !t.deleting && publicRemotes(remotes, visibility).length) {
    if (isNew || (steps.shift && headRef === null) || (plan.kind === 'none' && (t.gh || steps.shift))) {
      plan = { kind: 'opaque', why: 'this push may go to another remote than the one this branch uses now, and one of them is not known to be private' }
    }
  }
  // What a fetch or pull before it brings in is on that remote: only a push
  // back to the same one publishes none of it.
  const brought = steps.from.filter(f => f.merged || steps.shift || sendsFetched(t, remotes))
  if (plan.kind !== 'none' && brought.length) {
    let usual: string | null = null
    if (brought.some(f => f.remote === null) && startRef !== null) {
      const up = said(await read('for-each-ref', '--format=%(upstream:remotename)', startRef))
      usual = up === null ? null : up.trim() || onlyRemote(remotes) || 'origin'
    }
    const to = pushRemoteName(t, defaultRemote)
    if (brought.some(f => (f.remote === '*' ? onlyRemote(remotes) : f.remote ?? usual) !== to)) {
      plan = opaque(`a fetch or pull earlier in this line brings in commits from somewhere other than ${to}, which the guard cannot see before it runs`)
    }
  }
  // A push that sends submodules too publishes repositories the guard has not
  // read, wherever this one goes.
  if (!t.maybe && !t.deleting && !['no', 'check'].includes(t.recurse ?? '')) {
    const sm = await read('config', '--get-regexp', '^(push\\.recursesubmodules|submodule\\.(recurse|.*\\.(url|active)))$')
    if (sm?.exitCode !== 1 && (sm?.exitCode !== 0 || sendsSubmodules(t.recurse, sm.stdout))) {
      plan = opaque('this push can send submodules too, whose repositories the guard does not check')
    }
  }

  // `git remote set-url` to the address it already has changes nothing.
  for (const { name, url } of t.deleting ? [] : steps.readdress ?? []) {
    const now = rows(remotes).map(l => l.split(/\s+/)).filter(l => l[0] === name)
    if (!now.length || now.some(l => l[1] !== url)) plan = opaque('`git remote` earlier in this line changes a remote, so the guard cannot tell where this push goes')
  }

  // Each source, and each thing the line's steps bring in, is a commit, or no
  // listing shows its files.
  const srcs = plan.kind === 'revs' ? plan.revs.slice(0, plan.revs.indexOf('--not')) : []
  // Those not there yet that the line makes: the ref, and what it starts at.
  const made = new Map<string, { ref: string | null; oid: string }>()
  for (const src of srcs) {
    if (src === 'HEAD' || src.startsWith('-') || plan.kind !== 'revs') continue
    const at = await commitOf($, until, root, src, steps.made ?? [])
    if (at?.ref) made.set(src, at)
    else if (at === null) {
      const any = said(await read('rev-parse', '-q', '--verify', src))
      plan = opaque(
        any === null
          ? `${src} is not here yet and the guard could not read what it will be made from, so it cannot list the files this push sends`
          : `${src} is not a commit the guard can read, so it cannot list the files this push sends`,
      )
    }
  }
  const extra = plan.kind === 'revs' ? await broughtIn($, until, root, op) : { oids: [] }
  if (extra.unread !== undefined) {
    plan = opaque(`\`${steps.shift ?? 'git stash'}\` earlier in this line brings in \`${extra.unread}\`, which the guard could not read, so it cannot tell what this push sends`)
  }

  // Each destination branch's remote-tracking ref, never another branch. A tag
  // or other ref outside refs/heads/ has none (`unbased`): what it leaves out
  // is every tracking ref, as for a ref set.
  const tracked: string[] = []
  const tips: string[] = []
  let unbased = false
  if (plan.kind === 'revs' && t.sets.length) {
    baseUnknown = true
    // A ref set updates the branches of the same names, wherever they are.
    const kinds = [...new Set(t.sets.map(s => (s === '--branches' ? 'refs/heads/' : s === '--tags' ? 'refs/tags/' : 'refs/')))]
    const refs = said(await read('for-each-ref', '--format=%(objectname) %(objecttype) %(*objecttype) %(refname)', ...kinds))
    if (refs === null) plan = opaque('the guard could not list the refs this push sends')
    else for (const [oid, type, peeled, ref] of rows(refs).map(l => l.split(' '))) {
      tips.push(oid!)
      if (type !== 'commit' && !(type === 'tag' && peeled === 'commit')) plan = opaque('a ref this push sends is not a commit, so the guard cannot list its files')
      if (ref?.startsWith('refs/heads/') && plan.kind === 'revs') tracked.push(`refs/remotes/${plan.remote}/${ref.slice('refs/heads/'.length)}`)
    }
  }
  if (plan.kind === 'revs') for (const [k, dst] of (plan.dsts ?? []).entries()) {
    // Where it goes, as a full ref when the guard can name one: a short name
    // with no colon is its source's own ref (`git push origin v1` is
    // refs/tags/v1); one after a colon (`feature:v1`) is what the remote has
    // by that name first, read live.
    let to = dst
    if (shortDestination(dst)) {
      let srcRef = made.get(srcs[k]!)?.ref ?? null
      if (srcRef === null) {
        const full = await read('rev-parse', '--verify', '-q', '--symbolic-full-name', srcs[k]!)
        // Exit 1: no such ref, so git sends nothing from it.
        if (full === null || full.exitCode > 1) unread ??= 'the guard could not read which ref this push sends'
        srcRef = said(full)?.trim() || null
      }
      if (plan.written?.[k]) {
        const now: (Map<string, string> | undefined)[] = []
        for (const url of plan.urls) now.push(await liveRefs($, until, root, url, destinationCandidates(dst)))
        const ref = writtenDestination(dst, now, srcRef)
        if (typeof ref === 'object') unread ??= ref.why
        else to = ref
      } else to = sourceDestination(dst, srcRef)
    }
    if (unbasedDestination(to)) {
      unbased = true
      baseUnknown = true
      continue
    }
    let b = destinationBase(plan.remote, to, headRef)
    if (dst === PUSH_DST && headRef !== null) {
      // A bare push: git names the branch it updates; empty, none.
      const at = await read('for-each-ref', '--format=%(push)', headRef)
      if (at?.exitCode !== 0) unread ??= 'the guard could not read which branch this push updates'
      const ref = said(at)?.trim() ?? ''
      b = ref.startsWith(`refs/remotes/${plan.remote}/`) ? ref : null
    }
    if (b === null) baseUnknown = true
    else if (!tracked.includes(b)) tracked.push(b)
  }
  // Only a push to a named remote that is not public (or a delete) passes with
  // a read missing: the head reads do not change it.
  if (unread !== null && !(plan.kind === 'none' && t.remote !== null && remotes !== '')) {
    plan = opaque(`${unread}, so it cannot tell where or what this push sends`)
  }

  const policies = ['HEAD', ...tips, ...srcs.filter(s => !s.startsWith('-')).map(s => made.get(s)?.oid ?? s), ...extra.oids]
  const to = [...(plan.kind !== 'none' && plan.urls ? plan.urls : []), ...tracked].join('\n')
  if (plan.kind === 'opaque') return { plan, ...(await unpushed($, until, root, t, remotes, defaultRemote, visibility)), bases: [], baseUnknown, to }
  if (plan.kind === 'none') return { plan, paths: null, bases: [], baseUnknown, policies: ['HEAD'], to }

  // What each destination has now, live: a tracking ref can be stale. The rest
  // of the remote's too, as every commit it is known to hold is left out.
  const { remote, urls } = plan
  const heads = tracked.map(b => `refs/heads/${b.slice(`refs/remotes/${remote}/`.length)}`)
  const all = await readTracking($, until, root, remote, urls, heads)
  const reads: LiveRead[] = []
  for (const base of tracked) {
    let tracking: string | null | undefined = 'reads' in all ? all.reads.find(r => r.base === base)?.tracking ?? null : undefined
    if ('why' in all) {
      const at = await read('rev-parse', '-q', '--verify', `${base}^{commit}`)
      tracking = at === null ? undefined : said(at)?.trim() || null
    }
    reads.push({ base, tracking, live: [] })
  }
  if (tracked.length) for (const [u, url] of urls.entries()) {
    const now = 'said' in all && all.said.length ? all.said[u] : await liveRefs($, until, root, url, heads)
    reads.forEach((r, i) => r.live.push(now === undefined ? undefined : now.get(heads[i]!) ?? null))
  }
  const have = await liveHere($, until, root, 'reads' in all ? [...reads, ...all.reads] : reads)
  const checked = liveCheck(reads, have.here, have.unchecked)
  const stop = 'why' in checked ? checked.why : null
  const known: string[] = []
  const bases: string[] = []
  if (!('why' in checked)) for (const r of reads) {
    const stale = checked.stale.find(x => x.base === r.base)
    const now = stale ? stale.oid : r.tracking
    // Neither here nor on the remote: a new branch, no base.
    if (now) known.push(now)
    if (now) bases.push(stale ? now : r.base)
    else baseUnknown = true
  }
  let held: string[] | null = known
  let trust = stop
  if ('reads' in all) {
    const now = heldNow(all.reads, have.here)
    held = now === null ? null : [...new Set([...known, ...now])]
  }
  // A ref set or a tag is measured against every tracking ref of the remote:
  // any that is not what the remote has now asks.
  if (t.sets.length || unbased) {
    const state = 'why' in all ? all : liveCheck(all.reads, have.here, have.unchecked)
    trust ??= 'why' in state ? state.why : refSetStaleWhy(state.stale)
  }
  if (trust !== null) {
    plan = opaque(trust)
    return { plan, ...(await unpushed($, until, root, t, remotes, defaultRemote, visibility)), bases: [], baseUnknown, to }
  }
  // The default branch's list, as it was last seen and as it is now if here.
  if ('reads' in all && all.main) {
    const main = all.reads.find(r => r.base === all.main)!
    policies.push(all.main, ...main.live.filter((o): o is string => typeof o === 'string' && have.here.has(o)))
  }

  // The files of every commit it publishes. -z: names as written, never git's
  // C-quoting. --diff-merges=separate: a merge lists what it changes against
  // each parent, so a file only a merge brings is listed too. --root: a first
  // commit's files too, whatever log.showRoot says.
  const range = heldRange([...srcs.map(s => made.get(s)?.oid ?? s), ...extra.oids, '--not', `--remotes=${remote}`], held)
  if (!range.length || range[0] === '--not') return { plan, paths: [], bases, baseUnknown, policies, to }
  const log = said(await read('log', '--root', '--format=', '--name-only', '-z', '--diff-merges=separate', ...range, '--'))
  const paths = log === null ? null : [...new Set(log.split('\0').filter(Boolean))]
  if (paths?.length) {
    // Every private list in force along the way: just before the range, and
    // each version its own commits make.
    const file = GUARD.newWorkFolders.file
    const edge = said(await read('rev-list', '--boundary', ...range, '--'))
    const turns = paths.includes(file) ? said(await read('log', '--root', '--full-history', '--format=%H', ...range, '--', file)) : ''
    if (edge === null || turns === null) plan = opaque(`the guard could not read every version of ${file} this push sends, so it cannot tell which paths each keeps private`)
    else policies.push(...rows(edge).filter(l => l.startsWith('-')).map(l => l.slice(1)), ...rows(turns))
  }
  return { plan, paths, bases: t.sets.length ? [] : bases, baseUnknown, policies: t.sets.length ? [...policies, ...bases] : policies, to }
}

// For a push the guard cannot read, so its question can name a private file:
// the files in every branch and tag here that the remote it would go to (as
// far as that is known) does not have, judged by the lists each of them holds. The question opens whatever it says.
async function unpushed(
  $: EngineInterface,
  until: number,
  root: string,
  t: PushTarget,
  remotes: string,
  defaultRemote: string | null,
  visibility: Visibility,
): Promise<{ paths: string[] | null; policies: string[] }> {
  const urls = remotePushUrls(remotes)
  const asked = pushRemoteName(t, defaultRemote)
  const guarded = publicRemotes(remotes, visibility)
  const to = urls.has(asked) ? asked : [...urls].find(([, us]) => us.some(u => guarded.includes(u)))?.[0]
  const log = said(await git($, until, root, [
    'log', '--root', '--format=', '--name-only', '-z', '--diff-merges=separate', '--branches', '--tags', 'HEAD', '--not', to ? `--remotes=${to}` : '--remotes', '--',
  ]))
  const paths = log === null ? null : [...new Set(log.split('\0').filter(Boolean))]
  const tips = paths?.length ? said(await git($, until, root, ['for-each-ref', '--format=%(objectname)', 'refs/heads/', 'refs/tags/'])) : null
  return { paths, policies: ['HEAD', ...rows(tips ?? '')] }
}

// Whether the steps before an add leave another tree than the one here, whose
// ignore rules may differ. One it cannot read counts as another.
async function isElsewhere($: EngineInterface, until: number, op: GitOp): Promise<boolean> {
  if (!op.trees?.length) return false
  const made = op.before?.made ?? []
  const here = await commitOf($, until, op.cwd, 'HEAD', [])
  for (const name of op.trees) {
    const at = name === '' ? null : await commitOf($, until, op.cwd, name, made)
    if (at === null && name !== '' && (await $.fs.exists(`${op.cwd}/${name}`).catch(() => false))) continue
    if (at === null || at.oid !== here?.oid) return true
  }
  return false
}

// The files a `git mv` of a folder puts at their new names: in place of the
// target, and inside it, as an earlier step may make or remove it. One it cannot
// list, or that an earlier step may change, it cannot tell.
async function movedFiles($: EngineInterface, until: number, op: GitOp, dirThere: (path: string) => Promise<boolean>): Promise<Spec[]> {
  if (!op.moved || op.dryRun) return []
  const { from, to } = op.moved
  const out: Spec[] = []
  for (const dir of from) {
    const isDir = await dirThere(dir)
    if (!isDir && (await $.fs.exists(dir).catch(() => false))) continue
    const listed = isDir && !op.isElsewhere ? said(await git($, until, dir, ['ls-files', '-z'])) : null
    if (listed === null) out.push({ raw: op.text, abs: op.cwd, unreadable: `the guard could not list the files \`${dir}\` holds, so it cannot tell what this moves` })
    else for (const f of listed.split('\0').filter(Boolean)) {
      for (const abs of [`${to}/${f}`, `${to}/${dir.slice(dir.lastIndexOf('/') + 1)}/${f}`]) out.push({ raw: abs, abs })
    }
  }
  return out
}

// The facts one op is judged by, from plain git reads. 'none': not in a work
// tree. null: git could not be read, so the command's text alone is judged.
async function readFacts($: EngineInterface, until: number, op: GitOp, own: string, home: string | undefined): Promise<RepoFacts | 'none' | null> {
  const top = await git($, until, op.cwd, ['rev-parse', '--show-toplevel'])
  if (top === null) return null
  if (top.exitCode !== 0) return 'none'
  const root = top.stdout.replace(/\n$/, '')
  const listed = said(await git($, until, root, ['remote', '-v']))
  if (listed === null && !op.push) return null
  const remotes = listed ?? ''
  // Is each GitHub remote (and a push's URL as written) private?
  const target = op.push?.remote
  const visibility = await askGithub($, until, [...publicRemotes(remotes), ...(target && githubRepo(target) ? [target] : [])])
  const facts: RepoFacts = { root, remotes, status: null, pushPaths: null, knownWorkSlugs: null, vaultWorkNotes: false, visibility }
  let bases = ['HEAD']
  let policies: string[]
  if (op.push) {
    const push = await readPush($, until, root, op, listed, visibility)
    facts.pushPlan = push.plan
    facts.to = push.to
    if (push.plan.kind === 'none') return facts
    facts.pushPaths = push.paths
    if (push.baseUnknown) facts.workBaseUnknown = true
    ;({ bases, policies } = push)
  } else {
    // Nothing here can reach a public repository.
    if (!publicRemotes(remotes, visibility).length) return facts
    facts.status = said(await git($, until, root, ['status', '--porcelain=v1', '-z', '--untracked-files=all']))
    if (op.force && stagesIgnored(op)) {
      // -f stages ignored files too, which status does not list. git matches
      // the pathspecs as `git add` would, from where it runs; a sweep with
      // none lists the whole repo. Unread: assess asks.
      const specs = op.specs.filter(s => !s.unreadable && !s.raw.startsWith(GUARD.notesPrefix))
      const whole = op.isOpaque || specs.length === 0
      facts.ignored = said(await git($, until, whole ? root : op.cwd, [
        'ls-files', '-z', '--others', '--ignored', '--exclude-standard', '--full-name',
        ...(whole ? [] : ['--', ...specs.map(s => (s.raw.startsWith('~') ? s.abs : s.raw))]),
      ]))
    }
    // A repository with no commit yet has no copy to read.
    const born = await git($, until, root, ['rev-parse', '-q', '--verify', 'HEAD'])
    if (born !== null && born.exitCode !== 0) bases = []
    policies = [...bases, ...(await broughtIn($, until, root, op)).oids]
  }
  // Every private list adds up, the working copy's too: the same change
  // cannot switch one off by deleting or breaking the file.
  const reads = [...(await policiesAt($, until, root, [...policies, ...bases])), await readVaultFile($, `${root}/${GUARD.newWorkFolders.file}`)]
  facts.vaultWorkNotes = reads.some(v => v !== null && v !== 'unreadable' && v.workNotes)
  facts.vault = await resolveVault($, reads, own, home)
  // Added from another tree than this one: every private file ignored here
  // counts, as nothing here says what is ignored there.
  if (!op.force && stagesIgnored(op)) {
    const inside = [...facts.vault.paths, ...facts.vault.own].filter(v => v.startsWith(`${root}/`)).map(v => v.slice(root.length + 1))
    const places = [...GUARD.repoPaths, WORK_ROOT, ...facts.vault.privatePaths, ...inside]
    facts.ignored = said(await git($, until, root, [
      'ls-files', '-z', '--others', '--ignored', '--exclude-standard', '--full-name', '--', ...places.map(p => `:(top,literal)${p}`),
    ]))
  }
  // The new-folder rule: only where the repo keeps its working notes in the
  // vault. Known: the folders every base tree has.
  if (facts.vaultWorkNotes) for (const b of bases) {
    const tree = said(await git($, until, root, ['ls-tree', '-d', '--name-only', '-z', b, WORK_ROOT]))
    const slugs = tree === null ? null : slugsFrom(tree)
    if (slugs === null) facts.workBaseUnknown = true
    else facts.knownWorkSlugs = facts.knownWorkSlugs === null ? slugs : facts.knownWorkSlugs.filter(x => slugs.includes(x))
  }
  return facts
}

// One read of everything a command line's git steps would do here.
type Observed = { ops: GitOp[]; findings: Finding[] }

// A push it could not read: it asks.
const unreadPush = (op: GitOp, why: string, home: string | undefined): Finding =>
  assess({ ...op, dryRun: false, push: { ...op.push!, opaque: op.push!.opaque ?? why } }, null, home)

// Reads git for each step of the command. `key`: set in `asking` once the
// command holds a push, so a failure from there on refuses.
async function observe($: EngineInterface, command: string, own: string, key: string): Promise<Observed> {
  const until = (await $.clock.now()) + LINE_MS
  const cwd = await $.session.cwd()
  const home = await $.env.get('HOME')
  const ops = await readOps($, until, command, cwd, home)
  const sends = ops.some(o => o.push && !o.dryRun)
  if (sends) asking.add(key)
  const findings: Finding[] = []
  const cache = new Map<string, RepoFacts | 'none' | null>()
  let textVault: VaultFacts | undefined
  // Whether each folder is a folder: one not there, a file, or one the guard
  // cannot look at is not.
  const isDir = new Map<string, boolean>()
  const dirThere = async (path: string): Promise<boolean> => {
    if (!isDir.has(path)) {
      const there = await $.fs.exists(path).catch(() => false)
      const kind = there ? await $.fs.stat(path).then(s => s.kind, () => null) : null
      isDir.set(path, kind === 'dir')
    }
    return isDir.get(path)!
  }
  for (const [n, op] of ops.entries()) {
    try {
      // A `cd` into something that is not a folder fails, so git runs in
      // the folder before it (`cd /a && cd /typo; git push`, `cd README.md`,
      // `cd /typo; cd ..`), which no read of where the line ends names. It
      // asks.
      if (!op.unknownRepo) {
        for (const dir of [...(op.via ?? []), op.cwd]) {
          if (!dir.startsWith('/') || hasExpansion(dir) || dir === cwd || (await dirThere(dir))) continue
          op.unknownRepo = `git runs in or after \`${dir}\`, which is not a folder the guard can see: a \`cd\` into it fails and git runs in the folder before it, which the guard cannot name`
          break
        }
      }
      // A folder written with a `..` lands where the file system says, not
      // where the name reads: git says whether both are one work tree.
      if (!op.unknownRepo && op.rawCwd) {
        const tops: string[] = []
        for (const dir of [op.cwd, op.rawCwd]) {
          const at = await git($, until, cwd, ['-C', dir, 'rev-parse', '--show-toplevel'])
          tops.push(at === null ? `unread ${dir}` : `${at.exitCode} ${at.stdout}`)
        }
        if (tops[0] !== tops[1]) {
          op.unknownRepo = `git runs in \`${op.rawCwd}\`, which a link may land in another folder than its name says, so the guard cannot name its repository`
        }
      }
      // Git runs in a repository the guard cannot name (find -execdir,
      // `git -C {}`), or a push dry run it read whole: no fact changes that.
      const first = op.unknownRepo || (op.push && op.dryRun) ? assess(op, null, home) : null
      if (first && (op.unknownRepo || first.verdict === 'pass')) {
        findings.push(first)
        continue
      }
      if (!op.push) {
        op.isElsewhere = await isElsewhere($, until, op)
        op.specs.push(...(await movedFiles($, until, op, dirThere)))
        // What the line writes is taken in when not ignored, or for `add -u`
        // and `commit -a` when tracked.
        const tracked = op.kind === 'commit' || op.update
        if ((tracked || !op.force) && !op.isElsewhere && !op.wrote?.some(s => s.abs.endsWith('/.gitignore'))) {
          const out: Spec[] = []
          for (const s of op.wrote ?? []) {
            const at = await git($, until, op.cwd, tracked ? ['ls-files', '--error-unmatch', '--', s.abs] : ['check-ignore', '-q', '--', s.abs])
            if ((at?.exitCode === 0) === tracked) out.push(s)
          }
          op.wrote = out
        }
      }
      // Every push reads its own facts: two that look alike may run with other
      // settings (`-c`, `--git-dir`). A forced add's depend on its pathspecs
      // (the ignored files).
      const cached = op.push ? `push\0${n}` : `${op.cwd}\0${stagesIgnored(op) ? `${op.force} ${op.text}` : ''}`
      if (!cache.has(cached)) cache.set(cached, await readFacts($, until, op, own, home))
      const facts = cache.get(cached) ?? null
      if (facts === 'none') {
        // Not in a work tree: nothing to stage or commit. A push still sends
        // (a bare repository, --git-dir, one this line makes): it asks.
        if (op.push && !op.push.maybe) findings.push(unreadPush(op, 'git found no work tree there, so the guard cannot tell which repository this push sends', home))
        continue
      }
      if (!facts && op.push) {
        findings.push(unreadPush(op, 'the guard could not run git to read this repository', home))
        continue
      }
      // Text mode: the session project's kivna/vault.json says where the
      // vault is.
      if (!facts) $.ui.log('overtone guard: git facts unavailable, text only', { to: 'debug' })
      if (!facts) textVault ??= await resolveVault($, [await readVaultFile($, `${cwd}/${GUARD.newWorkFolders.file}`)], own, home)
      const vault = facts ? facts.vault : textVault
      let finding = assess(vault ? await landSpecs($, op, vault) : op, facts, home, undefined, textVault)
      // Beside a push, an add or commit whose files it could not list asks
      // (alone it opens no question).
      if (!facts && !op.dryRun && sends) {
        finding = { ...finding, verdict: 'ask', hits: [...finding.hits, { path: op.text, reason: STATUS_UNREAD, unsure: true }] }
      }
      if (facts) finding.where = [facts.root, facts.remotes, facts.to ?? ''].join('\n')
      findings.push(finding)
    } catch (err) {
      // A push it found is never lost to a failed read, nor is a hit found
      // before it.
      if (op.push) findings.push(unreadPush(op, 'the guard failed while reading this push', home))
      else if (!op.dryRun && sends) findings.push({ op, verdict: 'ask', mode: 'text', hits: [{ path: op.text, reason: STATUS_UNREAD, unsure: true }], touched: 0 })
      $.ui.log(`overtone guard: detection failed (${String(err).slice(0, 160)})`, { to: 'debug' })
    }
  }
  return { ops, findings }
}

// The findings that open the question.
const opening = (o: Observed): Finding[] => toAsk(o.ops, o.findings)

// Just before a command runs on a yes: the look is made again, and true only
// when it finds nothing the person was not already asked about: the same
// path, for the same kind of step, in the same repository, and every step of
// the line still goes where it went, one that raised nothing included.
async function stillStands($: EngineInterface, command: string, own: string, key: string, asked: readonly Finding[]): Promise<boolean> {
  // `asked`: all the first look found, not only what the question named.
  // `n`: which step, so two pushes cannot trade places.
  const named = (all: readonly Finding[]) => all.flatMap((f, n) => ['', ...f.hits.map(h => `${h.path}\0${h.reason}`), ...(f.saw ?? [])].map(h => [n, f.op.kind, f.where, h].join('\0')))
  const answered = new Set(named(asked))
  const now = await observe($, command, own, key)
  // A step the guard only could not tell about, and did not ask about, is
  // compared by where it goes, and by the private files it saw. Beside a
  // program it does not know, a new doubt counts too (a read that now fails).
  const open = opening(now)
  return named(now.findings.map(f => (f.op.beside || open.some(o => o.op === f.op) ? f : { ...f, hits: [] }))).every(h => answered.has(h))
}

export const register: Register = (on, options) => {
  // The person's own vault (the vault_path setting): guarded in every repo.
  const own = typeof options?.vault_path === 'string' ? options.vault_path : ''
  on('tool.call', { tool: 'Bash' }, async ($, e, next) => {
    const command = typeof e.command === 'string' ? e.command : ''
    const id = e.tool_use_id
    let deny: string | undefined

    // Every command goes to the reader: a text test for "git" would be
    // stricter than it (`gi\t add`, `"$G" add`, `xargs git` fed a verb).
    // A command it finds no git add, commit or push in reads nothing.
    if (command.trim() !== '') {
      // ---- observe ------------------------------------------------------
      // A command with no push it can see fails open; one with a push asks.
      const key = id ?? command
      let findings: Finding[] = []
      let seen: Finding[] = []
      try {
        const look = await observe($, command, own, key)
        seen = look.findings
        findings = opening(look)
      } catch (err) {
        // Not even the command was read. One that spells a push asks.
        const lost = lostPush(command, asking.has(key))
        if (lost) findings = [unreadPush(lost, 'the guard failed while reading this command', undefined)]
        $.ui.log(`overtone guard: detection failed${lost ? '' : ', command passed'} (${String(err).slice(0, 160)})`, { to: 'debug' })
        try {
          const n = Number(await $.store.get(FAILURES_KEY)) || 0
          await $.store.set(FAILURES_KEY, n + 1)
        } catch {
          // the count is a nicety
        }
      }
      if (!findings.length) asking.delete(key)
      else {
        // ---- ask: fail closed -------------------------------------------
        // `asking` stays set until the decision is made, so a failure
        // anywhere in here reaches `.catch` as a refusal.
        asking.add(key)
        // This question's own evidence and notice, whatever else is waiting.
        const mine = `${key}\0${++questions}`
        let outcome: Outcome = { kind: 'error' }
        try {
          expired.clear()
          const ev = evidence(command, findings)
          holds.set(mine, { ...ev, where: 'band' })
          try {
            const opened = await $.ui.open({
              id: PANE_ID,
              title: 'overtone guard',
              rows: Math.min(MAX_ROWS, ev.rows.length) + 6,
            })
            if (opened.isPlaced) holds.set(mine, { ...ev, where: 'pane' })
          } catch {
            // no pane: the band draws it
          }
          $.ui.invalidate('ui.render')

          let timer: { cancel: () => void } | undefined
          const timeout = new Promise<Outcome>(resolve => {
            timer = $.clock.after(GUARD.timeoutMs, () => resolve({ kind: 'timeout' }))
          })
          const startedAt = await $.clock.now()
          // `settled`: the race is over. An answer after that (the dialog
          // can outlive the timeout; nothing closes it) is dropped here.
          let settled = false
          const asked = $.ui
            .ask(question(command, findings), {
              header: header(findings),
              options: [SAFE, RUN],
            })
            .then(
              (answer): Outcome => (settled ? { kind: 'timeout' } : { kind: 'answer', answer, elapsedMs: 0 }),
              (): Outcome => ({ kind: 'dismissed' }),
            )
          outcome = await Promise.race([asked, timeout])
          settled = true
          timer?.cancel()
          if (outcome.kind === 'answer') {
            // An answer that beat a late timer is still too late.
            const elapsedMs = (await $.clock.now()) - startedAt
            outcome = elapsedMs >= GUARD.timeoutMs ? { kind: 'timeout' } : { ...outcome, elapsedMs }
          }
        } catch {
          outcome = { kind: 'error' }
        } finally {
          if (outcome.kind === 'timeout') expired.set(mine, { command: scrub(command.trim()), where: holds.get(mine)?.where ?? 'band' })
          holds.delete(mine)
          try {
            // The pane stays while it says a question has expired.
            if (!holds.size && ![...expired.values()].some(x => x.where === 'pane')) await $.ui.close({ id: PANE_ID })
            $.ui.invalidate('ui.render')
          } catch {
            // drawing is not the decision
          }
        }

        const decision = decide(outcome)
        if (!decision.run) {
          const late = outcome.kind === 'timeout'
          deny = denyMessage(command, findings, decision.why, late ? LATE_NOTE : undefined)
          if (late) {
            try {
              $.ui.log(`overtone guard: refused after ${waitText(GUARD.timeoutMs)}. ${LATE_NOTE}`)
            } catch {
              // the deny carries the note too
            }
          }
        } else if (!(await stillStands($, command, own, key, seen))) deny = CHANGED
        asking.delete(key)
      }
    }

    if (deny !== undefined) return { deny }
    // ---- pass: the one call of next(e) --------------------------------------
    // Marked before it starts; a rejection beneath leaves the mark for
    // `.catch`, which then never calls it again.
    if (id !== undefined) entered.add(id)
    const result = await next(e)
    if (id !== undefined) entered.delete(id)
    return result
  }).catch(($, e, next) => {
    const id = e.tool_use_id
    const key = id ?? (typeof e.command === 'string' ? e.command : '')
    const wasEntered = next.called || (id !== undefined && entered.has(id))
    if (id !== undefined) entered.delete(id)
    // The command already went beneath: its own result (or rejection)
    // stands. Undefined is "this hook absent", which the engine settles with
    // the hook's last `next` result; it never runs the command again.
    if (wasEntered) return undefined
    // The failure came before `next`. Mid-decision: refuse.
    if (asking.has(key)) {
      asking.delete(key)
      for (const k of holds.keys()) if (k.startsWith(`${key}\0`)) holds.delete(k)
      return { deny: REFUSED_IN_CATCH }
    }
    // Otherwise the failure came before a push was seen: pass, once.
    return next(e)
  })


  // ---- the evidence: one drawing for the pane and the band ----------------
  const draw = (
    { Box, Text }: Pick<Elements[RenderSurface], 'Box' | 'Text'>,
    hold: Hold,
    columns: number,
  ) => {
    const shown = hold.rows.slice(0, MAX_ROWS)
    const more = hold.rows.length - shown.length
    const width = Math.max(30, columns - 2)
    return (
      <Box key="guard" flexDirection="column" width={width}>
        <Text key="head" bold color="warning" wrap="truncate-end">
          ⚠ overtone guard · Claude is waiting on your answer in the dialog
        </Text>
        <Text key="cmd" wrap="truncate-end">
          <Text dimColor>Command </Text>
          <Text bold>{hold.command.split('\n')[0]}</Text>
        </Text>
        <Text key="would" wrap="truncate-end">
          <Text dimColor>Would   </Text>
          <Text bold color="error">
            {hold.verb}{' '}
            {!hold.found ? 'something the guard could not read' : hold.rows.length === 1 ? 'a private path' : `${hold.rows.length} private paths`} toward{' '}
            {hold.unresolved
              ? 'a destination the guard could not resolve'
              : hold.unconfirmed
                ? `${hold.remote} (could not confirm it is private)`
                : `public ${hold.remote}`}
          </Text>
        </Text>
        {shown.map((hit, i) => (
          <Text key={`row:${i}`} wrap="truncate-end">
            {'  '}
            {hit.path}
            <Text dimColor> · {hit.reason}</Text>
          </Text>
        ))}
        {more > 0 ? (
          <Text key="more" dimColor>
            {'  '}+{more} more
          </Text>
        ) : null}
        <Text key="foot" dimColor wrap="truncate-end">
          {hold.mode === 'text' ? 'Read from the command text (git was not reachable). ' : ''}
          {hold.incomplete ? `Careful: ${hold.incomplete}. ` : ''}
          {`"${SAFE}" is the default; no answer in ${waitText(GUARD.timeoutMs)} counts as no.`}
        </Text>
      </Box>
    )
  }

  // A question nobody answered: its dialog may still be on screen.
  const drawExpired = (
    { Box, Text }: Pick<Elements[RenderSurface], 'Box' | 'Text'>,
    command: string,
    columns: number,
  ) => (
    <Box key="guard-expired" flexDirection="column" width={Math.max(30, columns - 2)}>
      <Text key="head" bold color="warning" wrap="truncate-end">
        ⚠ {EXPIRED_HEAD}
      </Text>
      <Text key="cmd" wrap="truncate-end">
        <Text dimColor>Command </Text>
        {command.split('\n')[0]}
      </Text>
      <Text key="note" wrap="truncate-end">
        {EXPIRED_NOTE}
      </Text>
    </Box>
  )

  // Every question waiting, each with its own evidence, then those expired.
  const drawAll = (parts: Pick<Elements[RenderSurface], 'Box' | 'Text'>, where: 'pane' | 'band', columns: number) => {
    const { Box } = parts
    const waiting = [...holds].filter(([, h]) => h.where === where)
    const old = [...expired].filter(([, x]) => x.where === where)
    return waiting.length + old.length === 0 ? undefined : (
      <Box key="guards" flexDirection="column">
        {waiting.map(([id, hold]) => (
          <Box key={`hold:${id}`} flexDirection="column">
            {draw(parts, hold, columns)}
          </Box>
        ))}
        {old.map(([id, x]) => (
          <Box key={`expired:${id}`} flexDirection="column">
            {drawExpired(parts, x.command, columns)}
          </Box>
        ))}
      </Box>
    )
  }

  on('ui.render', { component: 'Pane' }, async ($, e, next) => {
    if (e.requestId !== PANE_ID) return next(e)
    try {
      const { Box, Text } = $.ui.resolve(e)
      const columns = e.props.bodyColumns ?? 80
      return drawAll({ Box, Text }, 'pane', columns) ?? next(e)
    } catch {
      return next(e)
    }
  }).catch(($, e, next) => (next.called ? undefined : next(e)))

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey) return next(e)
    try {
      const { Box, Text } = $.ui.resolve(e)
      const shown = drawAll({ Box, Text }, 'band', e.props.bodyColumns ?? 80)
      if (shown === undefined) return next(e)
      return (
        <Box flexDirection="column">
          {shown}
          {await next(e)}
        </Box>
      )
    } catch {
      return next(e)
    }
  }).catch(($, e, next) => (next.called ? undefined : next(e)))
}
