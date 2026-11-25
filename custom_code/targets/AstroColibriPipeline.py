class AstroColibriPipeline:
    def __init__(
        self,
        target_api_client,
        target_creator,
        glade_api_client,
        visits_checker,
        variability_checker,
        photometry_fetcher,
        photometry_creator,
        logger,
    ):
        self.target_api_client = target_api_client
        self.target_creator = target_creator
        self.glade_api_client = glade_api_client
        self.visits_api_client = visits_checker
        self.variability_api_client = variability_checker
        self.photometry_api_client = photometry_fetcher
        self.photometry_creator = photometry_creator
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

        # get target candidates for all classes (currently probably Microlensing and CV/Nova)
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

        # create targets from candidates
        all_targets, new_targets = self.target_creator.create_targets_from_candidates(
            target_candidates
        )
        self.logger("success", f"{len(new_targets)} targets created.")

        if new_targets:
            # make new targets public
            self.logger("success", "Changing targets to public...")
            self.target_creator.make_targets_public(new_targets)
            self.logger("success", "Targets are now public.")

            # fetch and update glade info
            self.logger("success", "Fetching glade info...")
            glade_info = self.glade_api_client.check_glade_plus_for_targets(new_targets)

            if glade_info is None:
                self.logger("error", "No glade info to process.")
            else:
                self.target_creator.update_known_extragalactic(new_targets, glade_info)
                self.logger("success", "Targets received glade info.")

            # fetch and update expected visits for new targets
            visits_info = self.visits_api_client.get_expected_visits_for_targets(
                new_targets
            )
            self.logger("success", "Fetching expected visits info...")
            self.target_creator.update_expected_visits(new_targets, visits_info)
            self.logger("success", "Targets received expected visits info.")

            # fetch and update known_variability
            self.logger("success", "Fetching variability flags...")
            variability_info = (
                self.variability_api_client.get_variability_info_for_targets(
                    new_targets
                )
            )
            if variability_info is None:
                self.logger("error", "No variability info to process.")
            else:
                self.target_creator.update_known_variability(
                    new_targets, variability_info
                )
                self.logger("success", "Targets received variability info.")

        targets_needing_photometry = new_targets

        # @todo: add flag again
        if True:
            targets_needing_photometry = all_targets

        # fetch photometry for relevant targets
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
