# Fish shell completions for tabs-to-notes (~/Code/tabs-to-notes), which runs
# as one command per browser. Fish loads completions per command name, so
# each <browser>-to-notes.fish here is a symlink to this file.

for cmd in arc-to-notes ardia-to-notes chrome-to-notes safari-to-notes
    # Disable file completions; the only positional argument is a date
    complete -c $cmd -f

    complete -c $cmd -l help -s h -d 'Show help message'
    complete -c $cmd -l space -r -d 'Filter to tabs from this space (repeatable)'
    complete -c $cmd -l skip-analysis -d 'Skip the automatic Claude analysis'
    complete -c $cmd -l only-analysis -d 'Only run Claude analysis on existing notes file'
    complete -c $cmd -l skip-dedup -d 'Skip deduping links against the previous day'
end
