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

    set -l keycap (printf "\U2731")
    set -l cc_tag "[$keycap personal]"
    if test "$CLAUDE_CODE_USE_BEDROCK" = 1
        set cc_tag "[$keycap work]"
    end

    # Codex mode set by cxwork / cxpersonal (see functions/codex.fish)
    set -l cx_tag
    switch "$CODEX_MODE"
        case bedrock
            set cx_tag "[cx work]"
        case chatgpt
            set cx_tag "[cx personal]"
    end

    # AWS profile indicator with session status color
    set -l aws_profile $AWS_PROFILE
    if test -z "$aws_profile"
        set aws_profile "(none)"
    end
    set -l aws_color red
    # Check session expiry from SSO cache without a network call
    if type -q jq; and type -q python3
        set -l expires (jq -r 'select(has("accessToken")) | .expiresAt' ~/.aws/sso/cache/*.json 2>/dev/null | sort -r | head -1)
        if test -n "$expires"; and test "$expires" != "null"
            set -l is_valid (python3 -c "from datetime import datetime, timezone; exp = datetime.fromisoformat('$expires'.replace('Z', '+00:00')); print('yes' if exp > datetime.now(timezone.utc) else 'no')" 2>/dev/null)
            if test "$is_valid" = "yes"
                set aws_color green
            end
        end
    end
    set -l aws_tag "⛅ "(set_color $aws_color)$aws_profile$normal

    echo -n -s (prompt_login)' ' (set_color $color_cwd) (prompt_pwd) $normal (fish_vcs_prompt) $normal " "$prompt_status $cc_tag $cx_tag $aws_tag $suffix " "
end
