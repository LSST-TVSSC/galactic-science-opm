import datetime

from astropy.time import TimezoneInfo
from django.test import TransactionTestCase
from tom_dataproducts.models import PhotometryReducedDatum
from tom_targets.models import BaseTarget

from custom_code.classifications.ClassificationCreator import ClassificationCreator
from custom_code.observations.ExpectedVisitsApiClient import ExpectedVisitsApiClient
from custom_code.photometry.photometry_types import PhotometryCandidate
from custom_code.photometry.PhotometryApiClient import (
    PhotometryApiClient,
)
from custom_code.photometry.PhotometryCreator import PhotometryCreator
from custom_code.target_models import (
    ClassificationGeneralized,
    ClassificationSource,
    GalacticTarget,
)
from custom_code.targets.AstroColibriPipeline import AstroColibriPipeline
from custom_code.targets.TargetApiClient import TargetApiClient
from custom_code.targets.TargetCreator import TargetCreator
from custom_code.tests.helpers import assert_instances_match


def logger(style, message):
    pass


timestamp_as_classifier_version = datetime.datetime.now(datetime.timezone.utc).replace(
    hour=0, minute=0, second=0, microsecond=0
)


# These are all mocks for the test
class MockTargetApiClient(TargetApiClient):
    def fetch_potential_targets(self, class_name, survey, start_date, since_n_days):
        target_candidates = [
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
        return target_candidates, None


class MockExpectedVisitsApiClient(ExpectedVisitsApiClient):
    def get_expected_visits_for_targets(self, targets):

        info = {
            "ZTF26abdwauc": {
                "success": True,
                "visits": 42,
                "name": "ZTF26abdwauc",
            },
            "ZTF20adjbbvq": {
                "success": True,
                "visits": 42,
                "name": "ZTF20adjbbvq",
            },
        }
        return info


class MockPhotometryApiClient(PhotometryApiClient):
    def __init__(self):
        self.call_counter = 0

    def fetch_photometry_for_targets(self, targets, survey):
        PHOTOMETRY_CANDIDATES = [
            PhotometryCandidate(
                20.309108461379605,
                "ZTF_g",
                0.26643242359717245,
                "ZTF26abdwauc",
                datetime.datetime(2025, 12, 7, 12, 46, 46, 4173, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.755860335859563,
                "ZTF_r",
                0.21424798385515845,
                "ZTF20adjbbvq",
                datetime.datetime(
                    2025, 12, 5, 12, 51, 24, 998395, tzinfo=TimezoneInfo()
                ),
                "ALERCE",
            ),
        ]
        results = []
        for target in targets:
            result = [t for t in PHOTOMETRY_CANDIDATES if t.location == target.name]
            if len(result) > 0:
                results.append(result[0])
        return results, None


class TestAstroColibriTargetCreationPipeline(TransactionTestCase):
    def test_should_run_complete_astrocolibri_pipeline(self):

        mock_target_api_client = MockTargetApiClient()
        mock_visits_api_client = MockExpectedVisitsApiClient()
        mock_photometry_api_client = MockPhotometryApiClient()

        pipeline = AstroColibriPipeline(
            target_api_client=mock_target_api_client,
            target_creator=TargetCreator(),
            visits_checker=mock_visits_api_client,
            photometry_fetcher=mock_photometry_api_client,
            photometry_creator=PhotometryCreator(),
            classification_creator=ClassificationCreator(),
            logger=logger,
        )

        # WHEN the pipeline runs
        pipeline.run(
            class_names=(None,),
            survey=None,
            start_date=None,
            since_n_days=2,
        )

        all_targets = GalacticTarget.objects.all()
        target_ZTF26abdwauc = BaseTarget.objects.get(name="ZTF26abdwauc")
        target_ZTF20adjbbvq = BaseTarget.objects.get(name="ZTF20adjbbvq")

        EXPECTED_TARGETS = [
            GalacticTarget(
                name="ZTF26abdwauc",
                ra=285.90945662498603,
                dec=-25.534577312499998,
                permissions=GalacticTarget.Permissions.PUBLIC.value,
                known_variability="None",
                known_extragalactic="",
                expected_visits=42,
            ),
            GalacticTarget(
                name="ZTF20adjbbvq",
                ra=282.18004242953185,
                dec=0.1652681584040193,
                permissions=GalacticTarget.Permissions.PUBLIC.value,
                known_variability="None",
                known_extragalactic="",
                expected_visits=42,
            ),
        ]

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
                target=EXPECTED_TARGETS[0],
                source=EXPECTED_CLASSIFICATION_SOURCE[0],
                name="CV",
                probability=-1,
            ),
            ClassificationGeneralized(
                target=EXPECTED_TARGETS[1],
                source=EXPECTED_CLASSIFICATION_SOURCE[0],
                name="CV",
                probability=-1,
            ),
        ]

        FIELDS_TO_CHECK = [
            "name",
            "dec",
            "ra",
            "known_variability",
            "known_extragalactic",
            "permissions",
            "expected_visits",
        ]

        # THEN all existing and expedted targets should be in the database
        # AND should be public
        # AND should have expected_visits set
        assert_instances_match(EXPECTED_TARGETS, all_targets, FIELDS_TO_CHECK)

        # AND should have classifications set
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

        all_phot = PhotometryReducedDatum.objects.all()

        EXPECTED_DATUMS = [
            PhotometryReducedDatum(
                brightness=20.309108461379605,
                bandpass="ZTF_g",
                brightness_error=0.26643242359717245,
                source_location="ZTF26abdwauc",
                timestamp=datetime.datetime(
                    2025, 12, 7, 12, 46, 46, 4173, tzinfo=TimezoneInfo()
                ),
                source_name="ALERCE",
                target=target_ZTF26abdwauc,
            ),
            PhotometryReducedDatum(
                brightness=19.755860335859563,
                bandpass="ZTF_r",
                brightness_error=0.21424798385515845,
                source_location="ZTF20adjbbvq",
                timestamp=datetime.datetime(
                    2025, 12, 5, 12, 51, 24, 998395, tzinfo=TimezoneInfo()
                ),
                source_name="ALERCE",
                target=target_ZTF20adjbbvq,
            ),
        ]

        PHOT_FIELDS = [
            "brightness",
            "bandpass",
            "brightness_error",
            "source_location",
            "timestamp",
            "source_name",
            "target",
        ]

        # AND all PhotometryReducedDatums should be correctly created
        assert_instances_match(
            EXPECTED_DATUMS, all_phot, PHOT_FIELDS, "source_location"
        )
