from collections.abc import Sequence
from typing import TypedDict

from custom_code.photometry.photometry_types import PhotometryCandidate


class ClassificationInformation(TypedDict):
    classification_origin: str
    classifier_name: str
    class_name: str
    classifier_version: str
    probability: float | None


class TargetCandidate(TypedDict):
    name: str
    ra: float
    dec: float
    known_aliases: list[str]
    lightcurve: Sequence[PhotometryCandidate]
    survey: str | None
    classification: ClassificationInformation | None
