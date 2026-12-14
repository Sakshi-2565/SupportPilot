from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline
from training import train


def build():
    features = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2, strip_accents="unicode")),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True,
                                 min_df=3, max_features=60000))])
    return Pipeline([("features", features),
                     ("clf", LogisticRegression(max_iter=3000, C=10, class_weight="balanced"))])


if __name__ == "__main__":
    train(build(), "category", Path(__file__).parent)
