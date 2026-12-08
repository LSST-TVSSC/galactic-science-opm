from datetime import datetime, timezone

from django.test import TransactionTestCase

from custom_code.classifications.ClassificationCreator import ClassificationCreator
from custom_code.target_models import (
    ClassificationGeneralized,
    ClassificationSource,
    GalacticTarget,
)
from custom_code.targets.target_types import TargetCandidate


class TestClassificationCreator(TransactionTestCase):
    def test_should_create_classfications_from_candidates(self):

        existing_targets = (
            GalacticTarget.objects.create(
                name="ZTF26abdwauc", ra=285.90945662498603, dec=-25.534577312499998
            ),
            GalacticTarget.objects.create(
                name="ZTF20adjbbvq", ra=282.18004242953185, dec=0.1652681584040193
            ),
        )
        timestamp_as_classifier_version = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        EXPECTED_CLASSIFICATION_SOURCE = [
            ClassificationSource(
                class_name="CV",
                classification_origin="astroCOLIBRI",
                classifier_name="some-broker",
                classifier_version=str(timestamp_as_classifier_version),
            ),
        ]
        EXPECTED_CLASSIFICATION = [
            ClassificationGeneralized(
                target=existing_targets[0],
                source=EXPECTED_CLASSIFICATION_SOURCE[0],
                name="CV",
                probability=-1,
            ),
            ClassificationGeneralized(
                target=existing_targets[1],
                source=EXPECTED_CLASSIFICATION_SOURCE[0],
                name="CV",
                probability=-1,
            ),
        ]

        # GIVEN a list of candidates
        timestamp_as_classifier_version = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        TARGET_CANDIDATES: list[TargetCandidate] = [
            {
                "name": "ZTF26abdwauc",
                "ra": 285.90945662498603,
                "dec": -25.534577312499998,
                "known_aliases": [],
                "lightcurve": [],
                "survey": "ztf",
                "classification": {
                    "class_name": "CV",
                    "classification_origin": "astroCOLIBRI",
                    "classifier_name": "some-broker",
                    "classifier_version": str(timestamp_as_classifier_version),
                    "probability": -1,
                },
            },
            {
                "name": "ZTF20adjbbvq",
                "ra": 282.18004242953185,
                "dec": 0.1652681584040193,
                "known_aliases": [],
                "lightcurve": [],
                "survey": "ztf",
                "classification": {
                    "class_name": "CV",
                    "classification_origin": "astroCOLIBRI",
                    "classifier_name": "some-broker",
                    "classifier_version": str(timestamp_as_classifier_version),
                    "probability": -1,
                },
            },
        ]
        classification_creator = ClassificationCreator()
        # WHEN testee is called
        _sources, _new_classifications, updated_classifications = (
            classification_creator.create_classifications_from_candidates(
                TARGET_CANDIDATES
            )
        )
        for expected in EXPECTED_CLASSIFICATION:
            exists = ClassificationGeneralized.objects.filter(
                target__name=expected.target.name,
                source__classification_origin=expected.source.classification_origin,
                name=expected.name,
                probability=expected.probability,
            ).exists()
            self.assertTrue(
                exists,
                f"Did not find match for {expected} in created ClassificationGeneralized",
            )

        for expected in EXPECTED_CLASSIFICATION_SOURCE:
            exists = ClassificationSource.objects.filter(
                class_name=expected.class_name,
                classification_origin=expected.classification_origin,
                classifier_name=expected.classifier_name,
                classifier_version=expected.classifier_version,
            ).exists()
            self.assertTrue(
                exists,
                f"Did not find match for {expected} in created ClassificationSource",
            )

        self.assertListEqual(updated_classifications, [])

    def test_should_create_classfications_from_targets(self):

        existing_targets = (
            GalacticTarget.objects.create(
                name="ZTF26abdwauc", ra=285.90945662498603, dec=-25.534577312499998
            ),
            GalacticTarget.objects.create(
                name="ZTF20adjbbvq", ra=282.18004242953185, dec=0.1652681584040193
            ),
        )
        timestamp_as_classifier_version = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        EXPECTED_CLASSIFICATION_SOURCE = [
            ClassificationSource(
                class_name="CV",
                classification_origin="astroCOLIBRI",
                classifier_name="some-broker",
                classifier_version=str(timestamp_as_classifier_version),
            ),
        ]
        EXPECTED_CLASSIFICATION = [
            ClassificationGeneralized(
                target=existing_targets[0],
                source=EXPECTED_CLASSIFICATION_SOURCE[0],
                name="CV",
                probability=-1,
            ),
            ClassificationGeneralized(
                target=existing_targets[1],
                source=EXPECTED_CLASSIFICATION_SOURCE[0],
                name="CV",
                probability=-1,
            ),
        ]

        # GIVEN a list of candidates
        timestamp_as_classifier_version = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        TARGET_CANDIDATES: list[TargetCandidate] = [
            {
                "name": "ZTF26abdwauc",
                "ra": 285.90945662498603,
                "dec": -25.534577312499998,
                "known_aliases": [],
                "lightcurve": [],
                "survey": "ztf",
                "classification": {
                    "class_name": "CV",
                    "classification_origin": "astroCOLIBRI",
                    "classifier_name": "some-broker",
                    "classifier_version": str(timestamp_as_classifier_version),
                    "probability": -1,
                },
            },
            {
                "name": "ZTF20adjbbvq",
                "ra": 282.18004242953185,
                "dec": 0.1652681584040193,
                "known_aliases": [],
                "lightcurve": [],
                "survey": "ztf",
                "classification": {
                    "class_name": "CV",
                    "classification_origin": "astroCOLIBRI",
                    "classifier_name": "some-broker",
                    "classifier_version": str(timestamp_as_classifier_version),
                    "probability": -1,
                },
            },
        ]
        classification_creator = ClassificationCreator()
        # WHEN testee is called
        _sources, _new_classifications, updated_classifications = (
            classification_creator.create_classifications_for_targets(
                list(existing_targets), TARGET_CANDIDATES
            )
        )
        for expected in EXPECTED_CLASSIFICATION:
            exists = ClassificationGeneralized.objects.filter(
                target__name=expected.target.name,
                source__classification_origin=expected.source.classification_origin,
                name=expected.name,
                probability=expected.probability,
            ).exists()
            self.assertTrue(
                exists,
                f"Did not find match for {expected} in created ClassificationGeneralized",
            )

        for expected in EXPECTED_CLASSIFICATION_SOURCE:
            exists = ClassificationSource.objects.filter(
                class_name=expected.class_name,
                classification_origin=expected.classification_origin,
                classifier_name=expected.classifier_name,
                classifier_version=expected.classifier_version,
            ).exists()
            self.assertTrue(
                exists,
                f"Did not find match for {expected} in created ClassificationSource",
            )

        self.assertListEqual(updated_classifications, [])
