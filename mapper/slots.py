"""Slot extraction — fill the named slots a shape's Cypher template needs."""

import re
import spacy
from .shapes import ShapeId

# Load spaCy once at module level
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    nlp = None

# Cuisine vocabulary — canonical form (exactly as stored in KG)
CUISINES = [
    "Italian", "Chinese", "Sichuan", "Asian", "Mexican", "French",
    "Japanese", "Indian", "Thai", "Mediterranean", "American",
    "Greek", "Spanish", "World", "Middle Eastern", "Korean"
]

# Ingredient vocabulary — canonical form
INGREDIENTS = [
    "ginger", "garlic", "basil", "tomato", "onion", "olive oil",
    "lemon", "pepper", "salt", "cumin", "coriander", "turmeric",
    "chili", "soy sauce", "sesame oil", "rice", "flour", "butter",
    "cream", "egg", "chicken", "beef", "pork", "fish", "shrimp",
    "peppercorn", "scallion", "ginger root", "star anise", "clove",
    "cardamom", "cinnamon", "bay leaf", "thyme", "rosemary", "oregano",
    "parsley", "mint", "dill", "fennel"
]

# Technique vocabulary
TECHNIQUES = [
    "wok", "grilling", "baking", "steaming", "frying", "roasting",
    "braising", "poaching", "sauteing", "blanching"
]


def _find_cuisine(question: str) -> str | None:
    q = question.lower()
    for cuisine in sorted(CUISINES, key=len, reverse=True):
        if cuisine.lower() in q:
            return cuisine
    return None

def _find_technique(question: str) -> str | None:
    q = question.lower()
    for technique in sorted(TECHNIQUES, key=len, reverse=True):
        if technique.lower() in q:
            return technique
    return None

def _find_ingredient(question: str) -> str | None:
    q = question.lower()
    # Sort longest first so "peppercorn" matches before "pepper"
    for ingredient in sorted(INGREDIENTS, key=len, reverse=True):
        if ingredient.lower() in q:
            return ingredient
    return None

def _find_author(question: str) -> str | None:
    """Use spaCy NER to find PERSON entity, with regex fallback."""
    # spaCy first
    if nlp is not None:
        doc = nlp(question)
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                return ent.text

    # Fallback: "by author <Name>" or "by <Name Surname>"
    match = re.search(r"by author\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)", question)
    if match:
        return match.group(1)

    match = re.search(r"\bby\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)", question)
    if match:
        return match.group(1)

    return None

def extract_slots(question: str, shape: ShapeId) -> dict:
    q = question.lower()

    # Q1 — single ingredient
    if shape == ShapeId.Q1:
        return {"ingredient": _find_ingredient(question)}

    # Q2 — single author
    if shape == ShapeId.Q2:
        return {"author": _find_author(question)}

    # Q3 — direct cuisine
    if shape == ShapeId.Q3:
        return {"cuisine": _find_cuisine(question)}

    # Q4 — hierarchical cuisine
    if shape == ShapeId.Q4:
        return {"cuisine": _find_cuisine(question)}

    # Q5 — direct cuisine + ingredient
    if shape == ShapeId.Q5:
        return {
            "cuisine": _find_cuisine(question),
            "ingredient": _find_ingredient(question),
        }

    # Q6 — hierarchical cuisine + ingredient
    if shape == ShapeId.Q6:
        return {
            "cuisine": _find_cuisine(question),
            "ingredient": _find_ingredient(question),
        }

    # Q7 — technique
    if shape == ShapeId.Q7:
        return {"technique": _find_technique(question)}

    # Q8 — author + ingredient
    if shape == ShapeId.Q8:
        return {
            "author": _find_author(question),
            "ingredient": _find_ingredient(question),
        }

    # Q9 — cuisine ranked by popularity
    if shape == ShapeId.Q9:
        return {"cuisine": _find_cuisine(question)}

    # Q10 — prep time under N minutes
    if shape == ShapeId.Q10:
        match = re.search(r"under\s+(\d+)\s*minutes", q)
        return {"max_minutes": int(match.group(1)) if match else None}

    # Q11 — ingredients used in cuisine
    if shape == ShapeId.Q11:
        return {"cuisine": _find_cuisine(question)}

    # Q12 — authors of cuisine subtree
    if shape == ShapeId.Q12:
        return {"cuisine": _find_cuisine(question)}

    # Q13 — ingredient + subtype hierarchy
    if shape == ShapeId.Q13:
        return {"ingredient": _find_ingredient(question)}

    # Q14 — ingredient but not exclude_ingredient
    if shape == ShapeId.Q14:
        # Split on "but not" or "without"
        if "but not" in q:
            parts = q.split("but not", 1)
        else:
            parts = q.split("without", 1)
        pos_ingredient = _find_ingredient(parts[0]) if len(parts) > 0 else None
        neg_ingredient = _find_ingredient(parts[1]) if len(parts) > 1 else None
        return {
            "ingredient": pos_ingredient,
            "exclude_ingredient": neg_ingredient,
        }

    # Q15 — optionally tagged with technique
    if shape == ShapeId.Q15:
        return {"technique": _find_technique(question)}

    return {}