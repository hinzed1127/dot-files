if status is-interactive
    # Commands to run in interactive sessions can go here

    # gpg's passphrase prompt (used by yadm encrypt/decrypt) needs to know the terminal
    set -gx GPG_TTY (tty)
end

# Homebrew - supports both Apple Silicon (/opt/homebrew) and Intel (/usr/local)
if test -x /opt/homebrew/bin/brew
    /opt/homebrew/bin/brew shellenv | source
else if test -x /usr/local/bin/brew
    /usr/local/bin/brew shellenv | source
end

# Re-prepend nvm's active node after Homebrew overwrites PATH
if set --query nvm_current_version
    fish_add_path -gm $nvm_data/$nvm_current_version/bin
end

source ~/.config/lscolors.csh # see https://github.com/trapd00r/LS_COLORS

# Default editor
set -gx EDITOR "code --wait"
set -gx VISUAL "code --wait"

# Colorized man pages via bat
set -gx MANPAGER "sh -c 'col -bx | bat -l man -p'"
set -gx MANWIDTH 999
set -gx BAT_THEME "aura-theme"

# https://blog.smittytone.net/2020/06/14/give-macos-terminal-a-better-ls/
alias ls="gls --group-directories-first  --color=auto --format=single-column -X"
alias lsa="ls -a"

alias gs="git status"
alias gd="git diff"
alias glog="git log"

function ado-items --description "List open ADO work items assigned to me"
    az boards query --wiql "SELECT [System.Id],[System.Title],[System.State],[System.WorkItemType],[System.TeamProject] FROM WorkItems WHERE [System.AssignedTo] = @me AND [System.State] <> 'Done' AND [System.State] <> 'Closed' ORDER BY [System.ChangedDate] DESC" | jq '[.[] | {id: .fields["System.Id"], project: .fields["System.TeamProject"], type: .fields["System.WorkItemType"], title: .fields["System.Title"], state: .fields["System.State"]}]'
end

function ado-open --description "Open an ADO work item in the browser by ID"
    # az boards work-item show --id $argv[1] --open  (also works but dumps JSON output)
    open "https://dev.azure.com/NJInnovation/_workitems/edit/$argv[1]"
end


# Default to dev profile in new shells; preserve explicitly switched profiles
if not set -q AWS_PROFILE
    set -gx AWS_PROFILE innov-dev
end

# alias aws-dev='aws --profile innov-dev'
# alias aws-prod='aws --profile innov-prod'

# Default to claude w/o bedrock in new shells;
if not set -q CLAUDE_CODE_USE_BEDROCK
    set -gx CLAUDE_CODE_USE_BEDROCK 0
end

# I don't know if these are still needed. Might be able to just use the `/login` command within Claude Code
alias ccwork='set -gx CLAUDE_CODE_USE_BEDROCK 1'
alias ccpersonal='set -gx CLAUDE_CODE_USE_BEDROCK 0'

# Codex mode: which profile the `codex` function (functions/codex.fish) passes.
# Profiles live in ~/.codex/bedrock.config.toml and ~/.codex/chatgpt.config.toml.
if not set -q CODEX_MODE
    set -gx CODEX_MODE chatgpt
end
alias cxwork='set -gx CODEX_MODE bedrock'
alias cxpersonal='set -gx CODEX_MODE chatgpt'

alias brew-do-spencer-mode='brew update && brew upgrade && brew cleanup'
alias bdsm='brew-do-spencer-mode'

# Log gws back in with the Gmail access the gmail-* skills need, plus settings and filters
alias gws-login='gws auth login --scopes https://www.googleapis.com/auth/gmail.modify,https://www.googleapis.com/auth/gmail.settings.basic'

# Sync private files to the other Mac: ~/.claude/hevy/.env, ~/.claude/hevy/goals.md and the Gmail
# keep_senders.json (full list in ~/.config/yadm/encrypt). Git ignores them, so a normal push skips them.
# When: after any of them changes, such as a Hevy progress check-in or a new protected sender.
# How:  1. On the Mac where it changed, run `yadm-push-private` and enter the yadm encryption password.
#          Use the same password every time, or the other Mac can't decrypt.
#       2. On the other Mac, run `yadm pull --ff-only; and yadm decrypt`.
# Decrypting overwrites that Mac's copies, so don't edit these files on both Macs between syncs.
alias yadm-push-private='yadm encrypt; and yadm add ~/.local/share/yadm/archive; and yadm commit -m "Update encrypted files" -- ~/.local/share/yadm/archive; and yadm push'

# bun
set --export BUN_INSTALL "$HOME/.bun"
set --export PATH $BUN_INSTALL/bin $PATH

# function aws-switch --description 'Switch AWS profiles'
#     set -gx AWS_PROFILE $argv[1]
#     bash -c 'source ./api/scripts/aws-switch.sh $1' bash $argv
# end

# Add personal bin directory to PATH (global, not universal — keeps fish_variables portable)
fish_add_path -g ~/bin

# pnpm
set --export COREPACK_ENABLE_AUTO_PIN 0

# Added by `rbenv init` on Wed Feb 11 14:43:22 CST 2026
status --is-interactive; and rbenv init - --no-rehash fish | source

# Created by `pipx` on 2026-04-08 21:53:34
fish_add_path -g ~/.local/bin

# The next line updates PATH for the Google Cloud SDK.
if [ -f "$HOME/ccbox/google-cloud-sdk/path.fish.inc" ]; . "$HOME/ccbox/google-cloud-sdk/path.fish.inc"; end

# Auto-switch node version on shell startup (nvm_auto_switch handles cd via --on-variable PWD)
if status is-interactive
    nvm_auto_switch
end

# Open the navigator VS Code workspace
if status is-interactive
    abbr -a cnav code ~/Code/workspaces/navigator.code-workspace
end
