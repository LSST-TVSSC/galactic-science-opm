from math import log, log10

import pandas as pd
from alerce.core import Alerce
from astropy.time import Time, TimezoneInfo

from custom_code.photometry.photometry_types import PhotometryCandidate
from custom_code.photometry.PhotometryApiClient import (
    PhotometryApiClient,
)


class AlercePhotometryClient(PhotometryApiClient):
    def guess_survey(self, name):
        if "ztf" in name.lower():
            return "ztf"
        elif "lsst" in name.lower():
            return "lsst"
        return None

    def _fetch_photometry(self, target_name, survey):
        alerce = Alerce()
        detections_photometry = pd.DataFrame([])
        try:
            detections_photometry = alerce.query_detections(
                target_name, format="pandas", survey=survey
            )
            if detections_photometry.empty:
                print(f"Did not find photometry for target {target_name}")
        except Exception as e:
            print(f"Problem fetching photometry for target {target_name}")
            print(e)
        return detections_photometry

    def _fetch_forced_photometry(self, target_name, survey):
        alerce = Alerce()
        forced_photometry = pd.DataFrame([])
        try:
            forced_photometry = alerce.query_forced_photometry(
                target_name, format="pandas", survey=survey
            )
            if forced_photometry.empty:
                print(f"Did not find forced_photometry for target {target_name}")
        except Exception as e:
            print(f"Problem fetching forced photometry for target {target_name}")
            print(e)
        return forced_photometry

    def _process_photometry_ztf(self, target_name):
        possible_survey = "ztf"
        filter_definition = {1: "ZTF_g", 2: "ZTF_r", 3: "ZTF_i"}

        detections_photometry = self._fetch_photometry(target_name, possible_survey)
        forced_photometry = self._fetch_forced_photometry(target_name, possible_survey)

        # remove multiple detections
        detections_photometry = detections_photometry.drop_duplicates(subset="mjd")

        # iterate over detections and make candidates
        results = []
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
                    location=target_name,
                    source="ALERCE",
                )
                results.append(candidate)
            else:
                print(
                    f"photometry for target {target_name} does not satisfy conditions. Skipping"
                )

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
                    location=target_name,
                    source="ALERCE",
                )
                results.append(candidate)
            else:
                print(
                    f"forced photometry for target {target_name} does not satisfy conditions. Skipping"
                )
        return results, None

    def _process_photometry_lsst(self, target_name):
        possible_survey = "lsst"
        results = []
        # since this uses our internal name, we have to strip our prefix
        # for lsst targets
        broker_target_name = target_name[5:]

        detections_photometry = self._fetch_photometry(
            broker_target_name, possible_survey
        )
        forced_photometry = self._fetch_forced_photometry(
            broker_target_name, possible_survey
        )

        # remove multiple detections
        detections_photometry = detections_photometry.drop_duplicates(subset="mjd")

        # mkistner: @todo: This is currently the same as forced_photometry
        if (
            "scienceFlux" in detections_photometry.columns
            and "mjd" in detections_photometry.columns
        ):
            for i, row in detections_photometry.iterrows():
                jd = Time(row["mjd"], format="mjd", scale="utc")
                jd.to_datetime(timezone=TimezoneInfo())
                # does not match what we see on ALeRCE
                if row["scienceFlux"] <= 0.0:
                    continue
                if not pd.isna(-2.5 * log10(row["scienceFlux"]) + 31.4):
                    datum = {
                        "magnitude": -2.5 * log10(row["scienceFlux"]) + 31.4,
                        "filter": f"lsst_{row['band_name']}",
                        "error": 2.5
                        / log(10)
                        * (row["scienceFluxErr"] / row["scienceFlux"]),
                    }
                    timestamp = jd.to_datetime(timezone=TimezoneInfo())
                    candidate = PhotometryCandidate(
                        magnitude=datum["magnitude"],
                        filter=datum["filter"],
                        error=datum["error"],
                        timestamp=timestamp,
                        location=target_name,
                        source="ALERCE",
                    )
                    results.append(candidate)

        # ingest forced photometry
        if (
            "scienceFlux" in forced_photometry.columns
            and "mjd" in forced_photometry.columns
        ):
            for i, row in forced_photometry.iterrows():
                jd = Time(row["mjd"], format="mjd", scale="utc")
                jd.to_datetime(timezone=TimezoneInfo())
                # does not match what we see on ALeRCE
                if row["scienceFlux"] <= 0.0:
                    continue
                if not pd.isna(-2.5 * log10(row["scienceFlux"]) + 31.4):
                    datum = {
                        "magnitude": -2.5 * log10(row["scienceFlux"]) + 31.4,
                        "filter": f"lsst_forced_{row['band_name']}",
                        "error": 2.5
                        / log(10)
                        * (row["scienceFluxErr"] / row["scienceFlux"]),
                    }
                    timestamp = jd.to_datetime(timezone=TimezoneInfo())
                    candidate = PhotometryCandidate(
                        magnitude=datum["magnitude"],
                        filter=datum["filter"],
                        error=datum["error"],
                        timestamp=timestamp,
                        location=target_name,
                        source="ALERCE",
                    )
                    results.append(candidate)
        return results, None

    def fetch_photometry_for_targets(self, targets, survey):
        results = []
        for target in targets:
            original_target_name = target.name
            possible_survey = survey
            if survey is None:
                possible_survey = self.guess_survey(original_target_name)
            if possible_survey is None:
                print(
                    f"Could not determine survey for target {original_target_name}. Skipping"
                )
                continue

            if possible_survey == "ztf":
                ztf_results, _error = self._process_photometry_ztf(original_target_name)
                results += ztf_results
            elif possible_survey == "lsst":
                lsst_results, _error = self._process_photometry_lsst(
                    original_target_name
                )
                results += lsst_results

        return results, None
