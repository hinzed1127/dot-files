#!/usr/bin/env fish
# Tests for functions/fish_prompt.fish. Run after changing the prompt:
#   fish --no-config ~/.config/fish/tests/fish_prompt_test.fish
# Uses a temporary HOME with a fake SSO cache. Prints failures and a summary;
# exits 1 if anything fails.

set -g fish_dir (path resolve (status dirname)/..)
set -gx TERM xterm-256color
set -g fish_color_cwd green
set -g fish_color_status red
set -g failures 0
set -g passes 0
set -gx HOME (path resolve (mktemp -d))
set -g cache $HOME/.aws/sso/cache
mkdir -p $cache $HOME/proj $HOME/repo
git init -q -b main $HOME/repo
source $fish_dir/functions/aws_sso_expiry.fish
source $fish_dir/functions/fish_prompt.fish

function reset_env
    set -e SSH_CONNECTION
    set -e AWS_PROFILE
    set -gx CLAUDE_CODE_USE_BEDROCK 0
    set -gx CODEX_MODE chatgpt
    set -l sessions $cache/*.json
    rm -f $sessions
    cd $HOME/proj
end

function write_session --argument-names name expires
    # The AWS CLI names each cache file after the sha1 of the sso-session name.
    set -l hash (printf %s $name | shasum | string split -f1 ' ')
    printf '{"accessToken": "fake", "expiresAt": "%s", "registrationExpiresAt": "2099-01-01T00:00:00Z"}' $expires >$cache/$hash.json
end

function plain
    fish_prompt | string replace -ra '\e\[[0-9;]*m|\e\(B' ''
end

function check --argument-names label expected actual
    if test "$expected" = "$actual"
        set -g passes (math $passes + 1)
    else
        set -g failures (math $failures + 1)
        printf 'FAIL %s\n  expected: %s\n  actual:   %s\n' $label (string escape -- $expected) (string escape -- $actual)
    end
end

function check_contains --argument-names label expected actual
    if string match -qr -- (string escape --style=regex -- $expected) $actual
        set -g passes (math $passes + 1)
    else
        set -g failures (math $failures + 1)
        printf 'FAIL %s\n  expected to contain: %s\n  actual: %s\n' $label (string escape -- $expected) (string escape -- $actual)
    end
end

reset_env
check "local, personal, no AWS profile" "~/proj> " (plain)

cd $HOME/repo
check "git branch" "~/repo (main)> " (plain)

reset_env
set -gx CLAUDE_CODE_USE_BEDROCK 1
check "Claude work tag" "~/proj cc:work> " (plain)
set -gx CODEX_MODE bedrock
set -gx AWS_PROFILE innov-dev
check "all tags" "~/proj cc:work cx:work innov-dev> " (plain)

reset_env
set -gx SSH_CONNECTION "1.1.1.1 1 2.2.2.2 22"
check "user and host over SSH" (prompt_login | string replace -ra '\e\[[0-9;]*m|\e\(B' '')" ~/proj> " (plain)

reset_env
false
check "failed command status" "~/proj [1]> " (plain)

reset_env
set -gx AWS_PROFILE innov-dev
check_contains "no session is red" (set_color red)innov-dev (fish_prompt | string collect)
write_session nj 2099-01-01T00:00:00Z
check_contains "valid session is green" (set_color green)innov-dev (fish_prompt | string collect)
write_session nj 2020-01-01T00:00:00Z
write_session other 2099-01-01T00:00:00Z
check_contains "another session does not count" (set_color red)innov-dev (fish_prompt | string collect)

set -gx AWS_PROFILE innov-prod
check_contains "expired prod" (set_color --background red black | string collect)innov-prod (fish_prompt | string collect)
write_session nj 2099-01-01T00:00:00Z
check_contains "valid prod" (set_color --background red white | string collect)innov-prod (fish_prompt | string collect)

cd /
rm -rf $HOME
echo "$passes passed, $failures failed"
test $failures -eq 0
