from typing import Any


class PhotometryCandidate:
    magnitude: float
    filter: str
    error: float
    location: str
    timestamp: Any
    source: str

    def __init__(
        self,
        magnitude: float,
        filter: str,
        error: float,
        location: str,
        timestamp: Any,
        source: str,
    ) -> None:
        self.magnitude = magnitude
        self.filter = filter
        self.error = error
        self.location = location
        self.timestamp = timestamp
        self.source = source

    def __str__(self):
        s = (
            f"{self.location}: mag: {self.magnitude}, filter: {self.filter}, error: {self.error}, "
            f"timestamp: {self.timestamp} , source: {self.source}"
        )
        return s

    def __repr__(self):
        s = (
            f"{{location: '{self.location}', magnitude: {self.magnitude}, filter: '{self.filter}', error: {self.error}, "
            f"timestamp: {self.timestamp} , source: '{self.source}'}}"
        )
        return s

    def __eq__(self, other):
        return (
            self.magnitude == other.magnitude
            and self.filter == other.filter
            and self.error == other.error
            and self.location == other.location
            and self.source == other.source
            and self.timestamp == other.timestamp
        )
