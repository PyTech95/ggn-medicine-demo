"""Find passages by meaning and by exact words, and only in what this person may read."""
import math

from . import db, embed
from .ingest import plain

# Permission is part of every query, so a passage the role may not read never leaves the database.
VISIBLE = """documents d JOIN chunks c ON c.document = d.id
  AND (d.workspace IS NULL OR d.workspace = %(ws)s) AND %(role)s = ANY (d.roles)
  AND d.status = 'ready' AND (%(doc)s::uuid IS NULL OR d.id = %(doc)s::uuid)"""

# Question words say nothing about the subject.
SKIP = ["cual", "cuant", "cuand", "com", "dond", "quien", "deb", "pued", "teng", "tien", "hay", "hag", "hac", "cad",
        "si", "what", "how", "mani", "much", "when", "where", "who", "should", "can", "must", "often", "need", "do"]
RRF = 60  # usual constant for joining two rankings


def find(question: str, workspace: str, role: str, document: str | None = None, limit: int = 10) -> dict:
    args = {"ws": workspace, "role": role, "doc": document, "words": plain(question), "skip": SKIP,
            "vector": embed.vectors([question], "query")[0]}
    near = db.rows(f"""SELECT c.id, 1 - (c.embedding <=> %(vector)s) AS similarity FROM {VISIBLE}
                       ORDER BY c.embedding <=> %(vector)s LIMIT 25""", args)
    hits = db.rows(f"""WITH terms AS (
                         SELECT DISTINCT lexeme FROM unnest(to_tsvector('spanish', %(words)s) || to_tsvector('english', %(words)s))
                         WHERE lexeme <> ALL (%(skip)s)
                           -- the English stemmer keeps "de" and "el", the Spanish one keeps "the"
                           AND to_tsvector('spanish', lexeme) <> '' AND to_tsvector('english', lexeme) <> '')
                       SELECT t.lexeme, array_remove(array_agg(c.id), NULL) AS ids
                       FROM terms t LEFT JOIN ({"SELECT c.id, c.words FROM " + VISIBLE}) c
                         ON c.words @@ quote_literal(t.lexeme)::tsquery GROUP BY t.lexeme""", args)
    total = db.row(f"SELECT count(*) AS n FROM {VISIBLE}", args)["n"]

    weight: dict[int, float] = {}
    for hit in hits:
        rarity = math.log(1 + total / (1 + len(hit["ids"])))
        for chunk in hit["ids"]:
            weight[chunk] = weight.get(chunk, 0) + rarity
    exact = sorted(weight, key=weight.get, reverse=True)[:25]
    similarity = {r["id"]: r["similarity"] for r in near}
    by_meaning = {r["id"]: i for i, r in enumerate(near, 1)}
    by_words = {c: i for i, c in enumerate(exact, 1)}
    score = {c: sum(1 / (RRF + place[c]) for place in (by_meaning, by_words) if c in place)
             for c in {*by_meaning, *by_words}}
    best = sorted(score, key=score.get, reverse=True)[:limit - 3]
    # The last places go to the closest by meaning alone: a manual in another language shares no words.
    best += [c for c in by_meaning if c not in best][:limit - len(best)]
    # The sections before and after the two best often finish what they start: a procedure split in steps.
    around = db.rows("""SELECT n.id FROM chunks c JOIN chunks n ON n.document = c.document AND n.id IN (c.id - 1, c.id + 1)
                        WHERE c.id = ANY (%s) ORDER BY n.id""", (best[:2],))
    best += [r["id"] for r in around if r["id"] not in best]
    found = {r["id"]: r for r in db.rows(
        """SELECT c.id, c.document, c.page, c.section, c.text, c.lines, d.title
           FROM chunks c JOIN documents d ON d.id = c.document WHERE c.id = ANY (%s)""", (best,))}
    asked = sum(math.log(1 + total / (1 + len(h["ids"]))) for h in hits)
    passages = [{**found[c], "document": str(found[c]["document"]), "score": round(score.get(c, 0), 4),
                 "similarity": round(similarity[c], 3) if c in similarity else None,
                 "by_meaning": by_meaning.get(c), "by_words": by_words.get(c),
                 "coverage": round(weight.get(c, 0) / asked, 2) if asked else 0} for c in best if c in found]
    return {"passages": passages, "searched": total, "terms": sorted(h["lexeme"] for h in hits if h["ids"])}
