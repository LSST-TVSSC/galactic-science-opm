class AstroColibriPipeline:
    def __init__(
        self,
        target_api_client,
        target_creator,
        visits_checker,
        photometry_fetcher,
        photometry_creator,
        classification_creator,
        logger,
    ):
        self.target_api_client = target_api_client
        self.target_creator = target_creator
        self.visits_api_client = visits_checker
        self.photometry_api_client = photometry_fetcher
        self.photometry_creator = photometry_creator
        self.classification_creator = classification_creator
        self.logger = logger

    def run(
        self,
        class_names,
        since_n_days,
        start_date,
        survey,
    ):

        START_DATE = start_date
        SURVEY = survey
        CLASS_NAMES = class_names
        DAYS = since_n_days

        target_candidates = []
        for class_name in CLASS_NAMES:
            target_candidates_for_class, error = (
                self.target_api_client.fetch_potential_targets(
                    survey=SURVEY,
                    class_name=class_name,
                    since_n_days=DAYS,
                    start_date=START_DATE,
                )
            )
            if error is not None:
                self.logger(
                    "error",
                    f"Encountered error fetching targets for class {class_name}",
                )
                self.logger("error", str(error))
            else:
                target_candidates += target_candidates_for_class
        self.logger("success", f"Found {len(target_candidates)} potential targets.")

        _all_targets, new_targets = self.target_creator.create_targets_from_candidates(
            target_candidates
        )
        self.logger("success", f"{len(new_targets)} targets created.")

        if new_targets:
            self.logger("success", "Changing targets to public...")
            self.target_creator.make_targets_public(new_targets)
            self.logger("success", "Targets are now public.")

            visits_info = self.visits_api_client.get_expected_visits_for_targets(
                new_targets
            )
            self.logger("success", "Fetching expected visits info...")
            self.target_creator.update_expected_visits(new_targets, visits_info)
            self.logger("success", "Targets received expected visits info.")

            self.logger("success", "Adding classifications...")
            new_candidates = [
                c
                for c in target_candidates
                if c["name"] in [nt.name for nt in new_targets]
            ]
            sources, new_classifications, updated_classifications = (
                self.classification_creator.create_classifications_from_candidates(
                    new_candidates
                )
            )
            self.logger(
                "success",
                f"Added {len(sources)} sources, created {len(new_classifications)} classifications, "
                + f"updated {len(updated_classifications)} classifications.",
            )

        targets_needing_photometry = new_targets

        if targets_needing_photometry:
            self.logger("success", "Fetching photometry...")
            photometry_data, error = (
                self.photometry_api_client.fetch_photometry_for_targets(
                    targets_needing_photometry, survey=SURVEY
                )
            )
            if error is not None:
                self.logger(
                    "error",
                    "Encountered problem while fetching photometry",
                )
                self.logger("error", error)
            else:
                self.logger(
                    "success",
                    f"Photometry fetched for {len(targets_needing_photometry)} targets. ",
                )

            # create photometry
            if photometry_data:
                self.logger("success", "Creating photometry...")
                errors, _ = self.photometry_creator.create_photometry_for_targets(
                    photometry_data
                )
                for error in errors:
                    self.logger("error", str(error))
                self.logger("success", "Photometry for targets created")
