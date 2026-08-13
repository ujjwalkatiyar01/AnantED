"""Terms and patterns the Formula Guard must freeze before translation.

Two kinds of protected span:
  formula — anything maths-shaped (LaTeX, big-O, equations, code-ish tokens)
  term    — curated technical vocabulary that must survive translation intact

Frozen spans become <FORMULA_NN> / <TERM_NN> tokens, are restored after
translation, and are compared byte-for-byte (after whitespace canonicalisation,
which is documented in tests). A mismatch withholds the item — never publishes
a corrupted formula.
"""

from __future__ import annotations

import re

# Ordered: longer/more specific patterns first so they win overlaps.
FORMULA_PATTERNS: list[re.Pattern] = [
    re.compile(r"\$[^$]+\$"),                                  # inline LaTeX
    re.compile(r"\\\w+(\{[^{}]*\}|\[[^\[\]]*\])+"),            # \frac{a}{b} etc.
    re.compile(r"\bO\(\s*[^)]+\)"),                            # O(log n), O(n^2)
    re.compile(r"\b\w+\s*=\s*[\w^+\-*/(). ]{2,40}(?=[,.;\n]|$)"),  # T(n) = 2T(n/2)+n
    re.compile(r"\b\d+\s*[\^]\s*\d+\b"),                       # 2^10
]

# Technical terms kept verbatim in every target language. Lowercase.
PROTECTED_TERMS: frozenset[str] = frozenset({
    "algorithm", "array", "avl", "bfs", "big-o", "binary search", "binary tree",
    "bst", "cache", "complexity", "dfs", "graph", "hash", "heap", "in-order",
    "index", "leaf", "linked list", "node", "pointer", "post-order",
    "pre-order", "queue", "recursion", "root", "stack", "subtree",
    "time complexity", "traversal", "tree",
})

TOKEN_RE = re.compile(r"<(?:FORMULA|TERM)_\d{2}>")
