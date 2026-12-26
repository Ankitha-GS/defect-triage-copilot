"""Make every suggestion for new defects: duplicates, severity and team."""

import numpy as np

from app.duplicates import mix, suggest_duplicates
from app.keyword_search import KeywordSearch
from app.similar import severity_weights, suggest_label


def suggest_all(new_defects, all_defects, meaning):
    """Compare each new defect with every defect reported before it.

    all_defects is in the order of reporting and includes the new ones. Each
    defect has its "numbers" from the language model.
    """
    keyword = KeywordSearch(all_defects)
    keyword_scores = keyword.scores(new_defects, all_defects)
    numbers = np.array([d["numbers"] for d in all_defects])
    weights = severity_weights(all_defects)

    suggestions = []
    for row, new in enumerate(new_defects):
        positions = [i for i, d in enumerate(all_defects) if d["id"] < new["id"]]
        earlier = [all_defects[i] for i in positions]
        scores = mix(keyword_scores[row][positions], numbers[positions] @ new["numbers"])
        suggestions += suggest_duplicates(new, earlier, scores, keyword, meaning)
        suggestions.append(suggest_label(new, "severity", earlier, scores, weights))
        suggestions.append(suggest_label(new, "team", earlier, scores))
    return suggestions
