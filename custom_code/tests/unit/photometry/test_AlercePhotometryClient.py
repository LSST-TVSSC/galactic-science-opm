import datetime
from math import log, log10
from unittest import mock

import pandas as pd
from astropy.time import TimezoneInfo
from django.test import TransactionTestCase

from custom_code.photometry.AlercePhotometryClient import AlercePhotometryClient
from custom_code.photometry.PhotometryApiClient import PhotometryCandidate
from custom_code.target_models import GalacticTarget
from custom_code.tests.helpers import assert_instances_match
from custom_code.tests.mocks.responses.alerce__query_detections__ZTF21abasvhl import (
    DEFAULT_DETECTION_RESULT,
)
from custom_code.tests.mocks.responses.alerce__query_forced_photometry__ZTF21abasvhl import (
    DEFAULT_FORCED_PHOTOMETRY_RESULT,
)


class TestAlercePhotometryClient(TransactionTestCase):
    def test_should_fetch_photometry_and_convert_to_candidates(
        self,
    ):

        SURVEY = "ztf"
        TARGETS = [
            GalacticTarget(
                name="ZTF21abasvhl", ra=209.84372587578667, dec=47.12126690610595
            ),
            GalacticTarget(
                name="ZTF26abasvhm", ra=206.84372587578667, dec=46.12126690610595
            ),
        ]

        EXPECTED_RESULTS = [
            PhotometryCandidate(
                20.329191,
                "ZTF_g",
                0.27630877,
                "ZTF21abasvhl",
                datetime.datetime(
                    2025, 11, 23, 12, 54, 20, 1589, tzinfo=TimezoneInfo()
                ),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.972315,
                "ZTF_r",
                0.2417613,
                "ZTF21abasvhl",
                datetime.datetime(2025, 11, 26, 11, 50, 0, 3858, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.954105,
                "ZTF_r",
                0.2373396,
                "ZTF21abasvhl",
                datetime.datetime(2025, 12, 13, 11, 48, 30, 966, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.831471089064905,
                "ZTF_r",
                0.10057333271756115,
                "ZTF21abasvhl",
                datetime.datetime(2025, 12, 11, 11, 51, 27, 6, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                20.309108461379605,
                "ZTF_g",
                0.26643242359717245,
                "ZTF21abasvhl",
                datetime.datetime(2025, 12, 7, 12, 46, 46, 4173, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.755860335859563,
                "ZTF_r",
                0.21424798385515845,
                "ZTF21abasvhl",
                datetime.datetime(
                    2025, 12, 5, 12, 51, 24, 998395, tzinfo=TimezoneInfo()
                ),
                "ALERCE",
            ),
            # second target
            PhotometryCandidate(
                20.329191,
                "ZTF_g",
                0.27630877,
                "ZTF26abasvhm",
                datetime.datetime(
                    2025, 11, 23, 12, 54, 20, 1589, tzinfo=TimezoneInfo()
                ),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.972315,
                "ZTF_r",
                0.2417613,
                "ZTF26abasvhm",
                datetime.datetime(2025, 11, 26, 11, 50, 0, 3858, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.954105,
                "ZTF_r",
                0.2373396,
                "ZTF26abasvhm",
                datetime.datetime(2025, 12, 13, 11, 48, 30, 966, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.831471089064905,
                "ZTF_r",
                0.10057333271756115,
                "ZTF26abasvhm",
                datetime.datetime(2025, 12, 11, 11, 51, 27, 6, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                20.309108461379605,
                "ZTF_g",
                0.26643242359717245,
                "ZTF26abasvhm",
                datetime.datetime(2025, 12, 7, 12, 46, 46, 4173, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.755860335859563,
                "ZTF_r",
                0.21424798385515845,
                "ZTF26abasvhm",
                datetime.datetime(
                    2025, 12, 5, 12, 51, 24, 998395, tzinfo=TimezoneInfo()
                ),
                "ALERCE",
            ),
        ]

        with mock.patch(
            "custom_code.photometry.AlercePhotometryClient.Alerce"
        ) as mocked:
            # GIVEN mock implementation for Alerce query_detections
            def replacement_detections(*args, **kwargs):
                _name = args[0]
                result = pd.DataFrame.from_dict(
                    DEFAULT_DETECTION_RESULT, orient="tight"
                )
                return result

            # GIVEN mock implementation for Alerce query_forced_photometry
            def replacement_forced(*args, **kwargs):
                _name = args[0]
                result = pd.DataFrame.from_dict(
                    DEFAULT_FORCED_PHOTOMETRY_RESULT, orient="tight"
                )
                return result

            instance = mocked.return_value
            instance.query_detections.side_effect = replacement_detections
            instance.query_forced_photometry.side_effect = replacement_forced

            alerce_photometry_client = AlercePhotometryClient()

            # WHEN the testee is called
            actual_result_results, actual_result_error = (
                alerce_photometry_client.fetch_photometry_for_targets(
                    TARGETS, survey=SURVEY
                )
            )
            PHOT_FIELDS = [
                "magnitude",
                "filter",
                "error",
                "location",
                "timestamp",
                "source",
            ]

            # THEN the expcted results should be returned
            assert_instances_match(
                EXPECTED_RESULTS, actual_result_results, PHOT_FIELDS, "timestamp"
            )
            self.assertIsNone(actual_result_error)
            # AND the third party API should called correctly
            for i, call_args in enumerate(instance.query_detections.call_args_list):
                target = TARGETS[i]
                name = target.name
                self.assertEqual(call_args.args[0], name)
                self.assertEqual(call_args.kwargs["format"], "pandas")
                self.assertEqual(call_args.kwargs["survey"], SURVEY)
            for i, call_args in enumerate(
                instance.query_forced_photometry.call_args_list
            ):
                target = TARGETS[i]
                name = target.name
                self.assertEqual(call_args.args[0], name)
                self.assertEqual(call_args.kwargs["format"], "pandas")
                self.assertEqual(call_args.kwargs["survey"], SURVEY)

    def test_should_fetch_photometry_and_convert_to_candidates_with_lsst(
        self,
    ):

        SURVEY = "lsst"
        TARGETS = [
            GalacticTarget(
                name="LSST_123123", ra=209.84372587578667, dec=47.12126690610595
            ),
            GalacticTarget(
                name="LSST_321321", ra=206.84372587578667, dec=46.12126690610595
            ),
        ]

        EXPECTED_RESULTS = [
            PhotometryCandidate(
                20.329191,
                "ZTF_g",
                0.27630877,
                "LSST_123123",
                datetime.datetime(
                    2025, 11, 23, 12, 54, 20, 1589, tzinfo=TimezoneInfo()
                ),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.972315,
                "ZTF_r",
                0.2417613,
                "LSST_123123",
                datetime.datetime(2025, 11, 26, 11, 50, 0, 3858, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.954105,
                "ZTF_r",
                0.2373396,
                "LSST_123123",
                datetime.datetime(2025, 12, 13, 11, 48, 30, 966, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.831471089064905,
                "ZTF_r",
                0.10057333271756115,
                "LSST_123123",
                datetime.datetime(2025, 12, 11, 11, 51, 27, 6, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                20.309108461379605,
                "ZTF_g",
                0.26643242359717245,
                "LSST_123123",
                datetime.datetime(2025, 12, 7, 12, 46, 46, 4173, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.755860335859563,
                "ZTF_r",
                0.21424798385515845,
                "LSST_123123",
                datetime.datetime(
                    2025, 12, 5, 12, 51, 24, 998395, tzinfo=TimezoneInfo()
                ),
                "ALERCE",
            ),
            # second target
            PhotometryCandidate(
                20.329191,
                "ZTF_g",
                0.27630877,
                "LSST_321321",
                datetime.datetime(
                    2025, 11, 23, 12, 54, 20, 1589, tzinfo=TimezoneInfo()
                ),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.972315,
                "ZTF_r",
                0.2417613,
                "LSST_321321",
                datetime.datetime(2025, 11, 26, 11, 50, 0, 3858, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.954105,
                "ZTF_r",
                0.2373396,
                "LSST_321321",
                datetime.datetime(2025, 12, 13, 11, 48, 30, 966, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.831471089064905,
                "ZTF_r",
                0.10057333271756115,
                "LSST_321321",
                datetime.datetime(2025, 12, 11, 11, 51, 27, 6, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                20.309108461379605,
                "ZTF_g",
                0.26643242359717245,
                "LSST_321321",
                datetime.datetime(2025, 12, 7, 12, 46, 46, 4173, tzinfo=TimezoneInfo()),
                "ALERCE",
            ),
            PhotometryCandidate(
                19.755860335859563,
                "ZTF_r",
                0.21424798385515845,
                "LSST_321321",
                datetime.datetime(
                    2025, 12, 5, 12, 51, 24, 998395, tzinfo=TimezoneInfo()
                ),
                "ALERCE",
            ),
        ]

        with mock.patch(
            "custom_code.photometry.AlercePhotometryClient.Alerce"
        ) as mocked:
            # GIVEN mock implementation for Alerce query_detections
            def replacement_detections(*args, **kwargs):
                _name = args[0]
                result = pd.DataFrame.from_dict(
                    DEFAULT_DETECTION_RESULT, orient="tight"
                )
                return result

            # GIVEN mock implementation for Alerce query_forced_photometry
            def replacement_forced(*args, **kwargs):
                _name = args[0]
                result = pd.DataFrame.from_dict(
                    DEFAULT_FORCED_PHOTOMETRY_RESULT, orient="tight"
                )
                return result

            instance = mocked.return_value
            instance.query_detections.side_effect = replacement_detections
            instance.query_forced_photometry.side_effect = replacement_forced

            alerce_photometry_client = AlercePhotometryClient()

            # WHEN the testee is called
            actual_result_results, actual_result_error = (
                alerce_photometry_client.fetch_photometry_for_targets(
                    TARGETS, survey=SURVEY
                )
            )
            PHOT_FIELDS = [
                "magnitude",
                "filter",
                "error",
                "location",
                "timestamp",
                "source",
            ]

            # THEN the expcted results should be returned
            assert_instances_match(
                EXPECTED_RESULTS, actual_result_results, PHOT_FIELDS, "timestamp"
            )
            self.assertIsNone(actual_result_error)
            # AND the third party API should called correctly
            for i, call_args in enumerate(instance.query_detections.call_args_list):
                target = TARGETS[i]
                name = target.name
                alerce_name = str(name)[5:]
                self.assertEqual(call_args.args[0], alerce_name)
                self.assertEqual(call_args.kwargs["format"], "pandas")
                self.assertEqual(call_args.kwargs["survey"], SURVEY)
            for i, call_args in enumerate(
                instance.query_forced_photometry.call_args_list
            ):
                target = TARGETS[i]
                name = target.name
                alerce_name = str(name)[5:]
                self.assertEqual(call_args.args[0], alerce_name)
                self.assertEqual(call_args.kwargs["format"], "pandas")
                self.assertEqual(call_args.kwargs["survey"], SURVEY)

    def test_should_fetch_photometry_and_convert_to_candidates_with_empty_survey(
        self,
    ):

        SURVEY = None
        TARGETS = [
            GalacticTarget(
                name="LSST_123123", ra=209.84372587578667, dec=47.12126690610595
            ),
            GalacticTarget(
                name="LSST_321321", ra=206.84372587578667, dec=46.12126690610595
            ),
        ]

        def adjust_scienceflux(candidate: PhotometryCandidate):
            return -2.5 * log10(candidate.magnitude) + 31.4

        def adjust_scienceflux_err(candidate: PhotometryCandidate, original_magnitude):
            return 2.5 / log(10) * (candidate.error / original_magnitude)

        def adjust_for_lsst(candidate: PhotometryCandidate):
            original_magnitude = candidate.magnitude
            candidate.magnitude = adjust_scienceflux(candidate)
            candidate.error = adjust_scienceflux_err(candidate, original_magnitude)
            return candidate

        EXPECTED_RESULTS = [
            adjust_for_lsst(
                PhotometryCandidate(
                    (20.329191),
                    "lsst_1",
                    0.27630877,
                    "LSST_123123",
                    datetime.datetime(
                        2025, 11, 23, 12, 54, 20, 1589, tzinfo=TimezoneInfo()
                    ),
                    "ALERCE",
                )
            ),
            adjust_for_lsst(
                PhotometryCandidate(
                    (19.972315),
                    "lsst_2",
                    0.2417613,
                    "LSST_123123",
                    datetime.datetime(
                        2025, 11, 26, 11, 50, 0, 3858, tzinfo=TimezoneInfo()
                    ),
                    "ALERCE",
                )
            ),
            adjust_for_lsst(
                PhotometryCandidate(
                    (19.954105),
                    "lsst_2",
                    0.2373396,
                    "LSST_123123",
                    datetime.datetime(
                        2025, 12, 13, 11, 48, 30, 966, tzinfo=TimezoneInfo()
                    ),
                    "ALERCE",
                )
            ),
            adjust_for_lsst(
                PhotometryCandidate(
                    (19.831471089064905),
                    "lsst_forced_2",
                    0.10057333271756115,
                    "LSST_123123",
                    datetime.datetime(
                        2025, 12, 11, 11, 51, 27, 6, tzinfo=TimezoneInfo()
                    ),
                    "ALERCE",
                )
            ),
            adjust_for_lsst(
                PhotometryCandidate(
                    (20.309108461379605),
                    "lsst_forced_1",
                    0.26643242359717245,
                    "LSST_123123",
                    datetime.datetime(
                        2025, 12, 7, 12, 46, 46, 4173, tzinfo=TimezoneInfo()
                    ),
                    "ALERCE",
                )
            ),
            adjust_for_lsst(
                PhotometryCandidate(
                    (19.755860335859563),
                    "lsst_forced_2",
                    0.21424798385515845,
                    "LSST_123123",
                    datetime.datetime(
                        2025, 12, 5, 12, 51, 24, 998395, tzinfo=TimezoneInfo()
                    ),
                    "ALERCE",
                )
            ),
            # second target
            adjust_for_lsst(
                PhotometryCandidate(
                    (20.329191),
                    "lsst_1",
                    0.27630877,
                    "LSST_321321",
                    datetime.datetime(
                        2025, 11, 23, 12, 54, 20, 1589, tzinfo=TimezoneInfo()
                    ),
                    "ALERCE",
                )
            ),
            adjust_for_lsst(
                PhotometryCandidate(
                    (19.972315),
                    "lsst_2",
                    0.2417613,
                    "LSST_321321",
                    datetime.datetime(
                        2025, 11, 26, 11, 50, 0, 3858, tzinfo=TimezoneInfo()
                    ),
                    "ALERCE",
                )
            ),
            adjust_for_lsst(
                PhotometryCandidate(
                    (19.954105),
                    "lsst_2",
                    0.2373396,
                    "LSST_321321",
                    datetime.datetime(
                        2025, 12, 13, 11, 48, 30, 966, tzinfo=TimezoneInfo()
                    ),
                    "ALERCE",
                )
            ),
            adjust_for_lsst(
                PhotometryCandidate(
                    (19.831471089064905),
                    "lsst_forced_2",
                    0.10057333271756115,
                    "LSST_321321",
                    datetime.datetime(
                        2025, 12, 11, 11, 51, 27, 6, tzinfo=TimezoneInfo()
                    ),
                    "ALERCE",
                )
            ),
            adjust_for_lsst(
                PhotometryCandidate(
                    (20.309108461379605),
                    "lsst_forced_1",
                    0.26643242359717245,
                    "LSST_321321",
                    datetime.datetime(
                        2025, 12, 7, 12, 46, 46, 4173, tzinfo=TimezoneInfo()
                    ),
                    "ALERCE",
                )
            ),
            adjust_for_lsst(
                PhotometryCandidate(
                    (19.755860335859563),
                    "lsst_forced_2",
                    0.21424798385515845,
                    "LSST_321321",
                    datetime.datetime(
                        2025, 12, 5, 12, 51, 24, 998395, tzinfo=TimezoneInfo()
                    ),
                    "ALERCE",
                )
            ),
        ]

        with mock.patch(
            "custom_code.photometry.AlercePhotometryClient.Alerce"
        ) as mocked:
            # GIVEN mock implementation for Alerce query_detections
            def replacement_detections(*args, **kwargs):
                _name = args[0]
                lsst_results = {**DEFAULT_DETECTION_RESULT}
                lsst_results["columns"] = [
                    "scienceFlux" if v == "magpsf_corr" else v
                    for v in lsst_results["columns"]
                ]
                lsst_results["columns"] = [
                    "scienceFluxErr" if v == "sigmapsf_corr_ext" else v
                    for v in lsst_results["columns"]
                ]
                lsst_results["columns"] = [
                    "band_name" if v == "fid" else v for v in lsst_results["columns"]
                ]
                result = pd.DataFrame.from_dict(lsst_results, orient="tight")
                return result

            # GIVEN mock implementation for Alerce query_forced_photometry
            def replacement_forced(*args, **kwargs):
                _name = args[0]
                lsst_results = {**DEFAULT_FORCED_PHOTOMETRY_RESULT}
                lsst_results["columns"] = [
                    "scienceFlux" if v == "mag_corr" else v
                    for v in lsst_results["columns"]
                ]
                lsst_results["columns"] = [
                    "scienceFluxErr" if v == "e_mag_corr_ext" else v
                    for v in lsst_results["columns"]
                ]
                lsst_results["columns"] = [
                    "band_name" if v == "fid" else v for v in lsst_results["columns"]
                ]
                result = pd.DataFrame.from_dict(lsst_results, orient="tight")
                return result

            instance = mocked.return_value
            instance.query_detections.side_effect = replacement_detections
            instance.query_forced_photometry.side_effect = replacement_forced

            alerce_photometry_client = AlercePhotometryClient()

            # WHEN the testee is called
            actual_result_results, actual_result_error = (
                alerce_photometry_client.fetch_photometry_for_targets(
                    TARGETS, survey=SURVEY
                )
            )
            PHOT_FIELDS = [
                "magnitude",
                "filter",
                "error",
                "location",
                "timestamp",
                "source",
            ]

            # THEN the expcted results should be returned
            assert_instances_match(
                EXPECTED_RESULTS, actual_result_results, PHOT_FIELDS, "timestamp"
            )
            self.assertIsNone(actual_result_error)
            # AND the third party API should called correctly
            for i, call_args in enumerate(instance.query_detections.call_args_list):
                target = TARGETS[i]
                name = target.name
                alerce_name = str(name)[5:]
                self.assertEqual(call_args.args[0], alerce_name)
                self.assertEqual(call_args.kwargs["format"], "pandas")
                self.assertEqual(call_args.kwargs["survey"], "lsst")
            for i, call_args in enumerate(
                instance.query_forced_photometry.call_args_list
            ):
                target = TARGETS[i]
                name = target.name
                alerce_name = str(name)[5:]
                self.assertEqual(call_args.args[0], alerce_name)
                self.assertEqual(call_args.kwargs["format"], "pandas")
                self.assertEqual(call_args.kwargs["survey"], "lsst")

    def test_should_return_empty_list_on_no_results(
        self,
    ):

        SURVEY = "ztf"
        TARGETS = [
            GalacticTarget(
                name="ZTF21abasvhl", ra=209.84372587578667, dec=47.12126690610595
            ),
        ]

        EXPECTED_RESULTS = []

        with mock.patch(
            "custom_code.photometry.AlercePhotometryClient.Alerce"
        ) as mocked:
            # GIVEN mock implementation for Alerce query_detections
            def replacement_detections(*args, **kwargs):
                return pd.DataFrame([])

            # GIVEN mock implementation for Alerce query_forced_photometry
            def replacement_forced(*args, **kwargs):
                return pd.DataFrame([])

            instance = mocked.return_value
            instance.query_detections.side_effect = replacement_detections
            instance.query_forced_photometry.side_effect = replacement_forced

            alerce_photometry_client = AlercePhotometryClient()

            # WHEN the testee is called
            actual_result_results, actual_result_error = (
                alerce_photometry_client.fetch_photometry_for_targets(
                    TARGETS, survey=SURVEY
                )
            )

            # THEN the expcted results should be returned
            self.assertListEqual(actual_result_results, EXPECTED_RESULTS)
            self.assertIsNone(actual_result_error)
            # AND the third party API should called correctly
            for i, call_args in enumerate(instance.query_detections.call_args_list):
                target = TARGETS[i]
                name = target.name
                self.assertEqual(call_args.args[0], name)
                self.assertEqual(call_args.kwargs["format"], "pandas")
                self.assertEqual(call_args.kwargs["survey"], SURVEY)
            for i, call_args in enumerate(
                instance.query_forced_photometry.call_args_list
            ):
                target = TARGETS[i]
                name = target.name
                self.assertEqual(call_args.args[0], name)
                self.assertEqual(call_args.kwargs["format"], "pandas")
                self.assertEqual(call_args.kwargs["survey"], SURVEY)
