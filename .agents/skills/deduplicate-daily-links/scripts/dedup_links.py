#!/usr/bin/env python3
"""Remove links from a target daily note's #links section that already
appear in one or more reference notes, then add a carryover callout.

Usage:
    dedup_links.py TARGET.md REF.md [REF2.md ...] [--write]

Without --write, prints a report of what would change (dry run).
With --write, applies the changes and inserts the carryover callout.
"""
import argparse
import re
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

# Query params to ignore when comparing URLs, so the same destination with a
# different tracking tag still counts as a duplicate. Extend this set as new
# tracking params show up in daily notes.
TRACKING_PARAMS = {
    'utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term', 'utm_id',
    'fbclid', '_hsenc', '_hsmi', 'pr_prod_strat', 'pr_rec_id', 'pr_rec_pid',
    'pr_ref_pid', 'pr_seq', 'isFreemail', 'r', 'triedRedirect', 'dice_id',
    'dice_channel', 'dice_tags', 'dice_campaign', 'dice_feature',
    '_branch_match_id', '_branch_referrer', 'mc_cid', 'mc_eid', 'extlink',
    'oref', 'lang', 'list', 'index', 'ref', '_bhlid', 'ad_id', 'adset_id',
    'campaign_id', 'placement', 'site_source_name', 'xcod', 'skin',
    'media_type', 'variant', '_su_rec', '_su_rec_id', 'track_id',
    'publication_id', 'post_id', 'pli', 'source', 'entry', 'g_ep',
}

LINK_RE = re.compile(r'\]\((\S+)\)')
HEADING_RE = re.compile(r'^(#+)\s')
LINKS_HEADING_RE = re.compile(r'^##\s+#links')


def normalize_url(url):
    """Strip tracking params so cosmetic query-string differences don't
    prevent a duplicate match."""
    parsed = urlparse(url)
    qs = {
        k: v for k, v in parse_qs(parsed.query, keep_blank_values=True).items()
        if k not in TRACKING_PARAMS
    }
    return urlunparse(parsed._replace(query=urlencode(qs, doseq=True)))


def extract_urls(path):
    urls = set()
    with open(path) as f:
        for line in f:
            m = LINK_RE.search(line)
            if m:
                urls.add(normalize_url(m.group(1)))
    return urls


def heading_level(line):
    m = HEADING_RE.match(line)
    return len(m.group(1)) if m else None


def process(target_path, ref_paths):
    """Remove duplicate links (against the union of all ref_paths) from the
    '## #links' section of target_path, then drop any heading left with no
    link content beneath it. Returns (out_lines, removed, empty_headings).

    Only the '## #links' section (and everything nested under it) is
    touched -- content before it or after its sibling heading is untouched.
    """
    ref_urls = set()
    for ref_path in ref_paths:
        ref_urls |= extract_urls(ref_path)

    with open(target_path) as f:
        lines = f.readlines()

    links_idx = links_level = None
    for idx, line in enumerate(lines):
        if LINKS_HEADING_RE.match(line):
            links_idx = idx
            links_level = heading_level(line)
            break
    if links_idx is None:
        return lines, [], []

    end_idx = len(lines)
    for idx in range(links_idx + 1, len(lines)):
        lvl = heading_level(lines[idx])
        if lvl is not None and lvl <= links_level:
            end_idx = idx
            break

    before, section, after = lines[:links_idx], lines[links_idx:end_idx], lines[end_idx:]

    removed = []  # (heading_breadcrumb, line_text)
    keep = []  # (kind, line, level) where kind in {'heading', 'content'}
    heading_stack = []

    for line in section:
        lvl = heading_level(line)
        if lvl is not None:
            heading_stack = [h for h in heading_stack if h[0] < lvl]
            heading_stack.append((lvl, line.strip()))
            keep.append(('heading', line, lvl))
            continue
        m = LINK_RE.search(line)
        if m and line.strip().startswith('-'):
            if normalize_url(m.group(1)) in ref_urls:
                breadcrumb = ' > '.join(h[1].lstrip('#').strip() for h in heading_stack)
                removed.append((breadcrumb, line.strip()))
                continue
        keep.append(('content', line, None))

    # Repeatedly drop headings (below the '## #links' heading itself) with no
    # link content before the next heading of level <= their own. Repeats
    # bottom-up so a newly-emptied parent heading also gets removed.
    empty_headings = []
    changed = True
    while changed:
        changed = False
        final = []
        n = len(keep)
        i = 0
        while i < n:
            kind, line, lvl = keep[i]
            if kind == 'heading' and lvl is not None and lvl > links_level:
                has_content = False
                j = i + 1
                while j < n:
                    k2, l2, lvl2 = keep[j]
                    if k2 == 'heading' and lvl2 <= lvl:
                        break
                    if k2 == 'content' and l2.strip().startswith('-'):
                        has_content = True
                    j += 1
                if not has_content:
                    empty_headings.append(line.strip())
                    changed = True
                    i += 1
                    continue
            final.append((kind, line, lvl))
            i += 1
        keep = final

    out_lines = before + [l for _, l, _ in keep] + after
    return out_lines, removed, empty_headings


def insert_callout(lines, ref_labels):
    label_text = ', '.join(f'[[{label}]]' for label in ref_labels)
    out = []
    inserted = False
    for line in lines:
        out.append(line)
        if not inserted and LINKS_HEADING_RE.match(line):
            out.append('\n')
            out.append(f'> Some links carried over from {label_text}\n')
            inserted = True
    return out


def collapse_blank_lines(lines):
    """Tidy up blank-line runs left behind by removing headings/links."""
    text = ''.join(lines)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.rstrip('\n') + '\n'


def ref_label(path):
    """26.06.05.md -> 26.06.05"""
    return path.rsplit('/', 1)[-1].removesuffix('.md')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('target', help='daily note to clean up')
    parser.add_argument('refs', nargs='+', help='one or more reference notes to compare against')
    parser.add_argument('--write', action='store_true', help='apply changes (default is dry-run report only)')
    args = parser.parse_args()

    out_lines, removed, empty_headings = process(args.target, args.refs)

    print(f"=== {args.target}  <-  {', '.join(args.refs)} ===")
    print(f"Removed {len(removed)} link(s):")
    for breadcrumb, line in removed:
        print(f"  [{breadcrumb}] {line}")
    if empty_headings:
        print(f"Removed {len(empty_headings)} empty heading(s):")
        for h in empty_headings:
            print(f"  {h}")

    if args.write:
        if removed:
            labels = [ref_label(p) for p in args.refs]
            out_lines = insert_callout(out_lines, labels)
            with open(args.target, 'w') as f:
                f.write(collapse_blank_lines(out_lines))
            print(f"WROTE {args.target}")
        else:
            print("No duplicates found; file left unchanged.")
    elif removed:
        print("\n(dry run -- pass --write to apply)")


if __name__ == '__main__':
    main()
