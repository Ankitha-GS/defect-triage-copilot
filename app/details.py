"""Find which details are missing from a defect, and what to ask for."""

QUESTIONS = {
    "app_version": "Which version of the app were you using?",
    "device": "Which device were you using?",
    "steps": "What steps repeat the problem?",
}


def missing_questions(defect):
    """Return a question for each detail that is still empty."""
    return {field: question for field, question in QUESTIONS.items() if not defect[field]}
