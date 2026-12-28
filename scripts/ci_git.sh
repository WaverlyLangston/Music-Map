#!/usr/bin/env bash
# Git helpers for the Actions jobs, so a job writes to the branch it was started from (main, or a refresh branch).
#   ci_git.sh push                       rebase the job's commits on that branch and push them there
#   ci_git.sh private-clone <dir>        clone Music-Map-private on the branch of the same name (created from its default branch)
#   ci_git.sh private-push <dir>         push it back to that branch
# A job started from any branch but main can never write to main of either repository.
set -uo pipefail
B="${GITHUB_REF_NAME:-$(git rev-parse --abbrev-ref HEAD)}"
[ -n "$B" ] && [ "$B" != HEAD ] || { echo "ci_git: no branch name"; exit 1; }
sync_push() {
  for i in 1 2 3 4 5 6; do
    if git ls-remote --exit-code --heads origin "$B" >/dev/null 2>&1; then
      git pull -q --rebase -X theirs origin "$B" || { git rebase --abort 2>/dev/null; sleep $((i*7)); continue; }
    fi
    git push -q origin "HEAD:refs/heads/$B" && { echo "pushed to $B"; return 0; }
    sleep $((i*9))
  done
  echo "::error::could not push to $B"; return 1
}
case "${1:-}" in
  push) sync_push ;;
  private-clone)
    git clone -q --depth 1 --no-single-branch "https://x-access-token:${PRIVATE_DATA_TOKEN}@github.com/WaverlyLangston/Music-Map-private.git" "$2" || exit 1
    cd "$2" || exit 1
    if git rev-parse -q --verify "origin/$B" >/dev/null; then git checkout -q -B "$B" "origin/$B"; else git checkout -q -B "$B"; fi
    echo "private store on $B" ;;
  private-push) cd "$2" && sync_push ;;
  *) echo "usage: ci_git.sh push | private-clone <dir> | private-push <dir>"; exit 2 ;;
esac
