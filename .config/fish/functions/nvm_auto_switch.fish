function nvm_auto_switch --on-variable PWD --description "Auto-switch node version on directory change"
    if test -f .nvmrc -o -f .node-version
        nvm use 2>/dev/null; or nvm install
        # corepack's pnpm shim lives in each Node's bin dir, so a newly installed Node lacks it
        if not test -e (dirname (command -s node))/pnpm
            # Node 25+ no longer bundles corepack, so install it into this Node first
            if not test -e (dirname (command -s node))/corepack
                npm install -g corepack
            end
            corepack enable pnpm
        end
    end
end
