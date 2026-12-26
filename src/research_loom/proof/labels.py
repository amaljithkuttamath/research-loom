"""Every state, what decides it, and the only words used to show it (docs/plan/records.md, section 4)."""

# state: (label, meaning, mark, tone). Tones: ok, look, gap, neutral. Nothing is called verified and nothing is red.
LABELS = {
    'located': ('Quote located', 'These words are in the source. That does not show the source supports the sentence.', 'solid', 'ok'),
    'wording_differs': ('Wording differs', 'The source has a close passage, but not these exact words.', 'dashed', 'look'),
    'other_source': ('In a different source', 'Located in a different source than the one cited.', 'dashed', 'look'),
    'not_located': ('Not located', 'Not located in the text retrieved. This does not show the quote is invented.', 'dashed', 'look'),
    'could_not_check': ('Could not check', 'Loom could not read enough of the source to say.', 'dotted', 'neutral'),
    'source_only': ('Cites a source, but not which words', 'The sentence names a source without quoting it, so there are no words to look for.', 'dashed', 'look'),
    'no_evidence': ('No evidence given', 'The writer cited nothing for this sentence.', 'wavy', 'gap'),
    'conclusion': ('Conclusion', 'Drawn by the writer from other sentences in this report.', 'double', 'neutral'),
    'conclusion_unresolved': ('Conclusion without support', 'It points to nothing in this report that has evidence.', 'double', 'look'),
    'background': ('Background', "The writer's own knowledge, not checked.", 'none', 'neutral'),
    'limit': ('Limit stated', 'The writer says what could not be established or checked.', 'none', 'neutral'),
    'pending': ('Result pending', 'The writer marked this result as not available yet.', 'none', 'neutral'),
}
WEAKEST = ['not_located', 'other_source', 'wording_differs', 'could_not_check', 'located']
FIXABLE = {'no_evidence', 'source_only', 'wording_differs', 'other_source', 'not_located', 'conclusion_unresolved'}
WHERE = {
    'cited_source': 'in the cited source',
    'cited_beside': 'in another source cited near it, not the nearest one',
    'other_version': 'in another copy of the same work',
    'linked_document': 'in a PDF linked from the cited page',
    'harness_copy_only_fetch_failed': 'in what the agent was shown; Loom could not open the source itself',
    'harness_copy_only': "in the page as the agent's tool received it, not in Loom's own copy",
    'elsewhere_in_report': 'in a source this report cites elsewhere; no source is given beside the quote',
}
REASONS = {
    'blocked': 'the site refused Loom', 'bot_check': 'the site refused Loom', 'fetch_failed': 'the address did not load',
    'robots': 'the site asks automated readers not to fetch this', 'offline': 'Loom was offline and holds no copy',
    'image_only': '{part} has no readable text', 'low_text_with_image': '{part} may hold text inside an image',
    'garbled_text': '{part} uses a font whose letters could not be read', 'unreadable_page': 'Loom could not read this page',
    'unreadable_pdf': 'the PDF could not be read', 'encrypted_pdf': 'the PDF could not be read',
    'unsupported_type': 'Loom cannot read this file type', 'truncated': 'only part of the document was read',
    'time_limit': 'only part of the document was read', 'script_built': 'this page builds its text with scripts',
    'short_page': 'the page returned almost no text', 'landing': 'this page describes a paper whose full text Loom did not read',
    'linked_document_not_read': 'this page links to a PDF that Loom did not read',
    'linked_document_searched': 'not on this page or in the PDFs it links to that Loom read, but the page may stand for another document',
    'abstract_only': 'only the abstract was available',
    'harness_copy': "only the agent's tool copy exists, and it may be shortened",
    'too_short': 'the quote is too short to search for', 'no_address': 'no source is given for these words',
    'text_deleted': 'the stored text was deleted or changed',
}


NOTICES = {'retracted': 'Cites a retracted paper', 'concern': 'Cites a paper under an expression of concern'}


def reason_text(reason, part=''):
    return REASONS.get(reason, reason).format(part=part or 'part of the document')


def headline(counts):
    rows = counts['rows']
    total = rows['total']
    if not counts['sentences']:
        return 'Nothing to check'
    if not total:
        return 'No quotes to check'
    return f"{rows['located']} of {total} quote{'' if total == 1 else 's'} located in the cited sources"


def summary(counts):
    rows, out = counts['rows'], []
    for key, text in (('wording_differs', 'with different wording'), ('other_source', 'in a different source'),
                      ('not_located', 'not located in the text retrieved'), ('could_not_check', 'could not be checked')):
        if rows[key]:
            out.append(f'{rows[key]} {text}')
    tail = []
    for key, text in (('source_only', 'cite{s} a source without quoting it'), ('no_evidence', 'give{s} no evidence'),
                      ('limit', 'state{s} a limit')):
        n = counts.get(key)
        if n:
            tail.append(f"{n} sentence{'' if n == 1 else 's'} {text.format(s='s' if n == 1 else '')}")
    return '. '.join(x for x in (', '.join(out).capitalize() if out else '', '. '.join(tail)) if x) + ('.' if out or tail else '')
