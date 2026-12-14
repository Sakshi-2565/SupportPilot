from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from training import train


if __name__ == "__main__":
    model = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), stop_words="english",
                                  sublinear_tf=True, max_features=5000)),
        ("clf", LogisticRegression(C=1, max_iter=1000, class_weight="balanced", random_state=42))])
    train(model, "priority", Path(__file__).parent)
