# openXmuscle

The ASSEMBLY ROOT of the `openxmuscle` project — the repository you clone.
It holds no product code of its own: it holds the manifest that says what this
project IS, the two legs as submodules, and the pins that say which commit of
each leg this project is.

Scaffolded from [opensoft/openRepoShape](https://github.com/opensoft/openRepoShape)
at `472b3914883bd11bbff3a3ff3efa3125e36191e8`. Elected by Brett Heap on 2026-12-27, against
`openxFactory docs/project-repo-schema.md`.

## Run a worker simulation

The same worker recovery check runs on a Foundry-managed attempt or
through the independent provider simulation. These are isolated local
tests. Neither route performs a live operation or authorizes a worker.

From the recursive checkout with Python 3.12 in a fresh virtual environment
and Node.js 22 on PATH, run

```sh
python -B scripts/validate-foundry.py
python -m pip install --only-binary=:all: --require-hashes -r components/openXfoundry/code/requirements.txt
python -I -B code/run.py --engine independent --scenario duplicate
python -I -B code/run.py --engine foundry --scenario R12/transfer
python -I -B code/run.py --engine foundry --scenario R11/recheck
python -I -B code/integration.py -v
```

The first two reports show one execution with identical worker decisions
across 43 cases. In the third, authority is revoked before delivery and
no work runs. A missing or inconsistent Foundry fails closed. The
independent engine requires only Python and the code leg.

Read the [scenario and CLI guide](code/README.md) and
[acceptance criteria](spec/specs/001-execution-capabilities/spec.md).
The public reference retains the tables, fixtures and policy. This
assembly selects the implementation without changing the Foundry pin.

## The Foundry

This assembly selects the managed execution platform at
[`components/openXfoundry`](components/openXfoundry). The Foundry is a
separate project with its own specification, code and release history.
xMuscle can also describe work performed by independently operated engines.

Run `python3 -B scripts/validate-foundry.py` after a recursive checkout.
It verifies the dependency using this checkout even if another copy exists
nearby. If a mount is missing, run `git submodule update --init --recursive`.

The selected [Foundry](components/openXfoundry/README.md) evaluates synthetic
attempts offline. To exercise the mounted code after validation, run the
following in a Python 3.12 virtual environment with Node.js 22 available.

```sh
(
  cd components/openXfoundry/code
  python -m pip install --only-binary=:all: --require-hashes -r requirements.txt
  PYTHONPATH=src python -B -m openxfoundry --all --compare
)
```

Both readers must agree with the expected observations for 90 variants
and 144 steps. Independently operated engines keep their existing paths.

To adopt a release, review the Foundry assembly first. Change its gitlink,
commit and tree digest in [the consumption pin](contracts/openxfoundry-pin.yaml)
together. Run both the dependency check and `make validate`. Restore the
previous selection by reverting the whole change and updating submodules
recursively. Pinning does not start workers or authorize execution.

## Get started

```sh
git clone --recurse-submodules https://github.com/opensoft/openXmuscle.git
cd openXmuscle
make bootstrap
```

Where this root keeps a `GNUmakefile` or a `makefile`, which GNU make reads
before `Makefile`, run `python3 scripts/bootstrap.py` (`python` on Windows)
instead, here and below: it is what the shape's `make bootstrap` runs. There,
`make park` and `make resume` below work only where that file holds them, or
includes a Makefile that does.

`make bootstrap` puts each leg on the `main` branch **at its
pinned commit** (so you are not staring at a detached HEAD) where that loses
no commit, and says why where it does not, runs the three neutral validators,
and prints whatever review authority a wallet register names for this project
— or says plainly that authority is not wallet-carried here, and continues.

### Parking work for another workstation

Unfinished work moves between machines as a RECORD, not as a folder:

```sh
make park                  # before you leave this workstation
# on the next one:
git clone --recurse-submodules https://github.com/opensoft/openXmuscle.git
cd openXmuscle && make bootstrap && make resume
```

`make park` commits and pushes every open feature worktree and records what
it parked; `make resume` recreates those worktrees here and un-commits the
work, leaving it in your tree as you left it. `ARGS=--dry-run` rehearses
either one and writes nothing. The mechanics are the Speckit git extension's
— `setup-openspeckit` installs it, and both targets refuse by name when it is
missing — and `resume` REFUSES a feature whose branch has moved since the
park rather than resetting over somebody else's commit. Nothing under
`worktrees/` is ever committed, pushed or synced, on either side.

## The three legs

| role | repository | path | holds |
|---|---|---|---|
| assembly | `opensoft/openXmuscle` | `.` | this manifest, the pins, the gate |
| spec | `opensoft/openXmuscle-spec` | `spec/` | requirements, decisions, acceptance |
| code | `opensoft/openXmuscle-code` | `code/` | the implementation and its tests |

All three carry the GitHub topic `xf-project-openxmuscle`, so the organisation's own search
surfaces the group without a checkout.

## Reading private legs in CI: a GitHub App first, `SHAPE_LEGS_TOKEN` as fallback

If `opensoft/openXmuscle-spec` or `opensoft/openXmuscle-code` is **private or internal**,
the `validate` workflow's default `GITHUB_TOKEN` cannot clone it as a
submodule.

Preferred: a dedicated GitHub App — permissions **Contents: Read-only** and
**Metadata: Read**, installed on this organisation with access to the legs —
mints a short-lived token at run time:

```sh
gh secret set SHAPE_LEGS_APP_ID --org <your-org> --body '<app id>'
gh secret set SHAPE_LEGS_APP_PRIVATE_KEY --org <your-org> < app-private-key.pem
```

Fallback: a fine-grained **`SHAPE_LEGS_TOKEN`** PAT, `contents:read` on the
LEGS ONLY:

```sh
gh secret set SHAPE_LEGS_TOKEN --org <your-org> --body '<token>'
```

**On the GitHub Free plan, set these as REPOSITORY secrets.** GitHub delivers
an ORGANISATION secret only to PUBLIC repositories on Free, so on a private
repository `secrets.SHAPE_LEGS_APP_ID` is the empty string — silently — the
App steps skip, and `validate` goes GREEN with the lockstep pin check degraded
away rather than red. Use `--repo <org>/<Repo>` in place of `--org <your-org>`
above, or upgrade the organisation to Team. (Measured on InkRouter,
2026-09-04.)

The root repository itself is always readable by the workflow's own default
token, so `actions/checkout` never carries a `token:` override — putting a
legs-scoped credential there instead is what broke the ROOT checkout with a
403 the first time a PAT was tried for real. Whichever credential resolves is
read only inside the guarded "fetch the legs (submodules)" step, scoped to
that step's `env:`, and used through a `git -c url.<...>.insteadOf=<...>`
rewrite covering both HTTPS and SSH leg URLs — it never touches the root
checkout.

`validate` tries the App first — a `mint a leg-reader token from the GitHub
App` step, scoped by `repositories:` to the legs this organisation itself
owns (a leg under a different owner is excluded with a warning, since an
installation token is per-owner) — and falls back to `SHAPE_LEGS_TOKEN` when
the App is not configured. A configured App that fails to mint fails the job
outright, naming both secrets and the required installation, rather than
degrading.

Without either credential the workflow does not go red on that account: it
checks out the root without submodules, tries `git submodule update --init
--recursive` best-effort, and — if that fails — still runs the naming and
manifest checks, skips `validate-pins.py` with a warning explaining why, and
only fails outright if a credential (App or PAT) **is** configured and the
fetch still failed — naming which source it used. That presence check reads
job-level `env: SHAPE_LEGS_APP_SET` / `SHAPE_LEGS_TOKEN_SET` booleans rather
than the `secrets` context directly in the step's `if:` — the `secrets`
context is not allowed in a step-level `if:` expression, and using it there
makes GitHub reject the whole workflow file instead of just that step. A
`.gitmodules` that git refuses fails the run too, whatever the credential,
naming the key or line.

## The lockstep invariant

For each leg, THREE things name the same commit and they move in ONE commit:

1. the **gitlink** — the `160000` entry recorded at the leg's path
2. **`commit:`** in `contracts/<role>-pin.yaml`
3. every **`.github/workflows/*.yml` `@<sha>`** reference naming that leg

`python3 scripts/validate-pins.py` (also `make pins`, also the `validate` check
on every pull request) refuses if they disagree, and recomputes the leg's tree
digest on top. Advancing a pin is therefore one commit that touches the
submodule, the pin file, and any workflow ref — never a bare `git submodule
update` followed by a commit.

This is written down because the family learned it the expensive way: seven
consecutive pin-syncs in the xFactory aggregation moved the gitlink alone and
left `validate` red on every pull request for a day, unnoticed because the
check runs on pull requests only.

## What the election confers

Nothing. Electing this shape changes no gate, no floor, no grant and no
clearance eligibility; a one-repository project is reviewed identically,
because the authority travels in the grants rather than in the layout. The
`role:` fields in `project.yaml` are navigation. A tool that reads `role: spec`
as "spec authority lives here" has quietly turned a layout into a governance
boundary, and is defective.

## Layout

```
AGENTS-shape.md                  the RULES OF THE SHAPE, for an agent (copied)
AGENTS.md                        this project's own instructions (yours)
CLAUDE.md                        one line, pointing at AGENTS.md
project.yaml                     the manifest — the SOURCE of this group
contracts/repository-naming.yaml the six naming families (copied from the shape)
contracts/spec-pin.yaml          the spec leg's commit + tree digest
contracts/code-pin.yaml          the code leg's commit + tree digest
contracts/shape-pin.yaml         the openRepoShape revision + per-file digests
scripts/bootstrap.py             the one command after a recursive clone
scripts/validate-manifest.py     project.yaml, and the legs' names
scripts/validate-pins.py         THE LOCKSTEP VALIDATOR
scripts/validate-repository-naming.py
scripts/repo_shape.py            shared helpers, standard library only
.github/workflows/validate.yml   the neutral gate, on pull_request
.gitattributes                   LF in every worktree, whatever core.autocrlf says
```

Everything under `scripts/`, plus `contracts/repository-naming.yaml` and
`AGENTS-shape.md`, is a COPY from `opensoft/openRepoShape`, digest-pinned in
`contracts/shape-pin.yaml`. Edit them upstream, not here — a local edit is
reported as drift. `AGENTS.md` and `CLAUDE.md` have no row and are this
project's own.
