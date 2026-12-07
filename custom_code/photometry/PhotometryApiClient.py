from abc import ABC, abstractmethod

from custom_code.photometry.photometry_types import PhotometryCandidate


class PhotometryApiClient(ABC):
    @abstractmethod
    def fetch_photometry_for_targets(
        self, targets, survey
    ) -> tuple[list[PhotometryCandidate], None | Exception]: ...
