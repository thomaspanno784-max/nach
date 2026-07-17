#!/usr/bin/env python3
\"\"\"
Knowledge Base Audit - Check vault health and generate reports.

Usage:
  python kb_audit.py --full   (full scan)
  python kb_audit.py --quick  (quick check)
\"\"\"

import os
import sys
import re
from pathlib import Path
from collections import defaultdict
from datetime import datetime

VAULT_ROOT = Path(__file__).parent

EXCLUDE_DIRS = {'.obsidian', '.claude', '.claudian', '__pycache__', '.git'}
EXCLUDE_FILES = {'.gitignore'}

ALLOWED_CATEGORIES = {
    '00-Inbox', '04-Research', '05-Content', '06-Projects',
    '89-Prompts', '90-Templates', '97-AI-Memory', '98-AI-Context',
    '99-Archive'
}

RESEARCH_SUBDIRS = {
    '04-Research': {
        'AI', 'Programming', 'Cognitive-Science',
        'Content-Creation', 'Crypto', 'US-Stocks'
    }
}


def get_all_files():
    \"\"\"Scan all markdown files in vault.\"\"\"
    files = []
    for root, dirs, filenames in os.walk(VAULT_ROOT):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for fn in filenames:
            if fn.endswith('.md'):
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, VAULT_ROOT)
                parts = rel.split(os.sep)
                files.append({'path': full, 'rel': rel, 'parts': parts})
    return files


def check_duplicate_content(files):
    \"\"\"Check for potential duplicate titles.\"\"\"
    titles = defaultdict(list)
    for f in files:
        with open(f['path'], 'r', encoding='utf-8') as fh:
            content = fh.read(500)
        # Extract first H1
        m = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        if m:
            titles[m.group(1)].append(f['rel'])
    
    duplicates = {k: v for k, v in titles.items() if len(v) > 1}
    return duplicates


def check_empty_dirs():
    \"\"\"Find empty directories.\"\"\"
    empty = []
    for root, dirs, files in os.walk(VAULT_ROOT):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        if not files and not dirs:
            empty.append(os.path.relpath(root, VAULT_ROOT))
    return empty


def check_file_naming(files):
    \"\"\"Check for problematic filenames.\"\"\"
    issues = []
    for f in files:
        fn = os.path.basename(f['rel'])
        # Check for spaces
        if ' ' in fn:
            issues.append({'file': f['rel'], 'issue': 'Contains spaces', 'fix': fn.replace(' ', '-')})
        # Check for special chars
        if re.search(r'[<>:\"\\|?*]', fn):
            issues.append({'file': f['rel'], 'issue': 'Contains invalid chars'})
    return issues


def check_orphan_files(files):
    \"\"\"Find files with no internal links to them.\"\"\"
    # Build link graph
    all_links = defaultdict(set)
    for f in files:
        with open(f['path'], 'r', encoding='utf-8') as fh:
            content = fh.read()
        # Find [[links]]
        for m in re.finditer(r'\[\[([^\]|]+)(?:\|[^\]]+)?\]\]', content):
            target = m.group(1)
            all_links[target].add(f['rel'])
    
    # Find files not linked from anywhere
    linked_files = set()
    for links in all_links.values():
        for l in links:
            linked_files.add(l)
    
    orphans = []
    for f in files:
        fn = f['rel'].replace('\\', '/').replace('.md', '')
        if fn not in linked_files and not fn.startswith(('00-', '90-', '97-', '98-', '89-')):
            orphans.append(f['rel'])
    
    return orphans


def check_junk_files():
    \"\"\"Find files that shouldn't be in the vault.\"\"\"
    junk = []
    for root, dirs, files in os.walk(VAULT_ROOT):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for fn in files:
            if fn.endswith(('.tmp', '.bak', '.swp', '.DS_Store')):
                junk.append(os.path.relpath(os.path.join(root, fn), VAULT_ROOT))
    return junk


def run_audit():
    \"\"\"Run full audit.\"\"\"
    print('#' * 60)
    print('# Knowledge Base Audit Report')
    print(f'# Generated: {datetime.now().strftime(\"%Y-%m-%d %H:%M\")}')
    print('#' * 60)
    
    files = get_all_files()
    print(f'\\n📊  Total Files: {len(files)}')
    
    # Category distribution
    cats = defaultdict(int)
    for f in files:
        top = f['parts'][0] if f['parts'] else 'root'
        cats[top] += 1
    
    print('\\n📁  Category Distribution:')
    for cat, count in sorted(cats.items()):
        print(f'   {cat}: {count} files')
    
    # Duplicates
    dups = check_duplicate_content(files)
    if dups:
        print(f'\\n⚠️  Duplicate Titles ({len(dups)}):')
        for title, paths in dups.items():
            print(f'   "{title}"')
            for p in paths:
                print(f'     - {p}')
    else:
        print('\\n✅  No duplicate titles found')
    
    # Empty dirs
    empty = check_empty_dirs()
    if empty:
        print(f'\\n📂  Empty Directories ({len(empty)}):')
        for d in empty:
            print(f'   - {d}')
    else:
        print('\\n✅  No empty directories')
    
    # File naming
    naming = check_file_naming(files)
    if naming:
        print(f'\\n📛  File Naming Issues ({len(naming)}):')
        for n in naming[:10]:
            print(f'   - {n[\"file\"]}: {n[\"issue\"]}')
        if len(naming) > 10:
            print(f'   ... and {len(naming)-10} more')
    else:
        print('\\n✅  All filenames clean')
    
    # Orphans
    orphans = check_orphan_files(files)
    if orphans:
        print(f'\\n🔗  Orphan Files (no links to them) ({len(orphans)}):')
        for o in orphans[:10]:
            print(f'   - {o}')
        if len(orphans) > 10:
            print(f'   ... and {len(orphans)-10} more')
    else:
        print('\\n✅  No orphan files')
    
    # Junk
    junk = check_junk_files()
    if junk:
        print(f'\\n🗑️  Junk Files ({len(junk)}):')
        for j in junk:
            print(f'   - {j}')
    else:
        print('\\n✅  No junk files')
    
    print('\\n' + '=' * 60)
    print('Audit Complete')
    print('=' * 60)


if __name__ == '__main__':
    run_audit()
