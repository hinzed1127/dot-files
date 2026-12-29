function fish_prompt --description 'Write out the prompt'
    set -l last_pipestatus $pipestatus
    set -lx __fish_last_status $status # Export for __fish_print_pipestatus.
    set -l normal (set_color normal)

    # Color the prompt differently when we're root
    set -l color_cwd $fish_color_cwd
    set -l suffix '>'
    if functions -q fish_is_root_user; and fish_is_root_user
        if set -q fish_color_cwd_root
            set color_cwd $fish_color_cwd_root
        end
        set suffix '#'
    end

    # Write pipestatus
    # If the status was carried over (if no command is issued or if `set` leaves the status untouched), don't bold it.
    set -l bold_flag --bold
    set -q __fish_prompt_status_generation; or set -g __fish_prompt_status_generation $status_generation
    if test $__fish_prompt_status_generation = $status_generation
        set bold_flag
    end
    set __fish_prompt_status_generation $status_generation
    set -l status_color (set_color $fish_color_status)
    set -l statusb_color (set_color $bold_flag $fish_color_status)
    set -l prompt_status (__fish_print_pipestatus "[" "]" "|" "$status_color" "$statusb_color" $last_pipestatus)

    # Only show what differs from the usual: a local shell with Claude Code and Codex in personal mode.
    set -l segments
    if set -q SSH_CONNECTION
        set -a segments (prompt_login)
    end
    set -a segments (set_color $color_cwd)(prompt_pwd)$normal"$(fish_vcs_prompt)"$normal
    if test -n "$prompt_status"
        set -a segments $prompt_status
    end
    if test "$CLAUDE_CODE_USE_BEDROCK" = 1
        set -a segments cc:work
    end
    # Codex mode set by cxwork / cxpersonal (see functions/codex.fish)
    if test "$CODEX_MODE" = bedrock
        set -a segments cx:work
    end
    if test -n "$AWS_PROFILE"
        set -a segments (__fish_prompt_aws_color)$AWS_PROFILE$normal
    end

    echo -n -s (string join ' ' $segments) $suffix ' '
end

function __fish_prompt_aws_color --description 'Color for AWS_PROFILE: green if the SSO session is valid, red if not, red background for prod'
    # All profiles in ~/.aws/config share the "nj" sso-session. The AWS CLI names
    # a session's cache file after the sha1 of its name; this is sha1("nj").
    set -l cache_file ~/.aws/sso/cache/029a55633b5f056d2e17ce0ebe0382658a9af06d.json
    set -l expires 0
    if test -r $cache_file
        # 2026-12-21T23:33:58Z becomes 20261221233358, so it compares as a number.
        set -l expires_at (string match -rg '"expiresAt": *"([^"]+)"' <$cache_file)
        and set expires (string replace -ra '\D' '' $expires_at)
    end
    set -l valid no
    if test $expires -gt (date -u +%Y%m%d%H%M%S)
        set valid yes
    end

    if string match -qi '*prod*' $AWS_PROFILE
        if test $valid = yes
            set_color --background red white
        else
            set_color --background red black
        end
    else if test $valid = yes
        set_color green
    else
        set_color red
    end
end
