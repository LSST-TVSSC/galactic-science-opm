import json
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

import requests

from custom_code.targets.target_types import ClassificationInformation, TargetCandidate
from custom_code.targets.TargetApiClient import TargetApiClient


class AstroColibriApiClient(TargetApiClient):
    def __init__(self, api_token):
        self.api_token = api_token

    def fetch_potential_targets(
        self, class_name: str, survey: str, start_date: Any, since_n_days: int
    ) -> tuple[Sequence[TargetCandidate], Exception | None]:

        error = None
        uid = self.api_token

        url = "https://astro-colibri.science/latest_transients"
        headers = {"Content-Type": "application/json"}

        date_max = start_date

        if start_date is None:
            date_max = datetime.now(timezone.utc).replace(
                hour=0, minute=0, second=0, microsecond=0
            )

        # mkistner: There is no version of the classifier used here, so
        # we use the timestamp of the day of the fetch
        timestamp_as_classifier_version = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        date_min = date_max - timedelta(days=since_n_days)
        date_min = date_min.isoformat()
        date_max = date_max.isoformat()

        filters = {
            "type": "FieldSpecification",
            "field": "observatory",
            "value": "",
            "operation": "!=",
            "typeField": "string",
        }

        body = {
            "uid": uid,
            "filter": filters,
            "time_range": {
                "max": date_max,
                "min": date_min,
            },
        }

        try:
            response = requests.post(url, headers=headers, data=json.dumps(body))
            as_json = response.json()

            results: list[TargetCandidate] = []
            for event in as_json["voevents"]:
                name = event["discoverer_internal_name"]
                possible_survey = None

                if name == "":
                    name = event["identifier"]

                if "ztf" in name.lower():
                    possible_survey = "ztf"
                elif "lsst" in name.lower():
                    possible_survey = "lsst"
                    # lsst targets have names like this: LSST-AP-DO-171141185815445541
                    _, _, _, id = name.strip().split("-")
                    name = f"LSST_{id}"

                classification = None
                if event["classification"] != "":
                    classification: ClassificationInformation = {
                        "class_name": event["classification"],
                        "classification_origin": "astroCOLIBRI",
                        "classifier_name": event["broker"],
                        "classifier_version": str(timestamp_as_classifier_version),
                        "probability": -1,
                    }

                results.append(
                    {
                        "name": name,
                        "ra": event["ra"],
                        "dec": event["dec"],
                        "known_aliases": [],
                        "lightcurve": [],
                        "survey": possible_survey,
                        "classification": classification,
                    }
                )
        except Exception as e:
            error = e
            return [], error

        return results, error
