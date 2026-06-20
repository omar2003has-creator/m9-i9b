"""Intent classifier — map NL question to a canonical ShapeId."""

import re
from .shapes import ShapeId

# Cuisine vocabulary from the KG
CUISINES = {
    "italian", "chinese", "sichuan", "asian", "mexican", "french",
    "japanese", "indian", "thai", "mediterranean", "american",
    "greek", "spanish", "world", "middle eastern", "korean"
}

# Cuisines that trigger hierarchical [:SUBCLASS_OF*0..] traversal
HIERARCHICAL_CUISINES = {"asian", "chinese", "world", "middle eastern"}


def detect_shape(question: str) -> ShapeId | None:
    q = question.lower().strip()

    # Q14 — negation: must fire before Q1/Q5 (both also contain "use")
    if "but not" in q or "without" in q:
        return ShapeId.Q14

    # Q15 — optionally tagged
    if "optionally tagged" in q:
        return ShapeId.Q15

    # Q11 — inverse: ingredients used in a cuisine
    if "ingredients used in" in q:
        return ShapeId.Q11

    # Q12 — authors of a cuisine
    if "authors of" in q:
        return ShapeId.Q12

    # Q13 — ingredient + subtype hierarchy
    if "or any subtype" in q or "or any kind" in q:
        return ShapeId.Q13

    # Q10 — prep time filter
    if re.search(r"under\s+\d+\s*minutes", q):
        return ShapeId.Q10

    # Q9 — ranked by popularity
    if "ranked by popularity" in q or "most popular" in q:
        return ShapeId.Q9

    # Q7 — technique (require ... technique)
    if "require" in q and "technique" in q:
        return ShapeId.Q7

    # Detect building blocks for remaining shapes
    has_cuisine = any(c in q for c in CUISINES)
    is_hierarchical = any(c in q for c in HIERARCHICAL_CUISINES)
    # Ingredient cue: "use <x>" or "with <x>" — NOT bare ingredient names
    has_ingredient_cue = bool(re.search(r"\buse\b|\bwith\b", q))
    # Author cue: "by author X" or "by <Capitalized Name>"
    has_author = "by author" in q or bool(re.search(r"\bby\s+[A-Z][a-z]+", question))

    # Q8 — author + ingredient (must fire before Q2 and Q1)
    if has_author and has_ingredient_cue:
        return ShapeId.Q8

    # Q2 — author only
    if has_author:
        return ShapeId.Q2

    # Q6 — hierarchical cuisine + ingredient
    if has_cuisine and has_ingredient_cue and is_hierarchical:
        return ShapeId.Q6

    # Q5 — direct cuisine + ingredient
    if has_cuisine and has_ingredient_cue:
        return ShapeId.Q5

    # Q4 — hierarchical cuisine only
    if has_cuisine and is_hierarchical:
        return ShapeId.Q4

    # Q3 — direct cuisine only
    if has_cuisine:
        return ShapeId.Q3

    # Q1 — ingredient cue only (no cuisine, no author)
    if has_ingredient_cue:
        return ShapeId.Q1

    return None