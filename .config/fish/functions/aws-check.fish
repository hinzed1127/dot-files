function aws-check
    echo "Current profile: $AWS_PROFILE"
    if aws sts get-caller-identity >/dev/null 2>&1
        echo "✓ Session is active"
        # Show expiration if jq is installed
        if type -q jq
            # Find the latest (most recent) expiration from accessToken files
            set expires (jq -r 'select(has("accessToken")) | .expiresAt' ~/.aws/sso/cache/*.json 2>/dev/null | sort -r | head -1)
            if test -n "$expires"; and test "$expires" != "null"
                echo "Expires: $expires (UTC)"
                # Convert ISO 8601 UTC timestamp to local time using Python
                set local_time (python3 -c "from datetime import datetime; import sys; dt = datetime.fromisoformat('$expires'.replace('Z', '+00:00')); print(dt.astimezone().strftime('%Y-%m-%d %I:%M:%S %p %Z'))" 2>/dev/null)
                if test -n "$local_time"
                    echo "  Local: $local_time"
                end
            end
        end
    else
        echo "✗ Session expired - run: aws sso login"
    end
end
