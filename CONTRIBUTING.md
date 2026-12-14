# contributing to blender-on-aws

this file is for every contributor, human or agent. agents follow these rules without asking: the rules below already answer
the questions about branches, commits, pushes, pull requests, landing. a change is not done until the change is merged
or the blocked report (see "blocked report" below) is written

## the loop

1. restate the goal in one line, the check that proves the goal in a second line
2. branch in this checkout: `git switch -c agent/<yyyymmdd>-<slug>` (people may use any prefix). a separate
   worktree only when this checkout holds uncommitted work from someone else, placed next to this checkout as
   `../blender-on-aws-wt-<branch>`
3. make the smallest change that passes the check
4. run the checks the task names, plus every check the commands section below lists. a failed hook or check means fix, then run again
5. commit, one commit per unit of work, conventional prefix (`feat`, `fix`, `docs`, `chore`, `test`, `refactor`),
   body says why
6. push, then open the pull request in the same session: `git push -u origin <branch>`, then `gh pr create`. the
   body lists what changed, how the change was verified (command, exit code), what was not done
7. review: a reviewer other than the writer reads the diff, then runs the check. a failed review gets one correction
   pass
8. land the change: once the review passes with the checks green, merge the pull request, delete the branch, pull the
   default branch. when this repo's README or AGENTS.md requires a human approval first, do not merge until that
   approval is given: request the approval in the pull request. record the open approval in `STATUS.md`. a merge is undone
   with a revert pull request, never with a force push
9. update `STATUS.md` (create `STATUS.md` if missing): what landed, what is live, what is owed

## rules that stop half-finished work

| rule                                | detail                                                                                                                                                                                                  |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| no temp directories                 | never `/tmp`, `~/tmp`, `mktemp` or `tempfile` for work. scratch goes in `.scratch/` in this checkout (gitignored), evidence that should be kept goes in the repo. work in a temp directory is lost work |
| push the same session               | a commit that is not pushed does not exist for anyone else. never end a session with local-only commits                                                                                                 |
| a pushed branch gets a pull request | open the pull request in the same session, even when the work is partial: mark the pull request draft, list what is missing                                                                                                       |
| land what passes                    | a reviewed, passing pull request is merged in the same session, unless step 8 holds the pull request for a required approval                                                                                          |
| never skip the hooks                | no `--no-verify`. a hook failure is a bug to fix, in the change or in the hook                                                                                                                          |
| no destructive git                  | no force push, history rewrite, `reset --hard`, `clean -f` or `branch -D`. take the non-destructive path                                                                                                |
| clean up what was replaced          | delete branches, files, images, cloud resources the session created then replaced in the same session. list each one in `STATUS.md`                                                                             |
| leave other work alone              | uncommitted changes or branches from someone else stay untouched: no edits, moves or deletes                                                                                                                  |
| done needs evidence                 | a claim of done names the command with the exit code, or the file with the line. an unchecked claim is not done                                                                                               |
| blocked, not stopped                | when a step fails twice the same way, change the approach. on the third failure write the blocked report (below). that report is the only acceptable way to stop short                                  |
| secrets stay out                    | no keys, tokens or passwords in files, commits, logs or command lines. keep secrets in the secret store the task names; the commands section names the store only if a repo file does                          |

## blocked report

when a step has failed three times, stop that step. write the report in two places: the pull request (open the pull request as
a draft if none is open yet), plus a `blocked` row in `STATUS.md`. the report has four lines:

- step: the step in progress
- command: the one failing command, exactly as run
- output: the last lines, the exit code
- tried: the approaches that failed, one line each

then push. the next person or agent starts from that report

## commands for this repo

- `make check` runs every check: `bash -n`, `shellcheck` on every script, `python3 -m json.tool` on every policy, an ascii scan on every markdown file, `bin/check-words` on all prose. the pre-push hook runs `make check`
- `make state` prints the live instances, the open spot requests in both accounts, both regions. read only: describe calls only
- enable the hook once per clone: `git config core.hooksPath .githooks`
- no account ids, instance ids, bucket names or ip addresses in committed files. use the `<placeholders>` the docs already use
- where this repo's README, AGENTS.md or other docs set a stricter rule (a human approval before merge, a release step, a protected file), that rule wins over this file

## when to stop to ask

only before a destructive step on something the session did not create (deleting data, a resource, a branch or a file that
someone else made), or when the target differs from what the task said (another branch, account, host or
recipient). everything else in this file is already decided
