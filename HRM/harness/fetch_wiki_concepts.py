import json
import argparse
from pathlib import Path
import wikipediaapi

def extract_terms(artifacts):
    """Extract potential Wikipedia terms from artifacts (e.g., includes, orbits, errors msgs, file names)."""
    terms = set()
    for file_art in artifacts['files']:
        # Includes (e.g., iostream -> C++ streams)
        for inc in file_art['includes']:
            clean_inc = inc.replace('.h', '').replace('.hpp', '').replace('<', '').replace('>', '').title()
            if clean_inc:
                terms.add(clean_inc)
        # Orbits/types
        for orbit_type in file_art['orbits']:
            terms.add(orbit_type.title())
        # Errors/suggestions
        for err in file_art['errors']:
            msg_words = err['msg'].split()
            if msg_words:
                terms.add(msg_words[-1].rstrip('?').title())
        # File names (e.g., parse_events -> Parsing)
        file_name = Path(file_art['file']).stem
        terms.add(file_name.title())
    # Add cpp2-specific from global
    if 'global_parse' in artifacts:
        for k in artifacts['global_parse']['orbits']:
            terms.add(k.title())
    terms = list(terms)[:20]  # Limit to 20 to avoid too many API calls
    return terms

def fetch_wiki_summaries(terms):
    """Fetch Wikipedia summaries for terms using wikipediaapi."""
    wiki = wikipediaapi.Wikipedia('en')
    summaries = {}
    for term in terms:
        page = wiki.page(term)
        if page.exists():
            summaries[term] = {
                'title': page.title,
                'summary': page.summary[:500] + '...' if len(page.summary) > 500 else page.summary,
                'url': page.fullurl
            }
        else:
            # Try alternative search-like term
            alt_term = f"C++ {term}" if 'C++' not in term else term
            alt_page = wiki.page(alt_term)
            if alt_page.exists():
                summaries[term] = {
                    'title': alt_page.title,
                    'summary': alt_page.summary[:500] + '...',
                    'url': alt_page.fullurl,
                    'note': 'Appended C++ for relevance'
                }
            else:
                summaries[term] = {'error': 'Page not found'}
    return summaries

def augment_artifacts(artifacts, wiki_summaries):
    """Augment artifacts with wiki concepts."""
    for file_art in artifacts['files']:
        augmented_includes = []
        for inc in file_art['includes']:
            clean_inc = inc.replace('.h', '').replace('.hpp', '').replace('<', '').replace('>', '').title()
            wiki_info = wiki_summaries.get(clean_inc, {})
            augmented_includes.append({'include': inc, 'wiki': wiki_info})
        file_art['augmented_includes'] = augmented_includes
        
        # Augment errors
        if 'errors' in file_art:
            augmented_errors = []
            for err in file_art['errors']:
                msg_key = err['msg'].split()[-1].rstrip('?').title()
                wiki_info = wiki_summaries.get(msg_key, {})
                augmented_errors.append({**err, 'wiki': wiki_info})
            file_art['augmented_errors'] = augmented_errors
    
    # Add global wiki
    artifacts['wiki_concepts'] = wiki_summaries
    return artifacts

def main():
    parser = argparse.ArgumentParser(description='Fetch and integrate Wikipedia concepts for cpp2 artifacts.')
    parser.add_argument('--artifacts', default='dataset/cpp2_harness/cpp2_artifacts.json', help='Path to artifacts JSON')
    parser.add_argument('--output', default='dataset/cpp2_harness/augmented_artifacts.json', help='Output augmented JSON')
    args = parser.parse_args()
    
    with open(args.artifacts, 'r') as f:
        artifacts = json.load(f)
    
    terms = extract_terms(artifacts)
    print(f"Extracted {len(terms)} terms: {terms}")
    
    wiki_summaries = fetch_wiki_summaries(terms)
    augmented = augment_artifacts(artifacts, wiki_summaries)
    
    output_path = Path(args.output)
    output_path.parent.mkdir(exist_ok=True, parents=True)
    with open(output_path, 'w') as f:
        json.dump(augmented, f, indent=2)
    print(f'Augmented artifacts with wiki to {output_path}. Concepts fetched: {len(wiki_summaries)}')

if __name__ == '__main__':
    main()
