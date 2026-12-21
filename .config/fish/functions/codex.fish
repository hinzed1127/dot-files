function codex --wraps codex --description 'Run Codex with the profile for the current CODEX_MODE (cxwork / cxpersonal)'
    # CODEX_MODE names a profile file: ~/.codex/$CODEX_MODE.config.toml.
    # Codex rejects --profile on management subcommands (login, debug, ...), so
    # only add it for runtime use, and never when a profile was passed explicitly.
    set -l profileless_commands agents login logout plugin app-server remote-control app \
        completion update doctor debug apply a migrate-rollouts cloud exec-server features help

    if test -z "$CODEX_MODE"
        or contains -- "$argv[1]" $profileless_commands
        or contains -- -p $argv
        or contains -- --profile $argv
        or string match -q -- '--profile=*' $argv
        command codex $argv
        return
    end

    command codex -p $CODEX_MODE $argv
end
