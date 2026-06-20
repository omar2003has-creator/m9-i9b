## 1. Intents you handled and how you classified them

I implemented `detect_shape` as a priority-ordered set of keyword and
regex rules over the lowercased question text.

Easy to discriminate:
- Q10 ("under N minutes") — the regex `under \d+ minutes` is unique
- Q11 ("ingredients used in") — exact phrase, no ambiguity
- Q13 ("or any subtype") — unique phrase
- Q15 ("optionally tagged") — unique phrase

Ambiguous cases required priority ordering:
- Q14 vs Q1: both contain "use <ingredient>", but Q14 also contains
  "but not". Q14 rule fires first.
- Q8 vs Q2/Q1: "Find recipes by author Maria Rossi that use basil"
  matches both the author pattern (Q2) and the ingredient pattern (Q1).
  Q8 fires first because it checks for both cues together.
- Q5 vs Q6: both are cuisine + ingredient conjunctions. The
  distinguishing factor is whether the cuisine is in HIERARCHICAL_CUISINES
  (e.g., "Asian", "Chinese"). "Find Sichuan recipes that use ginger" →
  Sichuan is not hierarchical → Q5. "Find Chinese recipes that use ginger"
  → Chinese is hierarchical → Q6.

## 2. A question that worked end-to-end

Question: "Find Italian recipes"

- `detect_shape` → ShapeId.Q3 (has_cuisine=True, is_hierarchical=False,
  no ingredient cue, no author cue)
- `extract_slots` → {"cuisine": "Italian"}
- Compiled Cypher:
    MATCH (r:Recipe)-[:OF_CUISINE]->(:Cuisine {name: $cuisine})
    RETURN r.name AS recipe
    ORDER BY r.name
    LIMIT 50
- Params: {"cuisine": "Italian"}
- CLI output:
    {'recipe': 'Carbonara'}
    {'recipe': 'Carbonara #2'}
    {'recipe': 'Lasagna'}
    {'recipe': 'Lasagna #2'}
    {'recipe': 'Margherita Pizza'}
    {'recipe': 'Margherita Pizza #2'}
    {'recipe': 'Risotto'}
    {'recipe': 'Tiramisu'}

## 3. A failure mode I diagnosed

Initially, `extract_slots` for Q13 ("Find recipes that use peppercorn
or any subtype") returned `{"ingredient": "pepper"}` instead of
`{"ingredient": "peppercorn"}`. The root cause was that the INGREDIENTS
list was iterated in declaration order, and "pepper" appeared before
"peppercorn" — so the substring match on "peppercorn" hit "pepper" first.

Fix: sort the vocabulary list by descending length before matching, so
more specific terms (longer strings) always take priority over their
substrings.

Adversarial example: "Find tomato recipes" returns UnsupportedQueryError
because there is no ingredient cue word ("use" or "with") — a bare
ingredient name without a cue is explicitly off-template per the
integration guide's "bare ingredient names" rule.

## 4. A design tradeoff between the deterministic mapper and the Tier 3 chain

Prefer the deterministic mapper when:
- Auditability is required: every returned row can be traced back to a
  specific white-box Cypher path. A compliance or debugging caller can
  read the template and know exactly why a row appeared.
- The input distribution is bounded and enumerable: if the application
  only ever receives the 15 supported question shapes, the mapper covers
  the space completely with zero inference cost and sub-millisecond
  latency per query.

Prefer the Tier 3 LLM chain when:
- The input distribution is open-ended: users phrase questions in ways
  that cannot be enumerated in advance. A templated mapper would require
  a new shape for every novel phrasing; the LLM generalizes across
  paraphrases automatically.
- Schema-coverage cost dominates: adding a 16th shape to the deterministic
  mapper requires authoring intent rules, slot extraction logic, a Cypher
  template, and eval triples. For a rapidly evolving schema, that
  maintenance cost grows linearly with shape count; the LLM amortizes it
  through the schema preamble.

Both are first-class implementations of the same primitive
(schema-bounded NL→code generation). The choice is a deployment decision
driven by input distribution shape and safety requirements, not a
quality judgment.