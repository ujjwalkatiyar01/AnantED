# Sense-resolution prompt (gemini path — only for terms NOT in the lexicon)

Decide which sense of the ambiguous term the lecture uses. Choose from the
delimited evidence (transcript context, board text, visual type) only.
Return the chosen sense, the rejected alternatives, a one-line evidence
citation, and a confidence. Below confidence 0.7 the server keeps the term in
the source language — do not inflate confidence.
