#!/usr/bin/env fish
# Tests for the expiry shown by functions/aws-check.fish. Run after changing it:
#   fish --no-config ~/.config/fish/tests/aws-check_test.fish
# Uses a temporary HOME with a fake SSO cache, and stands in for the aws CLI so
# no network call is made. Prints failures and a summary; exits 1 if anything fails.

set -g fish_dir (path resolve (status dirname)/..)
set -g failures 0
set -g passes 0
set -gx HOME (path resolve (mktemp -d))
set -gx TZ America/New_York
set -gx AWS_PROFILE innov-dev
set -g cache $HOME/.aws/sso/cache
mkdir -p $cache
set -p fish_function_path $fish_dir/functions

function aws
    return $aws_exit
end

function write_session --argument-names name expires
    # The AWS CLI names each cache file after the sha1 of the sso-session name.
    set -l hash (printf %s $name | shasum | string split -f1 ' ')
    printf '{"accessToken": "fake", "expiresAt": "%s", "registrationExpiresAt": "2099-01-01T00:00:00Z"}' $expires >$cache/$hash.json
end

function check --argument-names label expected actual
    if test "$expected" = "$actual"
        set -g passes (math $passes + 1)
    else
        set -g failures (math $failures + 1)
        printf 'FAIL %s\n  expected: %s\n  actual:   %s\n' $label (string escape -- $expected) (string escape -- $actual)
    end
end

set -g aws_exit 0
write_session other 2099-01-01T00:00:00Z
check "another session's expiry is not shown" "Current profile: innov-dev
✓ Session is active" "$(aws-check 2>&1)"

write_session nj 2030-01-01T17:00:00Z
check "nj expiry is shown" "Current profile: innov-dev
✓ Session is active
Expires: 2030-01-01T17:00:00Z (UTC)
  Local: 2030-01-01 12:00:00 PM EST" "$(aws-check 2>&1)"

set -g aws_exit 1
check "expired session" "Current profile: innov-dev
✗ Session expired - run: aws sso login" "$(aws-check 2>&1)"

rm -rf $HOME
echo "$passes passed, $failures failed"
test $failures -eq 0
