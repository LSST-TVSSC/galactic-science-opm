from django.conf import settings
from django.core.management.base import BaseCommand

from custom_code.catalogs.GladePlusApiClient import GladeClientApi
from custom_code.observations.HealpyExpectedVisitsClient import (
    HealpyExpectedVisitsClient,
)
from custom_code.photometry.AlercePhotometryClient import AlercePhotometryClient
from custom_code.photometry.PhotometryCreator import PhotometryCreator
from custom_code.targets.astro_colibri_api_client import AstroColibriApiClient
from custom_code.targets.AstroColibriPipeline import AstroColibriPipeline
from custom_code.targets.TargetCreator import TargetCreator
from custom_code.variability.VizierVariabilityFlagsClient import (
    VizierVariabilityFlagsClient,
)


class Command(BaseCommand):
    help = "Ingest targets via AstroCOLIBRI"

    def add_arguments(self, parser):
        parser.add_argument("days", help="days firstmjd before now")

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("Starting AstroColibri pipeline"))

        since_n_days = int(str(options["days"]))

        def logger(style, message):
            if style == "success":
                self.stdout.write(self.style.SUCCESS(message))
            elif style == "error":
                self.stdout.write(self.style.ERROR(message))
            else:
                self.stdout.write(self.style.ERROR(message))

        astro_colibri_api_token = settings.ASTROCOLIBRI_SECRET
        pipeline = AstroColibriPipeline(
            target_api_client=AstroColibriApiClient(astro_colibri_api_token),
            target_creator=TargetCreator(),
            glade_api_client=GladeClientApi(),
            visits_checker=HealpyExpectedVisitsClient(),
            variability_checker=VizierVariabilityFlagsClient(),
            photometry_fetcher=AlercePhotometryClient(),
            photometry_creator=PhotometryCreator(),
            logger=logger,
        )

        pipeline.run(
            class_names=(None,),
            survey=None,
            start_date=None,
            since_n_days=since_n_days,
        )

        self.stdout.write(self.style.SUCCESS("AstroColibri pipeline done."))
