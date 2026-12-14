# Person 2 | AI category classification

Input is the category table prepared by Person 1. Train from the milestone root with the command below.

~~~powershell
.\.venv\Scripts\python.exe -m person_2_classification.train
.\.venv\Scripts\python.exe -c "from person_2_classification.classifier import get_classifier; print(get_classifier().predict('My laptop keyboard is broken'))"
~~~

The pipeline combines TF-IDF word unigrams and bigrams with character sequences of length 3 to 5. Balanced logistic regression predicts Network, VPN, Email, Software, Hardware, Access, Security or General IT. The saved category.joblib contains the feature extractors and classifier.

[metrics.json](metrics.json) reports per-class and aggregate precision, recall, F1 and accuracy. The confusion matrix uses true labels down the rows and predicted labels across columns in the order recorded under labels. Review the scenario holdout and the separate 160-example challenge set independently.

The API wrapper can override a prediction for security terms, return General IT below 0.40 confidence or use keyword rules when a model is unavailable. The model evaluation precedes those rules. Check the classification source and health flags when demonstrating inference.
