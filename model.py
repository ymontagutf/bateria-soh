"""Inferencia KNN de cinco vecinos en las unidades originales del notebook."""
import numpy as np

FEATURES = ("Step_Time(s)", "Voltage(V)", "Current(A)", "Mileage(m)", "SOC")
NEIGHBORS = 5


def classify(row, points, classes):
    delta = points - np.asarray(row, dtype=np.float64)
    distances = np.einsum("ij,ij->i", delta, delta)
    nearest = np.argpartition(distances, NEIGHBORS - 1)[:NEIGHBORS]
    # Si la última distancia empata, conservar el orden de entrenamiento.
    boundary = distances[nearest].max()
    closer = np.flatnonzero(distances < boundary)
    tied = np.flatnonzero(distances == boundary)
    nearest = np.concatenate((closer, tied[: NEIGHBORS - len(closer)]))
    votes = np.bincount(classes[nearest], minlength=8)[1:]
    return int(votes.argmax() + 1), votes
