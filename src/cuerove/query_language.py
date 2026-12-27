"""Conservative phrase normalization; related states remain separate actions."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class QueryPlan:
    original: str
    canonical: str
    related: tuple[str, ...] = ()


def visual_model_text(text):
    """Normalize visual embedding input without rewriting its meaning.

    Preserve the original query elsewhere. Case and whitespace must not change
    retrieval, while objects, negation, counts and direction remain intact.
    """
    return ' '.join(text.split()).casefold()


def facial_detail_query(text):
    """Only unqualified visible crying descriptions may use a face-only view."""
    return re.fullmatch(r'(?:(?:(?:a |the )?person|someone)\s+)?(?:cry|cries|crying|sob|sobs|sobbing)',text.strip(),re.I) is not None


def equivalent_descriptions(text):
    """A bounded set of paraphrases; objects and qualifiers are never discarded."""
    plan = plan_query(text)
    options = [plan.canonical]
    if re.search(r'\b(not|without|never|no)\b', text, re.I):
        return options
    if re.fullmatch(r'a person raising (?:their|both) arms?(?: overhead)?', plan.canonical):
        options += [plan.canonical.replace('raising', 'lifting'),
                    plan.canonical.replace('raising', 'moving').replace(' overhead', '') +
                    (' upward above their head' if plan.canonical.endswith('overhead') else ' upward')]
    replacements = [
        (r'\bpicking up\b', 'lifting'),
        (r'\bputting down\b', 'setting down'),
        (r'\bwalking into\b', 'entering'),
        (r'\bwalking out of\b', 'leaving'),
        (r'\bturning around\b', 'turning to face the other direction'),
        (r'\bsitting down\b', 'taking a seat'),
        (r'\bstanding up\b', 'getting to their feet'),
        (r'\bclosing\b', 'shutting'),
    ]
    for pattern, replacement in replacements:
        if re.search(pattern, plan.canonical, re.I):
            options.append(re.sub(pattern, replacement, plan.canonical, flags=re.I))
    return list(dict.fromkeys(options))[:3]


def plan_query(text):
    text = ' '.join(text.split())
    if not text:
        raise ValueError('Enter a description to search.')
    # Never rewrite negated descriptions, or remove object/side qualifiers.
    if re.search(r'\b(not|without|never|no)\b', text, re.I):
        return QueryPlan(text, text)
    if facial_detail_query(text):
        return QueryPlan(text,'a person sobbing' if re.search(r'\bsob',text,re.I) else 'a person crying')
    slap = re.fullmatch(
        r'(?:(?:(?:a |the )?person|someone)\s+)?(?:slap|slaps|slapping)'
        r'(?:\s+(?:someone|another person|a person))?'
        r'(?P<face>\s+(?:in|on)\s+(?:the|their)\s+face)?', text, re.I)
    if slap:
        canonical = 'a person slapping another person'
        if slap.group('face'):
            canonical += ' in the face'
        return QueryPlan(text, canonical,
                         ("a person touching another person's face with their hand",))
    match = re.fullmatch(
        r'(?:(?:a |the )?(?:person|someone)\s+)?'
        r'(?:lifting|raising|lifting up|raising up)\s+'
        r'(?:(?P<owner>their|his|her|my|both)\s+)?'
        r'(?P<limb>hands?|arms?)\s*(?:up|upwards|overhead|above (?:their |the )?head)?',
        text, re.I,
    )
    if match:
        limb = 'arms' if match.group('limb').lower().endswith('s') else 'arm'
        owner = 'both' if (match.group('owner') or '').lower()=='both' else 'their'
        canonical = f'a person raising {owner} {limb}'
        if re.search(r'overhead|above .*head', text, re.I):
            canonical += ' overhead'
        return QueryPlan(text, canonical,
                         (f'a person holding {owner} {limb} above their head',))
    return QueryPlan(text, text)
