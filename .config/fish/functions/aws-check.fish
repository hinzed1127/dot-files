function aws-check
    echo "Current profile: $AWS_PROFILE"
    if aws sts get-caller-identity >/dev/null 2>&1
        echo "✓ Session is active"
        set -l expires (aws_sso_expiry)
        if test -n "$expires"
            echo "Expires: $expires (UTC)"
            # Convert ISO 8601 UTC timestamp to local time using Python
            set -l local_time (python3 -c "from datetime import datetime; import sys; dt = datetime.fromisoformat('$expires'.replace('Z', '+00:00')); print(dt.astimezone().strftime('%Y-%m-%d %I:%M:%S %p %Z'))" 2>/dev/null)
            if test -n "$local_time"
                echo "  Local: $local_time"
            end
        end
    else
        echo "✗ Session expired - run: aws sso login"
    end
end
