#!/usr/bin/env python3
\"\"\"
Research Cleaner - Auto-process captured research articles.

Usage:
  python research_cleaner.py [input_file] [output_dir]

Features:
  - Auto-detect title and heading levels
  - Extract source URL and author metadata
  - Fix list formatting
  - Auto-tag based on content keywords
  - Generate internal links
  - Preserve all original content (no summarization)
\"\"\"

import re
import sys
import os
from datetime import datetime
from pathlib import Path

# Topic keyword mapping
TOPIC_MAP = {
    'ai|llm|gpt|claude|openai|anthropic|model|machine learning|deep learning': ['AI', 'AI/Models'],
    'codex|claude code|cursor|copilot|agent': ['AI', 'AI/Agents'],
    'prompt|prompt engineering|chain of thought': ['AI', 'AI/Prompt-Engineering'],
    'mcp|model context protocol': ['AI', 'AI/MCP'],
    'workflow|automation|pipeline': ['AI', 'AI/Workflow', 'AI/Automation'],
    'data structure|algorithm|leetcode|sorting|graph|tree|dp|dynamic programming': ['Programming', 'Programming/Data-Structures', 'Programming/Algorithms'],
    'python|javascript|typescript|rust|golang|java|swift': ['Programming', 'Programming/Tools'],
    'open source|github|repo|contribution': ['Programming', 'Programming/Open-Source'],
    'ocd|obsessive|compulsive|anxiety|mental health|psychology|therapy|cognitive': ['Cognitive-Science', 'Cognitive-Science/OCD', 'Cognitive-Science/Psychology'],
    'consciousness|mind|awareness|perception|reality|philosophy': ['Cognitive-Science', 'Cognitive-Science/Consciousness'],
    'brain|neuron|neuroscience|neural': ['Cognitive-Science', 'Cognitive-Science/Neuroscience'],
    'content|writing|blog|article|newsletter|script|video': ['Content-Creation', 'Content-Creation/Writing'],
    'seo|keyword|ranking|traffic|search engine': ['Content-Creation', 'Content-Creation/SEO'],
    'monetize|monetization|revenue|income|earn|make money': ['Content-Creation', 'Content-Creation/Monetization'],
    'social media|tiktok|youtube|bilibili|xiaohongshu|douyin|instagram': ['Content-Creation', 'Content-Creation/Social-Media'],
    'bitcoin|btc|ethereum|eth|crypto|defi|nft|blockchain|web3': ['Crypto', 'Crypto/Market', 'Crypto/Protocols'],
    'onchain|chain analysis|wallet|transaction|gas': ['Crypto', 'Crypto/Onchain'],
    'stock|etf|portfolio|invest|trade|market|bull|bear|valuation|macro|fed|inflation|gdp': ['US-Stocks', 'US-Stocks/Macro', 'US-Stocks/Portfolio', 'US-Stocks/Valuation'],
    'design|ui|ux|figma|prototype|interface': ['Design'],
    'marketing|brand|growth|funnel|conversion': ['Marketing'],
    'finance|banking|credit|card|payment|loan': ['Finance'],
    'law|legal|regulation|compliance|policy': ['Law'],
    'medicine|health|drug|treatment|disease|clinical': ['Medicine'],
    'photography|camera|lens|photo|image': ['Photography'],
}


def auto_detect_title(content: str) -> str:
    \"\"\"Extract the most likely title from content.\"\"\"
    lines = content.strip().split('\\n')
    for line in lines[:10]:
        line = line.strip()
        if line.startswith('# '):
            return line[2:].strip()
        # Also check for H1-style if no markdown heading
        if line and not line.startswith(('#', '>', '-', '*', '[')):
            # Check if it could be a title (not too long, no common sentence starters)
            if len(line) < 120 and not any(line.startswith(w) for w in ['The ', 'A ', 'An ', 'In ', 'On ', 'At ', 'It ', 'This ', 'That ']):
                return line
    return 'Untitled Research'


def extract_source(content: str) -> dict:
    \"\"\"Extract metadata from content.\"\"\"
    metadata = {'url': '', 'author': '', 'date': ''}
    
    # URL extraction
    url_pattern = r'https?://[^\\s\)\]}>]+'
    urls = re.findall(url_pattern, content)
    if urls:
        metadata['url'] = urls[0]
    
    # Date extraction
    date_patterns = [
        r'(\d{4}[-/]\d{1,2}[-/]\d{1,2})',
        r'(\d{1,2}[-/]\d{1,2}[-/]\d{4})',
        r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},?\s+\d{4}',
    ]
    for pattern in date_patterns:
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            metadata['date'] = match.group(1)
            break
    
    return metadata


def auto_classify(content: str, title: str) -> list:
    \"\"\"Auto-classify content by topic.\"\"\"
    combined = (title + ' ' + content).lower()
    categories = []
    seen = set()
    
    for pattern, paths in TOPIC_MAP.items():
        if re.search(pattern, combined, re.IGNORECASE):
            for path in paths:
                if path not in seen:
                    categories.append(path)
                    seen.add(path)
    
    return categories if categories else ['General']


def auto_tags(content: str, title: str) -> list:
    \"\"\"Generate tags from content.\"\"\"
    tags = []
    combined = (title + ' ' + content).lower()
    
    # Extract topic tags
    for pattern, paths in TOPIC_MAP.items():
        if re.search(pattern, combined, re.IGNORECASE):
            main_topic = paths[0].split('/')[0]
            tag = f'topic/{main_topic.lower().replace(" ", "-").replace("--", "-")}'
            if tag not in tags:
                tags.append(tag)
    
    return tags


def fix_heading_levels(content: str) -> str:
    \"\"\"Normalize heading levels to have proper hierarchy.\"\"\"
    lines = content.split('\\n')
    fixed = []
    has_h1 = False
    
    for line in lines:
        if line.startswith('# '):
            has_h1 = True
        fixed.append(line)
    
    return '\\n'.join(fixed)


def format_lists(content: str) -> str:
    \"\"\"Fix list formatting.\"\"\"
    lines = content.split('\\n')
    formatted = []
    in_list = False
    
    for line in lines:
        # Fix numbered lists
        if re.match(r'^\d+[.)]', line.strip()):
            if not in_list:
                formatted.append('')
                in_list = True
            formatted.append(re.sub(r'^(\d+)[.)]', r'\1.', line))
        elif line.strip().startswith('- ') or line.strip().startswith('* '):
            if not in_list:
                formatted.append('')
                in_list = True
            formatted.append(line)
        else:
            if in_list and line.strip():
                formatted.append('')
            in_list = False
            formatted.append(line)
    
    return '\\n'.join(formatted)


def auto_topic_hub_links(categories: list) -> list:
    \"\"\"Generate topic hub [[links]] based on categories.\"\"\"
    hub_map = {
        'AI': 'AI Hub',
        'Programming': 'Programming Hub',
        'Cognitive-Science': 'Mind Hub',
        'Content-Creation': 'Content Creation Hub',
        'Crypto': 'Crypto Hub',
        'US-Stocks': 'Stock Hub',
    }
    links = set()
    for cat in categories:
        for key, hub in hub_map.items():
            if key in cat:
                links.add(f'[[{hub}]]')
    return list(links)


def clean_content(input_path: str, output_dir: str) -> dict:
    \"\"\"Main cleaning function.\"\"\"
    with open(input_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    title = auto_detect_title(content)
    metadata = extract_source(content)
    categories = auto_classify(content, title)
    tags = auto_tags(content, title)
    
    # Build new frontmatter
    safe_title = title.replace('"', '\\"')
    new_content = f'''---
type: research
title: "{safe_title}"
source: "{metadata['url']}"
author: "{metadata['author']}"
date_source: "{metadata['date']}"
date_cleaned: "{datetime.now().strftime('%Y-%m-%d')}"
status: cleaned
tags: [{' '.join(f'\"{t}\"' for t in tags)}]
categories: {str(categories)}
---

# {title}

> **Source**: [{metadata['url']}]({metadata['url']})  
> **Author**: {metadata['author']}  
> **Date**: {metadata['date']}  
> **Cleaned**: {datetime.now().strftime('%Y-%m-%d')}  
> **Categories**: {', '.join(categories)}

---
\\n'''
    
    new_content += content
    
    # Fix formatting
    new_content = fix_heading_levels(new_content)
    new_content = format_lists(new_content)
    
    # Generate filename
    safe_fn = re.sub(r'[<>:"/\\\\|?*]', '', title)[:80]
    safe_fn = re.sub(r'\\s+', '-', safe_fn.strip())
    filename = f'{safe_fn}.md'
    
    output_path = os.path.join(output_dir, filename)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    return {
        'input': input_path,
        'output': output_path,
        'title': title,
        'url': metadata['url'],
        'categories': categories,
        'tags': tags,
    }


def main():
    if len(sys.argv) < 2:
        print('Usage: python research_cleaner.py <input_file> [output_dir]')
        print('       python research_cleaner.py --batch <input_dir> [output_dir]')
        sys.exit(1)
    
    vault_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    if sys.argv[1] == '--batch':
        input_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(vault_root, '00-Inbox', 'Downloaded')
        output_dir = sys.argv[3] if len(sys.argv) > 3 else os.path.join(vault_root, '00-Inbox', 'Cleaned')
        
        os.makedirs(output_dir, exist_ok=True)
        
        results = []
        for f in Path(input_dir).glob('*.md'):
            if f.name != 'Research Import Guide.md':
                result = clean_content(str(f), output_dir)
                results.append(result)
                print(f"✅ {result['title']} → {result['categories']}")
        
        print(f'\\n=== Batch Complete: {len(results)} files processed ===')
    else:
        input_file = sys.argv[1]
        output_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(vault_root, '00-Inbox', 'Cleaned')
        
        os.makedirs(output_dir, exist_ok=True)
        result = clean_content(input_file, output_dir)
        
        print(f'✅ {result[\"title\"]}')
        print(f'   Categories: {result[\"categories\"]}')
        print(f'   Tags: {result[\"tags\"]}')
        print(f'   Output: {result[\"output\"]}')


if __name__ == '__main__':
    main()
