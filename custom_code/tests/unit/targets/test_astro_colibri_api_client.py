import json
from datetime import datetime, timedelta, timezone
from unittest import mock

from django.test import TransactionTestCase

from custom_code.targets.astro_colibri_api_client import AstroColibriApiClient
from custom_code.tests.mocks.responses.alerce_api_client_results import EXPECTED_DATA


def make_requests_mock(url, data):
    """
    Utility for mocking requests calls.
    """

    def mock_for_url(*args, **kwargs):
        class MockResponse:
            def __init__(self, json_data, status_code):
                self.json_data = json_data
                self.status_code = status_code

            def json(self):
                return self.json_data

        if args[0] == url:
            return MockResponse(data, 200)
        else:
            print(f"Got unhandled request at URL: {args[0]}")

        return MockResponse(None, 404)

    return mock_for_url


class TestAstroColibriApiClient(TransactionTestCase):
    def test_should_convert_results_to_candidate_list_with_discoverer(self):
        START_DATE = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        SURVEY = "ztf"
        CLASS_NAME = "Microlensing"
        DAYS = 2
        API_TOKEN = "foo"

        # GIVEN an astrocolibri response that serves valid results
        with mock.patch(
            "custom_code.targets.astro_colibri_api_client.requests.post",
        ) as mocked:
            mocked.side_effect = make_requests_mock(
                "https://astro-colibri.science/latest_transients",
                {
                    "voevents": [
                        {
                            "discoverer_internal_name": e["name"],
                            "ra": e["ra"],
                            "dec": e["dec"],
                            "classification": "CV",
                            "broker": "some-broker",
                            "timestamp": 123456789.0,
                        }
                        for e in EXPECTED_DATA
                    ]
                },
            )

            astrocolibri_api_client = AstroColibriApiClient(api_token=API_TOKEN)
            # WHEN the testee is called
            actual_result_results, actual_result_error = (
                astrocolibri_api_client.fetch_potential_targets(
                    survey=SURVEY,
                    class_name=CLASS_NAME,
                    since_n_days=DAYS,
                    start_date=START_DATE,
                )
            )

            timestamp_as_classifier_version = datetime.now(timezone.utc).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            EXPECTED_DATA_WITH_CLASSIFICATION = [
                {
                    **c,
                    "classification": {
                        "class_name": "CV",
                        "classification_origin": "astroCOLIBRI",
                        "classifier_name": "some-broker",
                        "classifier_version": str(timestamp_as_classifier_version),
                        "probability": -1,
                    },
                }
                for c in EXPECTED_DATA
            ]
            # THEN the results should match the expected results
            self.assertListEqual(
                actual_result_results, EXPECTED_DATA_WITH_CLASSIFICATION
            )
            self.assertEqual(actual_result_error, None)
            # AND the third party API should be called correctly
            for i, call_args in enumerate(mocked.call_args_list):
                self.assertEqual(
                    call_args.args[0], "https://astro-colibri.science/latest_transients"
                )
                self.assertDictEqual(
                    json.loads(call_args.kwargs["data"]),
                    {
                        "uid": API_TOKEN,
                        "filter": {
                            "type": "FieldSpecification",
                            "field": "observatory",
                            "value": "",
                            "operation": "!=",
                            "typeField": "string",
                        },
                        "time_range": {
                            "max": START_DATE.isoformat(),
                            "min": (START_DATE - timedelta(days=DAYS)).isoformat(),
                        },
                    },
                )

    def test_should_convert_results_to_candidate_list_with_discoverer_no_classification(
        self,
    ):
        START_DATE = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        SURVEY = "ztf"
        CLASS_NAME = "Microlensing"
        DAYS = 2
        API_TOKEN = "foo"

        # GIVEN an astrocolibri response that serves valid results
        with mock.patch(
            "custom_code.targets.astro_colibri_api_client.requests.post",
        ) as mocked:
            mocked.side_effect = make_requests_mock(
                "https://astro-colibri.science/latest_transients",
                {
                    "voevents": [
                        {
                            "discoverer_internal_name": e["name"],
                            "ra": e["ra"],
                            "dec": e["dec"],
                            "classification": "",
                            "broker": "some-broker",
                            "timestamp": 123456789.0,
                        }
                        for e in EXPECTED_DATA
                    ]
                },
            )

            astrocolibri_api_client = AstroColibriApiClient(api_token=API_TOKEN)
            # WHEN the testee is called
            actual_result_results, actual_result_error = (
                astrocolibri_api_client.fetch_potential_targets(
                    survey=SURVEY,
                    class_name=CLASS_NAME,
                    since_n_days=DAYS,
                    start_date=START_DATE,
                )
            )

            EXPECTED_DATA_WITH_CLASSIFICATION = [
                {
                    **c,
                    "classification": None,
                }
                for c in EXPECTED_DATA
            ]
            # THEN the results should match the expected results
            self.assertListEqual(
                actual_result_results, EXPECTED_DATA_WITH_CLASSIFICATION
            )
            self.assertEqual(actual_result_error, None)
            # AND the third party API should be called correctly
            for i, call_args in enumerate(mocked.call_args_list):
                self.assertEqual(
                    call_args.args[0], "https://astro-colibri.science/latest_transients"
                )
                self.assertDictEqual(
                    json.loads(call_args.kwargs["data"]),
                    {
                        "uid": API_TOKEN,
                        "filter": {
                            "type": "FieldSpecification",
                            "field": "observatory",
                            "value": "",
                            "operation": "!=",
                            "typeField": "string",
                        },
                        "time_range": {
                            "max": START_DATE.isoformat(),
                            "min": (START_DATE - timedelta(days=DAYS)).isoformat(),
                        },
                    },
                )

    def test_should_return_error_on_error(self):
        START_DATE = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        SURVEY = "ztf"
        CLASS_NAME = "Microlensing"
        DAYS = 2
        API_TOKEN = "foo"

        # GIVEN an astrocolibri request that raises an exception
        with mock.patch(
            "custom_code.targets.astro_colibri_api_client.requests.post",
        ) as mocked:

            class SomeException(Exception): ...

            def raising_mock(*args, **kwargs):
                raise SomeException("This failed")

            mocked.side_effect = raising_mock
            astrocolibri_api_client = AstroColibriApiClient(api_token=API_TOKEN)
            # WHEN the testee is called
            actual_result = astrocolibri_api_client.fetch_potential_targets(
                survey=SURVEY,
                class_name=CLASS_NAME,
                since_n_days=DAYS,
                start_date=START_DATE,
            )
            # THEN the results should match the expected results
            data, error = actual_result
            self.assertEqual(data, [])
            self.assertEqual(error.__class__.__name__, "SomeException")
            # AND the third party API should be called correctly
            for i, call_args in enumerate(mocked.call_args_list):
                self.assertEqual(
                    call_args.args[0], "https://astro-colibri.science/latest_transients"
                )
                self.assertDictEqual(
                    json.loads(call_args.kwargs["data"]),
                    {
                        "uid": API_TOKEN,
                        "filter": {
                            "type": "FieldSpecification",
                            "field": "observatory",
                            "value": "",
                            "operation": "!=",
                            "typeField": "string",
                        },
                        "time_range": {
                            "max": START_DATE.isoformat(),
                            "min": (START_DATE - timedelta(days=DAYS)).isoformat(),
                        },
                    },
                )

    def test_should_convert_results_to_candidate_list_without_discoverer(self):
        START_DATE = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        SURVEY = "ztf"
        CLASS_NAME = "Microlensing"
        DAYS = 2
        API_TOKEN = "foo"

        # GIVEN an astrocolibri response that serves valid results but with no
        # value for discoverer_internal_name
        with mock.patch(
            "custom_code.targets.astro_colibri_api_client.requests.post",
        ) as mocked:
            mocked.side_effect = make_requests_mock(
                "https://astro-colibri.science/latest_transients",
                {
                    "voevents": [
                        {
                            "discoverer_internal_name": "",
                            "identifier": e["name"],
                            "ra": e["ra"],
                            "dec": e["dec"],
                            "classification": "CV",
                            "broker": "some-broker",
                            "timestamp": 123456789.0,
                        }
                        for e in EXPECTED_DATA
                    ]
                },
            )

            astrocolibri_api_client = AstroColibriApiClient(api_token=API_TOKEN)
            # WHEN the testee is called
            actual_result = astrocolibri_api_client.fetch_potential_targets(
                survey=SURVEY,
                class_name=CLASS_NAME,
                since_n_days=DAYS,
                start_date=START_DATE,
            )
            # THEN the results should match the expected results
            timestamp_as_classifier_version = datetime.now(timezone.utc).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            EXPECTED_DATA_WITH_CLASSIFICATION = [
                {
                    **c,
                    "classification": {
                        "class_name": "CV",
                        "classification_origin": "astroCOLIBRI",
                        "classifier_name": "some-broker",
                        "classifier_version": str(timestamp_as_classifier_version),
                        "probability": -1,
                    },
                }
                for c in EXPECTED_DATA
            ]
            self.assertEqual(actual_result, (EXPECTED_DATA_WITH_CLASSIFICATION, None))
            # AND the third party API should be called correctly
            for i, call_args in enumerate(mocked.call_args_list):
                self.assertEqual(
                    call_args.args[0], "https://astro-colibri.science/latest_transients"
                )
                self.assertDictEqual(
                    json.loads(call_args.kwargs["data"]),
                    {
                        "uid": API_TOKEN,
                        "filter": {
                            "type": "FieldSpecification",
                            "field": "observatory",
                            "value": "",
                            "operation": "!=",
                            "typeField": "string",
                        },
                        "time_range": {
                            "max": START_DATE.isoformat(),
                            "min": (START_DATE - timedelta(days=DAYS)).isoformat(),
                        },
                    },
                )

    def test_should_convert_results_to_candidate_list_with_lsst(self):
        START_DATE = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        SURVEY = "ztf"
        CLASS_NAME = "Microlensing"
        DAYS = 2
        API_TOKEN = "foo"

        # GIVEN an astrocolibri response that serves valid results but
        # with astrocolibri's naming for lsst targets

        with mock.patch(
            "custom_code.targets.astro_colibri_api_client.requests.post",
        ) as mocked:
            mocked.side_effect = make_requests_mock(
                "https://astro-colibri.science/latest_transients",
                {
                    "voevents": [
                        {
                            "discoverer_internal_name": f"LSST-AP-DO-{(e['name']).replace('ZTF', '')}",
                            "ra": e["ra"],
                            "dec": e["dec"],
                            "classification": "CV",
                            "broker": "some-broker",
                            "timestamp": 123456789.0,
                        }
                        for e in EXPECTED_DATA
                    ]
                },
            )

            astrocolibri_api_client = AstroColibriApiClient(api_token=API_TOKEN)
            # WHEN the testee is called
            actual_result = astrocolibri_api_client.fetch_potential_targets(
                survey=SURVEY,
                class_name=CLASS_NAME,
                since_n_days=DAYS,
                start_date=START_DATE,
            )
            # THEN the results should match the expected results
            timestamp_as_classifier_version = datetime.now(timezone.utc).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            EXPECTED_DATA_WITH_CLASSIFICATION_LSST = [
                {
                    **c,
                    "name": f"LSST_{(c['name']).replace('ZTF', '')}",
                    "survey": "lsst",
                    "classification": {
                        "class_name": "CV",
                        "classification_origin": "astroCOLIBRI",
                        "classifier_name": "some-broker",
                        "classifier_version": str(timestamp_as_classifier_version),
                        "probability": -1,
                    },
                }
                for c in EXPECTED_DATA
            ]
            self.assertEqual(
                actual_result, (EXPECTED_DATA_WITH_CLASSIFICATION_LSST, None)
            )
            # AND the third party API should be called correctly
            for i, call_args in enumerate(mocked.call_args_list):
                self.assertEqual(
                    call_args.args[0], "https://astro-colibri.science/latest_transients"
                )
                self.assertDictEqual(
                    json.loads(call_args.kwargs["data"]),
                    {
                        "uid": API_TOKEN,
                        "filter": {
                            "type": "FieldSpecification",
                            "field": "observatory",
                            "value": "",
                            "operation": "!=",
                            "typeField": "string",
                        },
                        "time_range": {
                            "max": START_DATE.isoformat(),
                            "min": (START_DATE - timedelta(days=DAYS)).isoformat(),
                        },
                    },
                )

    def test_should_return_empty_list_if_no_results(self):
        START_DATE = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        SURVEY = "ztf"
        CLASS_NAME = "Microlensing"
        DAYS = 2
        API_TOKEN = "foo"

        # GIVEN an astrocolibri response that serves an empty response
        with mock.patch(
            "custom_code.targets.astro_colibri_api_client.requests.post",
        ) as mocked:
            mocked.side_effect = make_requests_mock(
                "https://astro-colibri.science/latest_transients",
                {"voevents": []},
            )

            astrocolibri_api_client = AstroColibriApiClient(api_token=API_TOKEN)
            # WHEN the testee is called
            actual_result = astrocolibri_api_client.fetch_potential_targets(
                survey=SURVEY,
                class_name=CLASS_NAME,
                since_n_days=DAYS,
                start_date=START_DATE,
            )
            # THEN the results should match the expected results
            self.assertEqual(actual_result, ([], None))
            # AND the third party API should be called correctly
            for i, call_args in enumerate(mocked.call_args_list):
                self.assertEqual(
                    call_args.args[0], "https://astro-colibri.science/latest_transients"
                )
                self.assertDictEqual(
                    json.loads(call_args.kwargs["data"]),
                    {
                        "uid": API_TOKEN,
                        "filter": {
                            "type": "FieldSpecification",
                            "field": "observatory",
                            "value": "",
                            "operation": "!=",
                            "typeField": "string",
                        },
                        "time_range": {
                            "max": START_DATE.isoformat(),
                            "min": (START_DATE - timedelta(days=DAYS)).isoformat(),
                        },
                    },
                )

    def test_should_use_current_date_if_nothing_provided(self):
        START_DATE = None
        SURVEY = "ztf"
        CLASS_NAME = "Microlensing"
        DAYS = 2
        API_TOKEN = "foo"

        # GIVEN an astrocolibri response that serves valid results
        with mock.patch(
            "custom_code.targets.astro_colibri_api_client.requests.post",
        ) as mocked:
            mocked.side_effect = make_requests_mock(
                "https://astro-colibri.science/latest_transients",
                {"voevents": []},
            )

            astrocolibri_api_client = AstroColibriApiClient(api_token=API_TOKEN)
            # WHEN the testee is called WITH no value for START_DATE
            actual_result = astrocolibri_api_client.fetch_potential_targets(
                survey=SURVEY,
                class_name=CLASS_NAME,
                since_n_days=DAYS,
                start_date=START_DATE,
            )
            # THEN the results should match the expected results
            self.assertEqual(actual_result, ([], None))
            # AND the third party API should be called correctly
            now = datetime.now(timezone.utc).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            for i, call_args in enumerate(mocked.call_args_list):
                self.assertEqual(
                    call_args.args[0], "https://astro-colibri.science/latest_transients"
                )
                self.assertDictEqual(
                    json.loads(call_args.kwargs["data"]),
                    {
                        "uid": API_TOKEN,
                        "filter": {
                            "type": "FieldSpecification",
                            "field": "observatory",
                            "value": "",
                            "operation": "!=",
                            "typeField": "string",
                        },
                        "time_range": {
                            "max": now.isoformat(),
                            "min": (now - timedelta(days=DAYS)).isoformat(),
                        },
                    },
                )
