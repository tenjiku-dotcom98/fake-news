from typing import Dict, List, Tuple
import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

# --------------------------
# Simple demo training data
# --------------------------
# 1 = fake, 0 = real
TRAIN_TEXTS = [
    # Fake-ish
    "SHOCKING discovery proves the earth is flat and NASA lied to everyone",
    "You will not believe what this celebrity did, doctors hate her simple trick",
    "Government secretly controls your mind with 5G towers, experts warn",
    "Miracle cure for cancer discovered, big pharma does not want you to know",
    "Alien spaceship landed in my backyard yesterday, exclusive photos inside",
    "BREAKING: drinking coffee instantly makes you immortal according to new study",
    # Real-ish
    "The government announced a new policy on public healthcare funding today",
    "Scientists published a peer-reviewed study on climate change impacts",
    "Local authorities inaugurated a new bridge to reduce city traffic congestion",
    "The World Health Organization released new guidelines on vaccination",
    "The central bank decided to keep interest rates unchanged this quarter",
    "Teachers and students participated in a seminar on digital safety in schools",
]

TRAIN_LABELS = [
    1, 1, 1, 1, 1, 1,   # fake
    0, 0, 0, 0, 0, 0    # real
]

SENSATIONAL_WORDS = [
    "shocking", "shock", "secret", "exposed", "miracle", "unbelievable",
    "you will not believe", "doctors hate", "cure", "breaking", "exclusive",
    "banned", "mind-blowing", "crazy", "insane"
]

CLICKBAIT_PHRASES = [
    "you won't believe", "will not believe", "what happens next",
    "this one simple trick", "number 3 will", "before they delete this",
]

OPINION_WORDS = [
    "i think", "i believe", "in my opinion", "honestly", "personally",
    "i feel", "we think", "we believe"
]

PRONOUNS = [
    "i", "you", "we", "they", "he", "she"
]


def _clean_text(text: str) -> str:
    text = text.replace("\n", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def build_demo_model() -> Pipeline:
    """
    Build a simple TF-IDF + Logistic Regression pipeline
    trained on small synthetic data, only for demo purposes.
    """
    vectorizer = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        max_features=5000,
        stop_words="english"
    )
    clf = LogisticRegression(max_iter=300)
    pipe = Pipeline([
        ("tfidf", vectorizer),
        ("clf", clf)
    ])
    pipe.fit(TRAIN_TEXTS, TRAIN_LABELS)
    return pipe


MODEL: Pipeline = build_demo_model()


def _compute_basic_stats(text: str) -> Dict:
    words = re.findall(r"\w+", text)
    word_count = len(words)
    char_count = len(text)
    exclamations = text.count("!")
    questions = text.count("?")

    all_caps_words = [w for w in words if len(w) > 3 and w.isupper()]
    all_caps_ratio = len(all_caps_words) / word_count if word_count else 0

    return {
        "word_count": word_count,
        "char_count": char_count,
        "exclamation_count": exclamations,
        "question_mark_count": questions,
        "all_caps_ratio": round(all_caps_ratio, 3),
        "all_caps_words": all_caps_words
    }


def _score_sensationalism(text: str) -> Tuple[float, List[str]]:
    lower = text.lower()
    hits = []
    for w in SENSATIONAL_WORDS:
        if w in lower:
            hits.append(w)
    score = 0.0
    if hits:
        score = min(1.0, 0.3 + 0.1 * len(hits))
    return score, hits


def _score_clickbait(text: str) -> float:
    lower = text.lower()
    score = 0.0
    for phrase in CLICKBAIT_PHRASES:
        if phrase in lower:
            score += 0.3
    score += min(0.4, 0.05 * text.count("!"))
    score += min(0.3, 0.05 * text.count("?"))
    return float(min(score, 1.0))


def _score_subjectivity(text: str) -> float:
    lower = text.lower()
    words = re.findall(r"\w+", lower)
    wc = len(words) or 1
    pronoun_count = sum(1 for w in words if w in PRONOUNS)
    opinion_hits = sum(lower.count(w) for w in OPINION_WORDS)
    score = 0.0
    score += pronoun_count / wc
    score += 0.2 * opinion_hits
    return float(min(score, 1.0))


def _build_debate(label_fake_prob: float,
                  sensational_score: float,
                  clickbait_score: float,
                  subjectivity_score: float) -> Dict[str, List[str]]:
    # Arguments suggesting it is fake
    for_fake = []
    if label_fake_prob > 0.6:
        for_fake.append("The ML model assigns a relatively high probability that this is fake.")
    if sensational_score > 0.3:
        for_fake.append("The text uses sensational or exaggerated language, which is common in misleading articles.")
    if clickbait_score > 0.3:
        for_fake.append("The style resembles clickbait headlines, often associated with low-credibility sources.")
    if subjectivity_score > 0.4:
        for_fake.append("The language is quite subjective and opinionated rather than neutral and factual.")

    if not for_fake:
        for_fake.append("There are limited clear signals of fake patterns in the text; still, all news should be cross-checked.")

    # Arguments suggesting it is real
    for_real = []
    if label_fake_prob < 0.4:
        for_real.append("The ML model believes this could be more likely real than fake.")
    if sensational_score < 0.2 and clickbait_score < 0.2:
        for_real.append("The text does not heavily rely on sensational or clickbait language.")
    if subjectivity_score < 0.3:
        for_real.append("The writing appears relatively neutral and less opinionated.")

    for_real.append("If the article cites verifiable data, official sources, or reputable institutions, that supports authenticity (always verify manually).")

    return {
        "for_fake": for_fake,
        "for_real": for_real
    }


def _get_highlight_tokens(text: str,
                          sensational_hits: List[str],
                          all_caps_words: List[str]) -> List[str]:
    lower = text.lower()
    tokens = set()
    for w in sensational_hits:
        tokens.add(w)
    for w in all_caps_words:
        tokens.add(w)
    # Also highlight repeated words that appear a lot
    words = re.findall(r"\w+", lower)
    freq = {}
    for w in words:
        freq[w] = freq.get(w, 0) + 1
    for w, c in freq.items():
        if c >= 5 and len(w) > 3:
            tokens.add(w)
    return list(tokens)


def analyze_text(text: str) -> Dict:
    """
    Full analysis pipeline: ML prediction + heuristic scores + debate.
    Returns a plain dict suitable for JSON response.
    """
    cleaned = _clean_text(text)
    if not cleaned:
        raise ValueError("Text is empty after cleaning.")

    # ML model prediction
    probs = MODEL.predict_proba([cleaned])[0]
    prob_fake = float(probs[1])
    prob_real = float(probs[0])
    label = "fake" if prob_fake >= 0.5 else "real"
    confidence = float(max(prob_fake, prob_real))

    stats = _compute_basic_stats(cleaned)
    sensational_score, sensational_hits = _score_sensationalism(cleaned)
    clickbait_score = _score_clickbait(cleaned)
    subjectivity_score = _score_subjectivity(cleaned)

    highlights = _get_highlight_tokens(
        cleaned,
        sensational_hits=sensational_hits,
        all_caps_words=stats["all_caps_words"]
    )

    debate = _build_debate(
        label_fake_prob=prob_fake,
        sensational_score=sensational_score,
        clickbait_score=clickbait_score,
        subjectivity_score=subjectivity_score
    )

    return {
        "label": label,
        "confidence": round(confidence, 3),
        "prob_fake": round(prob_fake, 3),
        "prob_real": round(prob_real, 3),
        "scores": {
            "sensationalism": round(sensational_score, 3),
            "clickbait": round(clickbait_score, 3),
            "subjectivity": round(subjectivity_score, 3),
        },
        "highlights": highlights,
        "debate": debate,
        "meta": {
            "word_count": stats["word_count"],
            "char_count": stats["char_count"],
            "exclamation_count": stats["exclamation_count"],
            "question_mark_count": stats["question_mark_count"],
            "all_caps_ratio": stats["all_caps_ratio"],
        },
    }
