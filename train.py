"""Reproduce el experimento KNN sin SOH como variable de entrada."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.under_sampling import RandomUnderSampler
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier

from model import FEATURES, classify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    source = parser.parse_args().csv
    data = pd.read_csv(source, usecols=[*FEATURES, "SOH", "BATT"])
    features = data[list(FEATURES)]
    labels = pd.cut(
        data["SOH"].where(data["SOH"].between(0, 1)),
        [0, 0.80, 0.82, 0.85, 0.88, 0.91, 0.95, np.inf],
        labels=list("7654321"),
        right=False,
    )
    x_train, x_test, y_train, y_test = train_test_split(
        features, labels, test_size=0.20, random_state=42, stratify=labels
    )
    samples, targets = SMOTE(sampling_strategy={"6": 30000}, random_state=42).fit_resample(
        x_train, y_train
    )
    samples, targets = RandomUnderSampler(
        sampling_strategy={"7": 35000}, random_state=42
    ).fit_resample(samples, targets)

    model = KNeighborsClassifier().fit(samples, targets)
    predictions = model.predict(x_test)
    points = samples.to_numpy(dtype=np.float64)
    classes = targets.to_numpy(dtype=np.uint8)
    probe = x_test.sample(n=256, random_state=42)
    expected = model.predict_proba(probe)
    for row, probability in zip(probe.to_numpy(), expected, strict=True):
        _, votes = classify(row, points, classes)
        np.testing.assert_array_equal(votes / 5, probability)

    battery_train = set(data.loc[x_train.index, "BATT"])
    battery_test = set(data.loc[x_test.index, "BATT"])
    metadata = {
        "rows": len(data),
        "train_rows": len(samples),
        "test_rows": len(x_test),
        "accuracy": accuracy_score(y_test, predictions),
        "weighted_f1": f1_score(y_test, predictions, average="weighted"),
        "overlap_batteries": len(battery_train & battery_test),
        "test_batteries": len(battery_test),
        "range_min": x_train.min().tolist(),
        "range_max": x_train.max().tolist(),
        "example": x_test.iloc[0].tolist(),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
    }
    destination = Path(__file__).resolve().parent
    np.savez_compressed(destination / "knn.npz", points=points, classes=classes)
    (destination / "metrics.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
