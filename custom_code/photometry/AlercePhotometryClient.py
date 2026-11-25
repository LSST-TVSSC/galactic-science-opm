import pandas as pd
from alerce.core import Alerce
from astropy.time import Time, TimezoneInfo

from custom_code.photometry.PhotometryApiClient import (
    PhotometryApiClient,
    PhotometryCandidate,
)


class AlercePhotometryClient(PhotometryApiClient):
    def guess_survey(self, name):
        if "ztf" in name.lower():
            return "ztf"
        return None

    def fetch_photometry_for_targets(self, targets, survey):
        results = []
        alerce = Alerce()
        filter_definition = {1: "ZTF_g", 2: "ZTF_r", 3: "ZTF_i"}
        for target in targets:
            ALERCE_name = target.name
            possible_survey = survey
            if survey is None:
                possible_survey = self.guess_survey(ALERCE_name)

            if possible_survey is None:
                print(f"Could not determine survey for target {ALERCE_name}. Skipping")
                continue

            try:
                detections_photometry = alerce.query_detections(
                    ALERCE_name, format="pandas", survey=survey
                )
            except Exception as e:
                return [], str(e)

            # remove multiple detections
            detections_photometry = detections_photometry.drop_duplicates(subset="mjd")
            try:
                forced_photometry = alerce.query_forced_photometry(
                    ALERCE_name, format="pandas", survey=survey
                )
            except Exception as e:
                return [], str(e)

            # iterate over detections and make candidates
            for i, row in detections_photometry.iterrows():
                jd = Time(row["mjd"], format="mjd", scale="utc")
                jd.to_datetime(timezone=TimezoneInfo())
                timestamp = jd.to_datetime(timezone=TimezoneInfo())
                if (
                    "magpsf_corr" in detections_photometry.columns
                    and not pd.isna(row["magpsf_corr"])
                    and row["magpsf_corr"] < 100.0
                ):
                    candidate = PhotometryCandidate(
                        magnitude=row["magpsf_corr"],
                        filter=filter_definition[row["fid"]],
                        error=row["sigmapsf_corr_ext"],
                        timestamp=timestamp,
                        location=target.name,
                        source="ALERCE",
                    )
                    results.append(candidate)

            # iterate over forced and make candidates
            for i, row in forced_photometry.iterrows():
                jd = Time(row["mjd"], format="mjd", scale="utc")
                jd.to_datetime(timezone=TimezoneInfo())
                timestamp = jd.to_datetime(timezone=TimezoneInfo())
                if not pd.isna(row["mag_corr"]) and row["mag_corr"] < 100.0:
                    candidate = PhotometryCandidate(
                        magnitude=row["mag_corr"],
                        filter=filter_definition[row["fid"]],
                        error=row["e_mag_corr_ext"],
                        timestamp=timestamp,
                        location=target.name,
                        source="ALERCE",
                    )
                    results.append(candidate)

        return results, None
