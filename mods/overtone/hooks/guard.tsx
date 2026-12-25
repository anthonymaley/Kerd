// overtone guard (idea 5): before Claude runs a Bash command that pushes a
// private path toward a public repo, or a push the guard cannot read, show the
// evidence and ask. An add or commit stays on this computer: it opens no
// question (one line when it takes in a private file), unless its line also
// pushes or holds a git step that may (opensQuestion). The decision is the
// engine's own dialog ($.ui.ask: it takes the keyboard at any width, in tmux
// too); the evidence is a pane where one is placed, else the band above the
// prompt.
//
// Contract:
// - Observe, then ask. A command with no private path passes untouched,
//   `next(e)`, the same object.
// - "Always allow for this project" is offered only on a push the guard could
//   not read, in a repository it can name, after a wider look (wideLook) at
//   everything not pushed yet came back clean, and never where the push may
//   name a commit no ref holds. A stored choice is for one repository
//   (repoIdentity) and passes such a push only after the same look, made
//   again, is clean. A look that fails is not clean. A private path found
//   always asks and never offers it.
// - A push the guard sees asks when any read of it fails, whatever failed
//   (observe, unreadPush). Only a command with no push it can see fails OPEN:
//   that is logged to the debug log and counted in $.store `guard-failures`,
//   never toasted.
// - Every read is made before the command runs, so what the line's own steps
//   change (Steps) either asks or is covered by the wider look.
// - Before a push runs on a yes or a stored choice, the refs and remotes it
//   was checked against are read again (stillStands). A change in the moment
//   between that and git's own start is not seen.
// - Fail CLOSED on the decision: dismissal, no answer in 5 minutes, an error in
//   the dialog, or an interrupt refuses, and the deny tells Claude what to do.
//   Plugins have no call that closes a `$.ui.ask`, so after a timeout the
//   dialog may stay on screen; its late answer is ignored and runs nothing.
//   The pane or band says so until the next prompt or guard question. The
//   host allows the wait: a hook's time stands still while `$.ui.ask` is in
//   flight (HookBudget; a live 300 s wait on 2.1.358 used 6 ms of it).
// - `next(e)` is called in one place, once, after every check. A failure
//   before it is the guard's; once it is entered, `.catch` never calls it
//   again (the call's own result or rejection stands).
// - `$` never goes into a closure: the timer's callback and every render
//   hook use their own.
// - The private-path list is GUARD, at the top of guard-logic.ts.
//
// Not seen, on purpose: a GitHub address behind an SSH alias or a git URL
// shorthand, any other host, and a repository made public within five minutes
// (`seen`).
//
// Module state: `holds` (each waiting question's evidence, by its own id),
// `expired` (the questions nobody answered, while their dialogs may linger),
// `asking` (commands that hold a push, or wait on the dialog or its decision), `entered` (calls whose `next`
// was entered and did not settle cleanly) and `seen` (what GitHub said about
// each remote URL, and when). A reload drops them; a wait in flight
// still ends in its own hook.

import type { Elements, EngineInterface, Register, RenderSurface } from 'claude-code'

import {
  CURRENT_DST,
  ALWAYS,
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
  allHits,
  alwaysChoice,
  alwaysKey,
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
  inVault,
  liveCheck,
  liveSource,
  lookFor,
  lookOf,
  lookRevs,
  lostPush,
  needsPushConfig,
  onlyRemote,
  opensQuestion,
  parseGitOps,
  privateReason,
  publicRemotes,
  pushPlan,
  pushRemoteName,
  question,
  readVault,
  refSetStaleWhy,
  savedLine,
  scrub,
  sendsFetched,
  sendsSubmodules,
  shortDestination,
  sourceDestination,
  stagesIgnored,
  trackingSources,
  unbasedDestination,
  usableVault,
  vaultFrom,
  waitText,
  workNotesInVault,
  writtenDestination,
  type Aliases,
  type Evidence,
  type Finding,
  type GitOp,
  type Hit,
  type LiveRead,
  type Look,
  type Outcome,
  type PushConfig,
  type PushPlan,
  type RepoFacts,
  type Spec,
  type VaultFacts,
  type VaultRead,
  type Visibility,
} from './guard-logic'

export const PANE_ID = 'overtone-guard'
const FAILURES_KEY = 'guard-failures'
const MAX_ROWS = 6
// A ref-set push (--all, --mirror, --tags): at most this many tips have
// their kivna/vault.json read; more asks.
const MAX_TIPS = 64
// The whole wider look: past this it is not clean.
const LOOK_MS = 30_000
// How many revisions the wider look reads kivna/vault.json at.
const LOOK_TIPS = 200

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
async function askGithub($: EngineInterface, urls: readonly string[]): Promise<Visibility> {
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
      try {
        r = await $.process.run([gh, 'repo', 'view', `github.com/${repo}`, '--json', 'isPrivate,url'], {
          timeoutMs: GH_WAIT_MS,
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

// The git ops in a command, with its git aliases read (`git config --get
// alias.<name>` where git runs): parse, read the aliases it names, parse
// again, a few rounds for an alias of an alias. An alias whose read fails
// (thrown, or an answer git gives for neither set nor unset) stays unread,
// and its op asks as it stands.
async function readOps($: EngineInterface, command: string, cwd: string, home: string | undefined): Promise<GitOp[]> {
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
      try {
        const r = await $.process.run(['git', 'config', '--get', `alias.${o.alias}`], { cwd: o.cwd, timeoutMs: 10_000 })
        if (r.exitCode === 0 && !r.isStdoutTruncated) {
          const value = r.stdout.trim()
          aliases.set(key, value)
          // A shell alias runs from the top of the work tree, not where git
          // was run. No top read (not a work tree, a bare repo, a failure or
          // timeout) leaves the key out, and the alias asks.
          if (value.startsWith('!')) {
            try {
              const t = await $.process.run(['git', 'rev-parse', '--show-toplevel'], { cwd: o.cwd, timeoutMs: 10_000 })
              const top = t.stdout.replace(/\n$/, '')
              if (t.exitCode === 0 && !t.isStdoutTruncated && top.startsWith('/')) tops.set(key, top)
            } catch {
              // top unknown: the alias asks
            }
          }
        } else if (r.exitCode === 1) aliases.set(key, null)
      } catch {
        // unread: the op asks
      }
    }
    ops = parseGitOps(command, cwd, home, aliases as Aliases, tops)
  }
  return ops
}

const REFUSED_IN_CATCH =
  'overtone guard: did not run this command: the guard failed while waiting on the person. ' +
  'It stages, commits or pushes a private path toward a public repo. Stage files by name, never the private path, ' +
  'and ask the person how they want it done.'

// What `git ls-remote <url> <patterns>` says now, by ref name; undefined when
// the read failed, timed out, threw or was cut (never a partial answer).
async function liveRefs(
  $: EngineInterface,
  root: string,
  url: string,
  patterns: readonly string[],
): Promise<Map<string, string> | undefined> {
  try {
    const ls = await $.process.run(['git', 'ls-remote', url, ...patterns], { cwd: root, timeoutMs: 10_000 })
    if (ls.exitCode !== 0 || ls.isStdoutTruncated) return undefined
    const said = new Map<string, string>()
    for (const line of ls.stdout.split('\n')) {
      const [oid, ref] = line.split('\t')
      if (oid && ref) said.set(ref.trim(), oid.trim())
    }
    return said
  } catch {
    return undefined
  }
}

// Which of these reads' live commits this clone has (`here`), and which
// checks threw or timed out (`unchecked`), for liveCheck.
async function liveHere($: EngineInterface, root: string, reads: readonly LiveRead[]) {
  const here = new Set<string>()
  const unchecked = new Set<string>()
  for (const r of reads) {
    for (const oid of r.live) {
      if (typeof oid !== 'string' || oid === r.tracking || here.has(oid) || unchecked.has(oid)) continue
      try {
        const has = await $.process.run([...GIT, 'cat-file', '-e', `${oid}^{commit}`], { cwd: root, timeoutMs: 10_000 })
        if (has.exitCode === 0) here.add(oid)
      } catch {
        unchecked.add(oid)
      }
    }
  }
  return { here, unchecked }
}

// Every tracking ref of a remote, with what each push URL of it has now
// (`said`: each URL's whole answer), or why that cannot be read. No tracking
// refs: nothing read, nothing to leave out.
async function readTracking(
  $: EngineInterface,
  root: string,
  remote: string,
  urls: readonly string[],
  also: readonly string[] = [],
): Promise<{ reads: LiveRead[]; said: (Map<string, string> | undefined)[] } | { why: string }> {
  const prefix = `refs/remotes/${remote}/`
  const unlisted = "the guard could not list this clone's tracking refs for the remote, so it cannot tell what the push republishes"
  let list: Awaited<ReturnType<EngineInterface['process']['run']>>
  try {
    list = await $.process.run(['git', 'for-each-ref', '--format=%(refname) %(objectname) %(symref)', prefix], {
      cwd: root,
      timeoutMs: 10_000,
    })
  } catch {
    return { why: unlisted }
  }
  if (list.exitCode !== 0 || list.isStdoutTruncated) return { why: unlisted }
  const reads: LiveRead[] = []
  for (const line of list.stdout.split('\n')) {
    if (line.trim() === '') continue
    const [ref, oid, symref] = line.trim().split(' ')
    if (!ref || !oid || !ref.startsWith(prefix)) return { why: unlisted }
    // `origin/HEAD` and the like: the ref it points at is read as itself.
    if (symref) {
      if (symref.startsWith(prefix)) continue
      return { why: `the tracking ref ${ref.slice('refs/remotes/'.length)} points outside the remote, so the guard cannot tell what the push republishes` }
    }
    reads.push({ base: ref, tracking: oid, live: [] })
  }
  // No tracking refs: nothing is excluded, so nothing is trusted.
  if (!reads.length) return { reads, said: [] }
  // Each tracking ref is read live as the ref it was fetched from (a custom
  // fetch refspec: `origin/pr/1` is the remote's `refs/pull/1/head`). Unset
  // reads exit 1; any other failure, or a cut read, is unreadable: ask.
  const unread = "the guard could not read the remote's fetch settings, so it cannot tell what the push republishes"
  let fetch: string[]
  try {
    const f = await $.process.run(['git', 'config', '--get-all', `remote.${remote}.fetch`], { cwd: root, timeoutMs: 10_000 })
    if ((f.exitCode !== 0 && f.exitCode !== 1) || f.isStdoutTruncated) return { why: unread }
    fetch = f.exitCode === 0 ? f.stdout.split('\n').map(l => l.trim()).filter(Boolean) : []
  } catch {
    return { why: unread }
  }
  const mapped = trackingSources(remote, fetch, reads.map(r => r.base))
  if ('why' in mapped) return { why: mapped.why }
  // `also`: branches the caller asks about, when no pattern covers them.
  const patterns = [...mapped.patterns, ...also.filter(a => !mapped.patterns.some(p => p === a || (p === 'refs/heads/*' && a.startsWith('refs/heads/'))))]
  const answers: (Map<string, string> | undefined)[] = []
  for (const url of urls) {
    const said = await liveRefs($, root, url, patterns)
    answers.push(said)
    for (const r of reads) {
      const live = liveSource(r.base, mapped.sources.get(r.base)!, said)
      if (live !== null && typeof live === 'object') return { why: live.why }
      r.live.push(live)
    }
  }
  return { reads, said: answers }
}

// A ref-set or tag push leaves out every commit any of the remote's tracking
// refs holds: null when the remote still has exactly what they say, else why
// the guard cannot trust them (an ask).
async function trackingState(
  $: EngineInterface,
  root: string,
  all: { reads: LiveRead[] } | { why: string },
): Promise<{ why: string } | null> {
  if ('why' in all) return all
  const { here, unchecked } = await liveHere($, root, all.reads)
  const checked = liveCheck(all.reads, here, unchecked)
  if ('why' in checked) return checked
  const why = refSetStaleWhy(checked.stale)
  return why === null ? null : { why }
}

// Every history, object, tree and policy read: a `git replace` object changes
// what git shows here, never what a push sends.
const GIT = ['git', '--no-replace-objects']

// The refs, HEAD and remotes of a repository as one text, or null unread.
async function markOf($: EngineInterface, root: string): Promise<string | null> {
  try {
    const refs = await $.process.run(['git', 'show-ref', '--head'], { cwd: root, timeoutMs: 10_000 })
    const head = await $.process.run(['git', 'symbolic-ref', '-q', 'HEAD'], { cwd: root, timeoutMs: 10_000 })
    const remotes = await $.process.run(['git', 'remote', '-v'], { cwd: root, timeoutMs: 10_000 })
    if (refs.isStdoutTruncated || refs.exitCode > 1 || remotes.exitCode !== 0) return null
    return [refs.stdout, head.stdout, remotes.stdout].join('\0')
  } catch {
    return null
  }
}

// One git read of the wider look, within its time: what it printed, or null
// when it failed, was cut, threw, timed out or came after `until`.
async function lookRead($: EngineInterface, root: string, argv: readonly string[], until: number): Promise<string | null> {
  try {
    const left = until - (await $.clock.now())
    if (left <= 0) return null
    const r = await $.process.run([...GIT, ...argv], { cwd: root, timeoutMs: Math.min(10_000, left) })
    return r.exitCode === 0 && !r.isStdoutTruncated && (await $.clock.now()) <= until ? r.stdout : null
  } catch {
    return null
  }
}

// The committed kivna/vault.json at one revision; 'unreadable' unless git
// shows it or its tree says it is not there.
async function policyAt($: EngineInterface, root: string, rev: string, until: number): Promise<VaultRead> {
  const file = GUARD.newWorkFolders.file
  const listed = await lookRead($, root, ['ls-tree', '--full-tree', rev, '--', file], until)
  if (listed === null) return 'unreadable'
  if (listed.trim() === '') return null
  const text = await lookRead($, root, ['show', `${rev}:${file}`], until)
  return text === null ? 'unreadable' : readVault(text)
}

// The commits of a range that change kivna/vault.json, or null unread.
async function policyCommits($: EngineInterface, root: string, revs: readonly string[], until: number): Promise<string[] | null> {
  const said = await lookRead($, root, ['log', '--root', '--full-history', '--format=%H', ...revs, '--', GUARD.newWorkFolders.file], until)
  return said === null ? null : [...new Set(said.split('\n').map(x => x.trim()).filter(Boolean))]
}

// The wider look (Look): clean only when every file in every commit it lists
// was read and none is private, by the rules of every kivna/vault.json in
// reach (the working tree's, HEAD's, each unpublished ref's, each of the
// remote's tracking refs', each version the commits themselves change). A
// private file is named. Any read that fails, is cut or runs out of time: why
// it is not clean. `known`: the work folders the destination is known to
// have; null: unknown, or a new one, so every work folder is new.
async function wideLook(
  $: EngineInterface,
  root: string,
  look: Look,
  own: string,
  home: string | undefined,
  known: readonly string[] | null,
): Promise<{ clean: true } | { hit: Hit } | { why: string }> {
  const until = (await $.clock.now()) + LOOK_MS
  const cannot = (what: string) => ({ why: `the guard could not ${what}, so it cannot tell whether a private file goes too` })
  // Leave out only what the remote is known to hold now. A read that failed
  // says nothing: not clean.
  let held: string[] | null = []
  const policies = new Set<string>()
  if (look.remote !== null) {
    const all = await readTracking($, root, look.remote, look.urls)
    if ('why' in all) return { why: all.why }
    const { here, unchecked } = await liveHere($, root, all.reads)
    if (unchecked.size || all.reads.some(x => x.live.some(o => o === undefined))) return cannot('read what the remote has now')
    held = heldNow(all.reads, here)
    for (const x of all.reads) {
      if (x.tracking) policies.add(x.tracking)
      for (const o of x.live) if (typeof o === 'string' && here.has(o)) policies.add(o)
    }
  }
  for (const src of look.srcs) {
    if (src === 'HEAD' || src.startsWith('-')) continue
    if ((await lookRead($, root, ['rev-parse', '-q', '--verify', `${src}^{commit}`], until)) === null) return cannot(`read ${src} as a commit`)
  }
  const revs = lookRevs(look, held)
  const refs = await lookRead($, root, [
    'for-each-ref',
    '--format=%(objectname) %(objecttype) %(*objectname) %(*objecttype) %(refname)',
    ...(look.wide ? ['refs/'] : ['refs/heads/', 'refs/tags/']),
  ], until)
  const listed = await lookRead($, root, ['rev-list', ...revs, '--'], until)
  if (refs === null || listed === null) return cannot('list what is not pushed yet')
  const unpublished = new Set(listed.split('\n').filter(Boolean))
  policies.add('HEAD')
  for (const src of look.srcs) if (!src.startsWith('-')) policies.add(src)
  for (const line of refs.split('\n').filter(Boolean)) {
    const [oid, type, peeled, peeledType, ref] = line.split(' ')
    // A tag of a file, a folder or another tag: no commit listing shows it.
    const commit = type === 'commit' ? oid : type === 'tag' && peeledType === 'commit' ? peeled : undefined
    if (!commit || !ref) return cannot('read every ref here as a commit')
    if (unpublished.has(commit)) policies.add(commit)
  }

  // --root: a first commit's files too, whatever log.showRoot says.
  const log = await lookRead($, root, ['log', '--root', '--format=', '--name-only', '-z', '--diff-merges=separate', ...revs, '--'], until)
  if (log === null) return cannot('list the files not pushed yet')
  const paths = [...new Set(log.split('\0').filter(Boolean))]
  if (paths.includes(GUARD.newWorkFolders.file)) {
    const versions = await policyCommits($, root, revs, until)
    if (versions === null) return cannot(`read every version of ${GUARD.newWorkFolders.file}`)
    for (const v of versions) policies.add(v)
  }
  if (policies.size > LOOK_TIPS) return cannot(`read ${GUARD.newWorkFolders.file} at every branch here (more than ${LOOK_TIPS})`)
  const reads: VaultRead[] = [await readVaultFile($, `${root}/${GUARD.newWorkFolders.file}`)]
  for (const rev of policies) {
    const said = await policyAt($, root, rev, until)
    reads.push(said)
    if (said === 'unreadable') break
  }
  const vault = usableVault(await resolveVault($, reads, own, home), root, home)
  if (vault.unusable.length) return { why: vault.unusable[0]!.reason }
  const workNotes = reads.some(x => x !== null && x !== 'unreadable' && x.workNotes)
  const slugs = workNotes ? new Set(known ?? []) : null
  for (const p of paths) {
    const reason =
      privateReason(p, slugs, GUARD, vault.privatePaths) ??
      (inVault(`${root}/${p}`, home, vault) ? 'inside the private vault' : undefined)
    if (reason) return { hit: { path: p, reason } }
  }
  return (await $.clock.now()) <= until ? { clean: true } : cannot('finish looking in time')
}

// The repository's real top folder, or null when it cannot be told.
async function realTop($: EngineInterface, root: string): Promise<string | null> {
  try {
    return (await $.fs.stat(root, { resolve: true }))?.realPath ?? null
  } catch {
    return null
  }
}

// What a ref this line creates will be, and the commit it is created from now:
// a start it names, the ref an earlier step creates, or the one remote branch
// of its name git takes when `switch` or `checkout` names none. null: it
// cannot be settled.
async function createdFrom(
  $: EngineInterface,
  root: string,
  src: string,
  steps: readonly { ref: string; start: string | null }[],
): Promise<{ ref: string; oid: string } | null> {
  const names = (name: string, ref: string) => ref === name || ref.replace(/^refs\//, '') === name || ref.replace(/^refs\/(?:heads|tags)\//, '') === name
  const read = async (argv: string[]): Promise<string | null> => {
    const r = await $.process.run([...GIT, ...argv], { cwd: root, timeoutMs: 10_000 })
    return r.exitCode === 0 && !r.isStdoutTruncated ? r.stdout.trim() || null : null
  }
  let want = src
  let left = steps
  let ref: string | null = null
  for (;;) {
    const hits = left.filter(m => names(want, m.ref))
    const hit = hits[hits.length - 1]
    // A branch and a tag of one name: which is sent is not certain.
    if (hit && hits.some(m => m.ref !== hit.ref)) return null
    if (!hit) {
      const oid = ref === null ? null : await read(['rev-parse', '-q', '--verify', `${want}^{commit}`])
      return ref !== null && oid !== null ? { ref, oid } : null
    }
    ref ??= hit.ref
    if (hit.start === null) {
      const found = ((await read(['for-each-ref', '--format=%(refname)', `refs/remotes/*/${hit.ref.slice('refs/heads/'.length)}`])) ?? '').split('\n').filter(Boolean)
      const oid = found.length === 1 ? await read(['rev-parse', '-q', '--verify', `${found[0]}^{commit}`]) : null
      return oid === null ? null : { ref, oid }
    }
    left = left.slice(0, left.lastIndexOf(hit))
    want = hit.start
  }
}

// Which repository is in a folder: its first commits and its remotes. A
// lasting choice is for that one, never for another put in its place.
async function repoIdentity($: EngineInterface, root: string, remotes: string): Promise<string | null> {
  const first = await lookRead($, root, ['rev-list', '--max-parents=0', 'HEAD'], (await $.clock.now()) + 10_000)
  const roots = (first ?? '').split('\n').filter(Boolean).sort()
  return roots.length ? scrub(`${roots.join(',')} ${remotes.trim().split(/\s*\n\s*/).sort().join(' ')}`) : null
}

// When every asking finding is a push the wider look can settle: those a
// stored choice passes (its look clean again now), and the one project the
// rest may be always allowed for. Otherwise nothing passes, nothing is offered.
type Offer = { top: string; repo: string }
async function settle(
  $: EngineInterface,
  seenNow: Observed,
  own: string,
): Promise<{ passed: Set<Finding>; offer: Offer | null }> {
  const none = { passed: new Set<Finding>(), offer: null }
  const looks = seenNow.findings
    .filter(f => f.verdict === 'ask')
    .map(finding => ({ finding, facts: seenNow.factsOf.get(finding) ?? null }))
    .map(a => ({ ...a, look: lookFor(a.finding, a.facts) }))
  if (looks.some(x => x.look === null)) return none
  const home = await $.env.get('HOME')
  const passed = new Set<Finding>()
  const offers = new Map<string, Offer>()
  for (const { finding, facts, look } of looks) {
    const root = facts!.root
    const top = await realTop($, root)
    const repo = await repoIdentity($, root, facts!.remotes)
    if (top === null || repo === null) return none
    // A submodule set up here: a push may send its repository as well.
    const subs = await $.process.run(['git', 'config', '--get-regexp', '^submodule\\..*\\.(url|active)$'], { cwd: root, timeoutMs: 10_000 })
    if (subs.exitCode !== 1) return none
    if (!('clean' in (await wideLook($, root, look!, own, home, facts!.workBaseUnknown ? null : facts!.knownWorkSlugs)))) return none
    let chosen = false
    try {
      const kept = await $.store.get(alwaysKey(top))
      chosen = alwaysChoice(kept)?.repo === repo
      // Another repository in the same folder: the old choice is dropped.
      if (kept !== undefined && kept !== null && !chosen) await $.store.delete(alwaysKey(top))
    } catch {
      // unreadable: no choice
    }
    if (chosen) passed.add(finding)
    else offers.set(top, { top, repo })
  }
  return { passed, offer: offers.size === 1 ? [...offers.values()][0]! : null }
}

// One read of everything a command line's git steps would do here.
type Observed = {
  ops: GitOp[]
  findings: Finding[]
  factsOf: Map<Finding, RepoFacts | null>
  // Per repository a push was read in: what its refs and remotes were (null:
  // unread).
  marks: Map<string, string | null>
}

// A push it could not read: it asks.
const unreadPush = (op: GitOp, why: string, home: string | undefined): Finding =>
  assess({ ...op, dryRun: false, push: { ...op.push!, opaque: op.push!.opaque ?? why, noLook: true } }, null, home)

// Reads git for each step of the command. `key`: set in `asking` once the
// command holds a push, so a failure from there on refuses.
async function observe($: EngineInterface, command: string, own: string, key: string): Promise<Observed> {
  const cwd = await $.session.cwd()
  const home = await $.env.get('HOME')
  const ops = await readOps($, command, cwd, home)
  const sends = ops.some(o => o.push && !o.dryRun)
  if (sends) asking.add(key)
  const findings: Finding[] = []
  const factsOf = new Map<Finding, RepoFacts | null>()
  const marks = new Map<string, string | null>()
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
          const why = `git runs in or after \`${dir}\`, which is not a folder the guard can see: a \`cd\` into it fails and git runs in the folder before it, which the guard cannot name`
          op.unknownRepo = why
          if (op.push) op.push.opaque ??= why
          break
        }
      }
      // A folder written with a `..` lands where the file system says, not
      // where the name reads: git says whether both are one work tree.
      if (!op.unknownRepo && op.rawCwd) {
        const tops: string[] = []
        for (const dir of [op.cwd, op.rawCwd]) {
          const at = await $.process.run(['git', '-C', dir, 'rev-parse', '--show-toplevel'], { timeoutMs: 10_000 }).catch(() => null)
          tops.push(at === null || at.isStdoutTruncated ? `unread ${dir}` : `${at.exitCode} ${at.stdout}`)
        }
        if (tops[0] !== tops[1]) {
          op.unknownRepo = `git runs in \`${op.rawCwd}\`, which a link may land in another folder than its name says, so the guard cannot name its repository`
          if (op.push) op.push.opaque ??= op.unknownRepo
        }
      }
      // Git runs in a repository the guard cannot name (find -execdir,
      // `git -C {}`): no read of this one says where it goes. It asks.
      if (op.unknownRepo) {
        findings.push(assess(op, null, home))
        continue
      }
      // A dry run the guard read whole sends nothing: no fact changes that.
      if (op.push && op.dryRun) {
        const dry = assess(op, null, home)
        if (dry.verdict === 'pass') {
          findings.push(dry)
          continue
        }
      }
      // Every push reads its own facts: two that look alike may run with other
      // settings (`-c`, `--git-dir`). A forced add's depend on its pathspecs
      // (the ignored files).
      const shift = op.before?.shift
      const key = op.push ? `push\0${n}` : `${op.kind}\0${op.cwd}\0${stagesIgnored(op) ? op.text : ''}`
      if (!cache.has(key)) {
        // The facts this op needs, by plain git reads. 'none': not a git
        // repo (the command cannot stage anything). `$.process.run` is
        // spelled at each call, as the host reads it from source.
        let facts: RepoFacts | 'none' | null
        try {
          const T = 10_000
          const top = await $.process.run(['git', 'rev-parse', '--show-toplevel'], { cwd: op.cwd, timeoutMs: T })
          if (top.exitCode !== 0) facts = 'none'
          else {
            const root = top.stdout.replace(/\n$/, '')
            // On a push, every git read below fails closed: a throw or
            // timeout makes the plan opaque or the fact unknown (asks),
            // never the text-only pass. `unread` names the first such
            // read that decides where or what the push sends.
            let unread: string | null = null
            let remotes = ''
            // A cut read is not a read, nor is a failed one: on a push,
            // only exit 0 with every byte counts.
            const fullRead = (r: { exitCode: number; isStdoutTruncated: boolean }) =>
              r.exitCode === 0 && !r.isStdoutTruncated
            try {
              const rv = await $.process.run(['git', 'remote', '-v'], { cwd: root, timeoutMs: T })
              if (op.push && !fullRead(rv)) unread = "the guard could not read the repo's remotes"
              else remotes = rv.stdout
            } catch (err) {
              if (!op.push) throw err
              unread = "the guard could not read the repo's remotes"
            }
            // What the branches, tags, HEAD and remotes are before any read
            // below, to compare with just before the push runs.
            if (op.push && !marks.has(root)) marks.set(root, await markOf($, root))
            // Is each GitHub remote (and a push's URL as written) private?
            const target = op.push?.remote
            const visibility = await askGithub($, [
              ...publicRemotes(remotes),
              ...(target && githubRepo(target) ? [target] : []),
            ])
            let status: string | null = null
            let ignored: string | null | undefined
            let pushPaths: string[] | null = null
            let plan: PushPlan | null = null
            // push: the range it publishes, once listed; and for a ref set, the
            // commits the remote's branches are at.
            let outgoing: string[] | null = null
            let setBases: string[] = []
            // Sources not there yet that the line's own steps create: the ref
            // each will be, and the commit it is created from.
            const made = new Map<string, { ref: string; oid: string }>()
            const readable = (src: string) => made.get(src)?.oid ?? src
            // push: the current branch's ref (refs/heads/<name>), null when detached.
            let headRef: string | null = null
            // The base trees for the new-folder rule: HEAD for stage and
            // commit; for a push, what each destination branch has on that
            // remote. A push destination with no readable base leaves the
            // new-folder judgement unknown, which assess asks about.
            let workBaseUnknown = false
            const bases: string[] = op.push ? [] : ['HEAD']
            if (op.push) {
              try {
                // Exit 1: a detached HEAD (no current branch). Any other
                // failure, or a cut answer, is unread.
                const head = await $.process.run(['git', 'symbolic-ref', '-q', 'HEAD'], { cwd: root, timeoutMs: T })
                if (fullRead(head)) headRef = head.stdout.trim() || null
                else if (head.exitCode !== 1 || head.isStdoutTruncated) {
                  unread ??= 'the guard could not read the current branch'
                }
              } catch {
                unread ??= 'the guard could not read the current branch'
              }
              // Where a bare push goes from this branch, as git names it.
              let defaultRemote: string | null = null
              if (op.push.remote === null && headRef === null) {
                // Detached: no branch to ask about, remote.pushDefault decides.
                try {
                  const d = await $.process.run(['git', 'config', '--get', 'remote.pushDefault'], { cwd: root, timeoutMs: T })
                  if (fullRead(d)) defaultRemote = d.stdout.trim() || null
                  else if (d.exitCode !== 1) unread ??= 'the guard could not read which remote a push goes to here'
                } catch {
                  unread ??= 'the guard could not read which remote a push goes to here'
                }
              }
              if (op.push.remote === null && headRef !== null) {
                try {
                  const name = await $.process.run(['git', 'for-each-ref', '--format=%(push:remotename)', headRef], {
                    cwd: root,
                    timeoutMs: T,
                  })
                  // Empty: no push remote configured (then `origin`).
                  if (fullRead(name)) defaultRemote = name.stdout.trim() || null
                  else unread ??= 'the guard could not read which remote this branch pushes to'
                } catch {
                  unread ??= 'the guard could not read which remote this branch pushes to'
                }
              }
              defaultRemote ??= onlyRemote(remotes)
              // No refspec and no ref set: git config decides what goes
              // (remote.<name>.mirror, remote.<name>.push, push.default).
              // Unset reads exit 1; any other failure (a value git cannot
              // read as a bool exits 128) leaves it null, which asks.
              let config: PushConfig | null = null
              if (needsPushConfig(op.push)) {
                try {
                  const name = pushRemoteName(op.push, defaultRemote)
                  const rp = await $.process.run(['git', 'config', '--get-all', `remote.${name}.push`], {
                    cwd: root,
                    timeoutMs: T,
                  })
                  const pd = await $.process.run(['git', 'config', '--get', 'push.default'], { cwd: root, timeoutMs: T })
                  // --type=bool: git reads its own bool forms (yes, on, 1,
                  // a bare key) and prints true or false.
                  const mi = await $.process.run(['git', 'config', '--type=bool', '--get', `remote.${name}.mirror`], {
                    cwd: root,
                    timeoutMs: T,
                  })
                  // A cut read is not a read: unreadable, which asks.
                  const read = (r: { exitCode: number; isStdoutTruncated: boolean }) =>
                    (r.exitCode === 0 || r.exitCode === 1) && !r.isStdoutTruncated
                  if (read(rp) && read(pd) && read(mi)) {
                    config = {
                      remotePush: rp.exitCode === 0 ? rp.stdout.split('\n').map(l => l.trim()).filter(Boolean) : [],
                      pushDefault: pd.exitCode === 0 ? pd.stdout.trim() || null : null,
                      mirror: mi.exitCode === 0 && mi.stdout.trim() === 'true',
                    }
                  }
                } catch {
                  config = null
                }
              }
              plan = pushPlan(op.push, remotes, defaultRemote, config, visibility)
              // Where it goes was read before the line's own steps: after one
              // that changes branch, or for gh, it may be another remote.
              if (plan.kind === 'none' && !op.push.deleting && op.push.remote === null && (op.push.gh || shift) && publicRemotes(remotes, visibility).length) {
                plan = { kind: 'opaque', why: 'this push may go to another remote than the one this branch uses now, and one of them is not known to be private' }
              }
              // What a fetch or pull before it brings in is on that remote: only
              // a push back to the same one publishes none of it.
              const brought = (op.before?.from ?? []).filter(f => f.merged || shift || sendsFetched(op.push!, remotes))
              if (plan.kind !== 'none' && brought.length) {
                let usual: string | null = null
                if (brought.some(f => f.remote === null) && headRef !== null) {
                  try {
                    const up = await $.process.run(['git', 'for-each-ref', '--format=%(upstream:remotename)', headRef], { cwd: root, timeoutMs: T })
                    usual = fullRead(up) ? up.stdout.trim() || onlyRemote(remotes) || 'origin' : null
                  } catch {
                    usual = null
                  }
                }
                const to = pushRemoteName(op.push, defaultRemote)
                if (brought.some(f => (f.remote === '*' ? onlyRemote(remotes) : f.remote ?? usual) !== to)) {
                  plan = {
                    kind: 'opaque',
                    why: `a fetch or pull earlier in this line brings in commits from somewhere other than ${to}, which the guard cannot see before it runs`,
                    ...(plan.urls ? { urls: plan.urls } : {}),
                  }
                }
              }
              // A push that sends submodules too publishes repositories the
              // guard has not read, wherever this one goes.
              if (!op.push.deleting && !['no', 'check'].includes(op.push.recurse ?? '')) {
                let sends: boolean
                try {
                  const sm = await $.process.run(
                    ['git', 'config', '--get-regexp', '^(push\\.recursesubmodules|submodule\\.(recurse|.*\\.(url|active)))$'],
                    { cwd: root, timeoutMs: T },
                  )
                  sends = sm.exitCode === 1 ? false : !fullRead(sm) || sendsSubmodules(op.push.recurse, sm.stdout)
                } catch {
                  sends = true
                }
                if (sends) {
                  plan = {
                    kind: 'opaque',
                    why: 'this push can send submodules too, whose repositories the guard does not check',
                    ...(plan.kind !== 'none' && plan.urls ? { urls: plan.urls } : {}),
                  }
                }
              }
              // Each source is a commit, or no listing shows its files. One not
              // there yet that this line creates (`git switch -c x`) is read as
              // the commit it is created from; the wide look below covers what
              // else those steps may bring.
              if (plan.kind === 'revs') {
                for (const src of plan.revs.slice(0, plan.revs.indexOf('--not'))) {
                  if (src === 'HEAD' || src.startsWith('-')) continue
                  try {
                    const c = await $.process.run([...GIT, 'rev-parse', '-q', '--verify', `${src}^{commit}`], { cwd: root, timeoutMs: T })
                    if (c.exitCode === 0) continue
                    const any = await $.process.run([...GIT, 'rev-parse', '-q', '--verify', src], { cwd: root, timeoutMs: T })
                    if (any.exitCode !== 0) {
                      const from = await createdFrom($, root, src, op.before?.made ?? [])
                      if (from === null) {
                        plan = { kind: 'opaque', why: `${src} is not here yet and the guard could not read what it will be made from, so it cannot list the files this push sends`, urls: plan.urls }
                        break
                      }
                      made.set(src, from)
                      continue
                    }
                  } catch {
                    // unread: asks
                  }
                  plan = { kind: 'opaque', why: `${src} is not a commit the guard can read, so it cannot list the files this push sends`, urls: plan.urls }
                  break
                }
              }
              // Each destination branch's remote-tracking ref
              // (refs/remotes/<remote>/<branch>), never another branch.
              // A tag or other ref outside refs/heads/ has none:
              // `unbased`, read as a ref set is (below).
              const tracked: string[] = []
              let unbased = false
              if (plan.kind === 'revs') {
                if (plan.dsts === null) workBaseUnknown = true
                const srcs = plan.revs.slice(0, plan.revs.indexOf('--not'))
                for (const [k, dst] of (plan.dsts ?? []).entries()) {
                  // Where it goes, as a full ref when the guard can name
                  // one: a short name with no colon is its source's own
                  // ref (`git push origin v1` is refs/tags/v1); one
                  // written after a colon (`feature:v1`, `src:heads/main`)
                  // is what the remote has by that name first, read live.
                  // rev-parse exit 1: no such ref, so git sends nothing
                  // from it and it is read as before.
                  let to = dst
                  if (shortDestination(dst)) {
                    let srcRef: string | null = made.get(srcs[k]!)?.ref ?? null
                    if (srcRef === null) try {
                      const full = await $.process.run(
                        ['git', 'rev-parse', '--verify', '-q', '--symbolic-full-name', srcs[k]!],
                        { cwd: root, timeoutMs: T },
                      )
                      if (fullRead(full)) srcRef = full.stdout.trim() || null
                      else if (full.exitCode !== 1 || full.isStdoutTruncated) {
                        unread ??= 'the guard could not read which ref this push sends'
                      }
                    } catch {
                      unread ??= 'the guard could not read which ref this push sends'
                    }
                    if (plan.written?.[k]) {
                      const said: (Map<string, string> | undefined)[] = []
                      for (const url of plan.urls) said.push(await liveRefs($, root, url, destinationCandidates(dst)))
                      const ref = writtenDestination(dst, said, srcRef)
                      if (typeof ref === 'object') unread ??= ref.why
                      else to = ref
                    } else to = sourceDestination(dst, srcRef)
                  }
                  if (unbasedDestination(to)) {
                    unbased = true
                    workBaseUnknown = true
                    continue
                  }
                  let b = destinationBase(plan.remote, to, headRef)
                  if (dst === PUSH_DST && headRef !== null) {
                    // A bare push: git names the branch it updates.
                    try {
                      const at = await $.process.run(['git', 'for-each-ref', '--format=%(push)', headRef], {
                        cwd: root,
                        timeoutMs: T,
                      })
                      // Empty: git names none, so no base (unknown).
                      if (fullRead(at)) {
                        const ref = at.stdout.trim()
                        b = ref.startsWith(`refs/remotes/${plan.remote}/`) ? ref : null
                      } else unread ??= 'the guard could not read which branch this push updates'
                    } catch {
                      unread ??= 'the guard could not read which branch this push updates'
                    }
                  }
                  if (b === null) workBaseUnknown = true
                  else if (!tracked.includes(b)) tracked.push(b)
                }
              }
              // A read that decides where or what the push sends failed:
              // ask. Only a push to a named remote that is not public
              // (or a delete) still passes, as the head reads do not
              // change it.
              if (unread !== null && !(plan.kind === 'none' && op.push.remote !== null && remotes !== '')) {
                const look = lookOf(plan, op.push)
                plan = {
                  kind: 'opaque',
                  why: `${unread}, so it cannot tell where or what this push sends`,
                  ...(plan.kind === 'none' || !plan.urls ? {} : { urls: plan.urls }),
                  // Where and what are both in doubt: the widest look.
                  ...(look ? { look: { ...look, remote: null, wide: true } } : {}),
                }
              }
              // The wider look for a push read this far and no further.
              const planned = lookOf(plan, op.push)
              const look = planned ? { look: planned } : {}
              if (plan.kind === 'revs') {
                // Tracking refs can be stale (the remote rewound since the
                // last fetch). What each guarded push URL has now, live;
                // a failed, timed-out or cut read leaves it undefined.
                let revs = plan.revs
                // Every tracking ref of the remote, read live.
                const prefix = `refs/remotes/${plan.remote}/`
                const heads = tracked.map(b => `refs/heads/${b.slice(prefix.length)}`)
                const all = await readTracking($, root, plan.remote, plan.urls, heads)
                // What each destination branch has now.
                const known: string[] = []
                if (tracked.length) {
                  const reads: LiveRead[] = []
                  // Every read here fails closed: a throw or timeout leaves
                  // it unavailable, which liveCheck turns into an ask.
                  for (const b of tracked) {
                    let tracking: string | null | undefined
                    try {
                      const tr = await $.process.run([...GIT, 'rev-parse', '-q', '--verify', `${b}^{commit}`], {
                        cwd: root,
                        timeoutMs: T,
                      })
                      tracking = tr.exitCode === 0 ? tr.stdout.trim() || null : null
                    } catch {
                      tracking = undefined
                    }
                    reads.push({ base: b, tracking, live: [] })
                  }
                  for (const [u, url] of plan.urls.entries()) {
                    const said = 'said' in all && all.said.length ? all.said[u] : await liveRefs($, root, url, heads)
                    reads.forEach((r, i) => r.live.push(said === undefined ? undefined : said.get(heads[i]!) ?? null))
                  }
                  // Which live commits this clone has.
                  const { here, unchecked } = await liveHere($, root, reads)
                  const checked = liveCheck(reads, here, unchecked)
                  if ('why' in checked) {
                    plan = { kind: 'opaque', why: checked.why, urls: plan.urls, ...look }
                  } else {
                    // A stale destination's base is its live commit; one
                    // gone there has no base.
                    for (const b of tracked) {
                      const st = checked.stale.find(x => x.base === b)
                      const now = st ? st.oid : reads.find(x => x.base === b)?.tracking
                      if (now) known.push(now)
                      const at = reads.find(x => x.base === b)
                      // Neither here nor on the remote: a new branch, no base.
                      if (st === undefined && at?.tracking === null) workBaseUnknown = true
                      else if (st === undefined) bases.push(b)
                      else if (st.oid !== null) bases.push(st.oid)
                      else workBaseUnknown = true
                    }
                  }
                }
                if (plan.kind === 'revs' && (op.push.sets.length || unbased)) {
                  // A ref set (--all, --branches, --mirror, --tags), or a
                  // tag or other ref outside refs/heads/ named by
                  // refspec, is measured against every tracking ref of
                  // the remote (`--remotes=<remote>`), not a named
                  // destination, so each of those is read live too: any
                  // that is not what the remote has now asks.
                  const stale = await trackingState($, root, all)
                  if (stale !== null) plan = { kind: 'opaque', why: stale.why, urls: plan.urls, ...look }
                  // Each of those branches may be the destination: its own
                  // private list counts.
                  else if ('reads' in all) setBases = [...new Set(all.reads.flatMap(x => (x.tracking ? [x.tracking] : [])))]
                } else if (plan.kind === 'revs') {
                  // Leave out only what the remote is known to hold now: a stale
                  // tracking ref of any branch, or its symbolic HEAD, would hide
                  // commits it no longer has. Refs it could not read hide none.
                  if ('why' in all) revs = heldRange(revs, known)
                  else {
                    const held = heldNow(all.reads, (await liveHere($, root, all.reads)).here)
                    revs = heldRange(revs, held === null ? null : [...new Set([...known, ...held])])
                  }
                }
                revs = revs.map(readable)
                // A push of the current branch after a change of branch: the one
                // changed to may be where it goes, and its folders count too.
                if ((plan.kind === 'revs' && plan.dsts?.some(d => d === CURRENT_DST || d === PUSH_DST)) || op.push.gh) {
                  for (const on of op.before?.on ?? []) {
                    const at = 'reads' in all ? all.reads.find(x => x.base === `${prefix}${on}`) : undefined
                    if (on === null || !at?.tracking || at.live.some(o => o !== at.tracking)) workBaseUnknown = true
                    else if (!bases.includes(at.base)) bases.push(at.base)
                  }
                }
                if (plan.kind === 'revs') {
                  // What this push publishes: its source refs, less every
                  // commit THAT remote has. A failed, cut, thrown or
                  // timed-out list stays null: assess asks. -z: names
                  // as written, never git's C-quoting (`"\303\251.png"`).
                  // --diff-merges=separate: a merge lists what it changes
                  // against each parent, so a file only a merge brings (a
                  // conflict resolution) is listed too.
                  if (!revs.length || revs[0] === '--not') pushPaths = []
                  else try {
                    const log = await $.process.run(
                      [...GIT, 'log', '--root', '--format=', '--name-only', '-z', '--diff-merges=separate', ...revs, '--'],
                      { cwd: root, timeoutMs: T },
                    )
                    pushPaths =
                      log.exitCode === 0 && !log.isStdoutTruncated
                        ? [...new Set(log.stdout.split('\0').filter(Boolean))]
                        : null
                    outgoing = revs
                  } catch {
                    pushPaths = null
                  }
                }
              }
            } else {
              const st = await $.process.run(['git', 'status', '--porcelain=v1', '-z', '--untracked-files=all'], {
                cwd: root,
                timeoutMs: T,
              })
              status = fullRead(st) ? st.stdout : null
              if (stagesIgnored(op)) {
                // -f stages ignored files too, which status does not
                // list. git matches the pathspecs as `git add` would, from
                // where it runs; a sweep with none lists the whole repo.
                // A failed or cut listing stays null: assess asks.
                ignored = null
                try {
                  const specs = op.specs.filter(s => !s.unreadable && !s.raw.startsWith(GUARD.notesPrefix))
                  const whole = op.isOpaque || specs.length === 0
                  const ls = await $.process.run(
                    [
                      'git', 'ls-files', '-z', '--others', '--ignored', '--exclude-standard', '--full-name',
                      ...(whole ? [] : ['--', ...specs.map(s => (s.raw.startsWith('~') ? s.abs : s.raw))]),
                    ],
                    { cwd: whole ? root : op.cwd, timeoutMs: T },
                  )
                  if (ls.exitCode === 0 && !ls.isStdoutTruncated) ignored = ls.stdout
                } catch {
                  ignored = null
                }
              }
            }
            // Known slugs: those every base tree has (new to any one is
            // new). The new-work-folder rule: only where the repo keeps
            // its working notes in the vault, as a base tree's committed
            // file OR the working tree's says. The same change cannot
            // switch it off: a deleted or broken working copy leaves a
            // committed "vault" standing. Missing or unreadable: no.
            let knownWorkSlugs: string[] | null = null
            let vaultWorkNotes = false
            // Where the private vault is: what every copy of the file
            // read here says (base trees and the working tree).
            const vaultReads: VaultRead[] = []
            // A committed copy git would not show (nonzero exit) is absent
            // only when that tree has no such path, as `git ls-tree` says
            // (never git's error text, which is translated); any other
            // failure (a bad object, a read error, a listing that throws
            // or times out) is not "absent": the copy is unreadable, so
            // its private paths ask, wherever it is read.
            const absentAt = async (rev: string) => {
              try {
                const has = await $.process.run([...GIT, 'ls-tree', '--full-tree', rev, '--', GUARD.newWorkFolders.file], {
                  cwd: root,
                  timeoutMs: T,
                })
                return fullRead(has) && has.stdout.trim() === ''
              } catch {
                return false
              }
            }
            // A push also reads HEAD's committed copy and each pushed
            // revision's: add-only (never a base, never a slug), so a
            // first push of a new branch keeps what the branch itself
            // commits when the working copy is deleted or broken.
            if (op.push && plan?.kind === 'revs') {
              const at = plan.revs.indexOf('--not')
              const pushed = (at < 0 ? plan.revs : plan.revs.slice(0, at)).filter(r => !r.startsWith('-'))
              // A ref set (--all/--branches, --mirror, --tags) sends every
              // tip it names, each with its own committed copy: read them
              // all. A listing that fails or runs past MAX_TIPS, or a tip
              // whose copy cannot be read, asks.
              const tips = new Set<string>()
              let setWhy: string | null = null
              if (op.push.sets.length) {
                const patterns = [
                  ...new Set(op.push.sets.map(s => (s === '--branches' ? 'refs/heads/' : s === '--tags' ? 'refs/tags/' : 'refs/'))),
                ]
                try {
                  const list = await $.process.run([...GIT, 'for-each-ref', '--format=%(objectname) %(objecttype) %(*objecttype)', ...patterns], {
                    cwd: root,
                    timeoutMs: T,
                  })
                  if (!fullRead(list)) setWhy = 'the guard could not list the refs this push sends'
                  else {
                    const refs = list.stdout.split('\n').map(x => x.trim().split(' ')).filter(x => x[0])
                    const oids = [...new Set(refs.map(x => x[0]!))]
                    if (refs.some(([, type, peeled]) => type !== undefined && type !== 'commit' && !(type === 'tag' && peeled === 'commit'))) {
                      setWhy = 'a ref this push sends is not a commit, so the guard cannot list its files'
                    } else if (oids.length > MAX_TIPS) {
                      setWhy = `this push sends ${oids.length} ref tips, more than the ${MAX_TIPS} whose ${GUARD.newWorkFolders.file} the guard reads`
                    } else for (const oid of oids) tips.add(oid)
                  }
                } catch {
                  setWhy = 'the guard could not list the refs this push sends'
                }
              }
              if (setBases.length > MAX_TIPS) setWhy = `the remote has ${setBases.length} branches, more than the ${MAX_TIPS} whose ${GUARD.newWorkFolders.file} the guard reads`
              // Each version of the file the outgoing commits themselves change:
              // one that adds a private path and a later one that drops it.
              let versions: string[] = []
              if (setWhy === null && outgoing !== null && pushPaths?.includes(GUARD.newWorkFolders.file)) {
                const found = await policyCommits($, root, outgoing, (await $.clock.now()) + LOOK_MS)
                if (found === null || found.length > MAX_TIPS) setWhy = `the guard could not read every version of ${GUARD.newWorkFolders.file} this push sends`
                else versions = found
              }
              for (const rev of [...new Set(['HEAD', ...pushed.map(readable), ...tips, ...setBases, ...versions])]) {
                if (setWhy !== null) break
                if (bases.includes(rev)) continue
                try {
                  const copy = await $.process.run([...GIT, 'show', `${rev}:${GUARD.newWorkFolders.file}`], {
                    cwd: root,
                    timeoutMs: T,
                  })
                  if (copy.exitCode === 0 && !copy.isStdoutTruncated) {
                    vaultWorkNotes ||= workNotesInVault(copy.stdout)
                    vaultReads.push(readVault(copy.stdout))
                  } else if (copy.exitCode === 0) {
                    // cut: unreadable, which asks; on a ref-set tip, it asks
                    workBaseUnknown = true
                    if (tips.has(rev)) setWhy = `the guard could not read ${GUARD.newWorkFolders.file} at a ref this push sends`
                    else vaultReads.push('unreadable')
                  } else if (!(await absentAt(rev))) {
                    // A copy git would not show that is not absent: on a
                    // ref-set tip it asks, as a cut or thrown read does;
                    // at HEAD or a named pushed revision it is unreadable,
                    // which asks too.
                    if (tips.has(rev)) {
                      workBaseUnknown = true
                      setWhy = `the guard could not read ${GUARD.newWorkFolders.file} at a ref this push sends`
                    } else vaultReads.push('unreadable')
                  }
                } catch {
                  // Thrown or timed out: as a thrown base read, the
                  // work-folder judgement is unknown (asks on one); on a
                  // ref-set tip, it asks; at HEAD or a named pushed
                  // revision the copy is unreadable, which asks too (a
                  // policy the guard does not know can hide private paths).
                  workBaseUnknown = true
                  if (tips.has(rev)) setWhy = `the guard could not read ${GUARD.newWorkFolders.file} at a ref this push sends`
                  else vaultReads.push('unreadable')
                }
              }
              if (setWhy !== null) {
                plan = { kind: 'opaque', why: `${setWhy}, so it cannot tell which paths each keeps private`, urls: plan.urls }
              }
            }
            // On a push a thrown or timed-out read leaves the base unknown
            // (assess asks on work folders); stage and commit keep their
            // text-only fallback.
            for (const b of bases) {
              let tree: Awaited<ReturnType<EngineInterface['process']['run']>> | null = null
              try {
                tree = await $.process.run([...GIT, 'ls-tree', '-d', '--name-only', '-z', b, WORK_ROOT], {
                  cwd: root,
                  timeoutMs: T,
                })
              } catch (err) {
                if (!op.push) throw err
              }
              if (tree !== null && fullRead(tree)) {
                const slugs = slugsFrom(tree.stdout)
                knownWorkSlugs = knownWorkSlugs === null ? slugs : knownWorkSlugs.filter(x => slugs.includes(x))
              } else if (op.push) workBaseUnknown = true
              // A repository with no commit yet has no copy to read.
              else if ((await $.process.run(['git', 'rev-parse', '-q', '--verify', 'HEAD'], { cwd: root, timeoutMs: T })).exitCode !== 0) continue
              // Its folders unread or not, every base's copy: its private_paths and vault add up.
              try {
                const committed = await $.process.run([...GIT, 'show', `${b}:${GUARD.newWorkFolders.file}`], {
                  cwd: root,
                  timeoutMs: T,
                })
                if (committed.exitCode === 0 && !committed.isStdoutTruncated) {
                  vaultWorkNotes ||= workNotesInVault(committed.stdout)
                  vaultReads.push(readVault(committed.stdout))
                } else if (committed.exitCode === 0 || !(await absentAt(b))) {
                  // Cut, or not shown and not absent: unreadable, which asks.
                  vaultReads.push('unreadable')
                }
              } catch {
                // Thrown or timed out: the copy is unreadable, which asks
                // (a policy the guard does not know can hide private
                // paths); on a push the base is unknown too.
                vaultReads.push('unreadable')
                if (op.push) workBaseUnknown = true
              }
            }
            const here = await readVaultFile($, `${root}/${GUARD.newWorkFolders.file}`)
            if (here !== null && here !== 'unreadable') vaultWorkNotes ||= here.workNotes
            vaultReads.push(here)
            const vault = await resolveVault($, vaultReads, own, home)
            facts = {
              root,
              remotes,
              status,
              ignored,
              pushPaths,
              knownWorkSlugs,
              vaultWorkNotes,
              vault,
              visibility,
              pushPlan: plan,
              ...(workBaseUnknown ? { workBaseUnknown } : {}),
            }
          }
        } catch (err) {
          // No process access (tests, a host without it) or git would not
          // start: judge from the command text and the path list alone.
          facts = null
          $.ui.log(`overtone guard: git facts unavailable, text only (${String(err).slice(0, 120)})`, { to: 'debug' })
        }
        cache.set(key, facts)
      }
      const facts = cache.get(key)
      if (facts === 'none') {
        // Not in a work tree: nothing to stage or commit. A push still sends
        // (a bare repository, --git-dir, one this line makes): it asks.
        if (op.push) findings.push(unreadPush(op, 'git found no work tree there, so the guard cannot tell which repository this push sends', home))
        continue
      }
      if (!facts && op.push) {
        findings.push(unreadPush(op, 'the guard could not run git to read this repository', home))
        continue
      }
      // An alias the guard could not read, with no git to say whether the
      // repo has a public remote: not asked about (text mode passes
      // what it cannot place).
      if (!facts && op.alias !== undefined) continue
      // Text mode: the session project's kivna/vault.json says where the
      // vault is.
      if (!facts) textVault ??= await resolveVault($, [await readVaultFile($, `${cwd}/${GUARD.newWorkFolders.file}`)], own, home)
      const vault = facts ? facts.vault : textVault
      let finding = assess(vault ? await landSpecs($, op, vault) : op, facts ?? null, home, undefined, textVault)
      // Beside a push, an add or commit whose files it could not list asks
      // (alone it opens no question).
      if (!facts && !op.dryRun && sends) {
        finding = { ...finding, verdict: 'ask', hits: [...finding.hits, { path: op.text, reason: STATUS_UNREAD, unsure: true }] }
      }
      // A merge, switch or reset before the push moves what it sends: the
      // commits it can reach here are looked at too.
      const plan = facts?.pushPlan
      if (facts && op.push && op.before?.shift && plan?.kind === 'revs' && finding.verdict === 'pass') {
        const srcs: string[] = []
        for (const name of op.before.named) {
          const at = await $.process.run([...GIT, 'rev-parse', '-q', '--verify', `${name}^{commit}`], { cwd: facts.root, timeoutMs: 10_000 })
          if (at.exitCode === 0 && at.stdout.trim()) srcs.push(at.stdout.trim())
        }
        const look = { remote: plan.remote, urls: plan.urls, srcs, wide: true }
        const seenThere = await wideLook($, facts.root, look, own, home, facts.workBaseUnknown || !plan.dsts ? null : facts.knownWorkSlugs)
        if (!('clean' in seenThere)) {
          const hit: Hit = 'hit' in seenThere
            ? { ...seenThere.hit, reason: `${seenThere.hit.reason}; in a commit here not pushed yet, which \`${op.before.shift}\` earlier in this line can bring in` }
            : { path: op.text, reason: `\`${op.before.shift}\` earlier in this line moves what this push sends, and ${seenThere.why}`, unsure: true }
          finding = { ...finding, verdict: 'ask', hits: [hit] }
        }
      }
      findings.push(finding)
      factsOf.set(finding, facts ?? null)
    } catch (err) {
      // A push it found is never lost to a failed read, nor is a hit found
      // before it.
      if (op.push) findings.push(unreadPush(op, 'the guard failed while reading this push', home))
      else if (!op.dryRun && sends) findings.push({ op, verdict: 'ask', mode: 'text', hits: [{ path: op.text, reason: STATUS_UNREAD, unsure: true }], touched: 0 })
      $.ui.log(`overtone guard: detection failed (${String(err).slice(0, 160)})`, { to: 'debug' })
    }
  }
  return { ops, findings, factsOf, marks }
}

// Just before a push runs on a yes or a stored choice: true when the branches,
// tags, HEAD and remotes it was checked against are still what they were, or
// when a second check finds nothing the person was not already asked about
// (and, where a lasting choice was offered or used, the look is still clean).
async function stillStands(
  $: EngineInterface,
  command: string,
  own: string,
  key: string,
  was: Observed,
  asked: readonly Finding[],
  offer: Offer | null,
): Promise<boolean> {
  let same = true
  for (const [root, mark] of was.marks) if (mark !== null && (await markOf($, root)) !== mark) same = false
  if (same) return true
  const again = await observe($, command, own, key)
  const now = { ...again, findings: again.findings.filter(f => opensQuestion(f, again.ops)) }
  const s = await settle($, now, own)
  if (offer !== null && s.offer?.top !== offer.top) return false
  const answered = new Set(allHits(asked.filter(f => f.verdict === 'ask')).map(h => `${h.path}\0${h.reason}`))
  const left = now.findings.filter(f => f.verdict === 'ask' && !s.passed.has(f))
  return allHits(left).every(h => answered.has(`${h.path}\0${h.reason}`))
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
      let now: Observed = { ops: [], findings: [], factsOf: new Map(), marks: new Map() }
      try {
        now = await observe($, command, own, key)
      } catch (err) {
        // Not even the command was read. One that spells a push asks.
        const lost = lostPush(command, asking.has(key))
        if (lost) now.findings = [unreadPush(lost, 'the guard failed while reading this command', undefined)]
        $.ui.log(`overtone guard: detection failed${lost ? '' : ', command passed'} (${String(err).slice(0, 160)})`, { to: 'debug' })
        try {
          const n = Number(await $.store.get(FAILURES_KEY)) || 0
          await $.store.set(FAILURES_KEY, n + 1)
        } catch {
          // the count is a nicety
        }
      }
      // An add or commit alone in its line runs: the push is the gate.
      const quiet = now.findings.filter(f => f.verdict === 'ask' && !opensQuestion(f, now.ops))
      let findings = now.findings.filter(f => !quiet.includes(f))
      now = { ...now, findings }
      if (!findings.some(f => f.verdict === 'ask')) {
        try {
          const line = savedLine(quiet)
          if (line !== undefined) $.ui.log(line)
        } catch {
          // the line is a nicety
        }
        asking.delete(key)
      } else {
        // ---- ask: fail closed -------------------------------------------
        // `asking` stays set until the decision is made, so a failure
        // anywhere in here reaches `.catch` as a refusal.
        asking.add(key)
        let offer: Offer | null = null
        try {
          const s = await settle($, now, own)
          offer = s.offer
          findings = findings.filter(f => !s.passed.has(f))
        } catch {
          offer = null // the look failed: ask, with no lasting choice
        }
        const isAsked = findings.some(f => f.verdict === 'ask')
        // This question's own evidence and notice, whatever else is waiting.
        const mine = `${key}\0${++questions}`
        let outcome: Outcome = { kind: 'error' }
        if (isAsked) try {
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
            .ask(question(command, findings, offer?.top ?? null), {
              header: header(findings),
              options: offer === null ? [SAFE, RUN] : [SAFE, RUN, ALWAYS],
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

        const decision = isAsked ? decide(outcome, undefined, offer !== null) : ({ run: true } as const)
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
        } else if (!(await stillStands($, command, own, key, now, findings, offer))) deny = CHANGED
        else if ('always' in decision && offer !== null) {
          try {
            await $.store.set(alwaysKey(offer.top), {
              date: new Date(await $.clock.now()).toISOString().slice(0, 10),
              repo: offer.repo,
            })
          } catch {
            $.ui.log('overtone guard: could not keep "always allow" for this project; the command runs this once.')
          }
        }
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
