function aws_sso_expiry --description 'Print when the nj SSO session expires (ISO 8601 UTC), or nothing if there is no session'
    # All profiles in ~/.aws/config share the "nj" sso-session. The AWS CLI names
    # a session's cache file after the sha1 of its name; this is sha1("nj").
    set -l cache_file ~/.aws/sso/cache/029a55633b5f056d2e17ce0ebe0382658a9af06d.json
    test -r $cache_file
    and string match -rg '"expiresAt": *"([^"]+)"' <$cache_file
end
