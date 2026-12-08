from django.db import DatabaseError, transaction

from custom_code.target_models import (
    ClassificationGeneralized,
    ClassificationSource,
    GalacticTarget,
)
from custom_code.targets.target_types import ClassificationInformation, TargetCandidate


class ClassificationCreator:
    def create_classifications_for_targets(
        self, targets: list[GalacticTarget], candidates: list[TargetCandidate]
    ):

        sources, classifications_new, classifications_updated = [], [], []
        target = None
        try:
            with transaction.atomic():
                for target in targets:
                    classification_information = next(
                        (
                            c["classification"]
                            for c in candidates
                            if c["name"] == target.name
                        ),
                        None,
                    )
                    if classification_information is None:
                        continue
                    (
                        classification_source,
                        created_source,
                        classification,
                        created_classification,
                    ) = self.create_classification_for_target(
                        target, classification_information
                    )

                    if created_source:
                        sources.append(classification_source)
                    if created_classification:
                        classifications_new.append(classification)
                    else:
                        classifications_updated.append(classification)
        except DatabaseError as e:
            print(
                f"There was an error creating the classifications for target {target}"
            )
            print(e)

        return sources, classifications_new, classifications_updated

    def create_classification_for_target(
        self, target, classification_information: ClassificationInformation
    ):
        classification_source, created_source = (
            ClassificationSource.objects.get_or_create(
                classification_origin=classification_information[
                    "classification_origin"
                ],
                classifier_name=classification_information["classifier_name"],
                class_name=classification_information["class_name"],
                classifier_version=classification_information["classifier_version"],
            )
        )
        try:
            classification = ClassificationGeneralized.objects.get(
                target=target,
                source=classification_source,
                name=classification_information["class_name"],
            )
            classification.probability = classification_information["probability"]
            classification.save()
            created_classification = False
        except ClassificationGeneralized.DoesNotExist:
            classification = ClassificationGeneralized.objects.create(
                target=target,
                source=classification_source,
                name=classification_information["class_name"],
                probability=classification_information["probability"],
            )
            created_classification = True
        return (
            classification_source,
            created_source,
            classification,
            created_classification,
        )

    def create_classifications_from_candidates(self, candidates: list[TargetCandidate]):
        sources, classifications_new, classifications_updated = [], [], []
        for candidate in candidates:
            target = GalacticTarget.objects.get(name=candidate["name"])
            classification_info = candidate["classification"]
            if classification_info is None:
                continue

            (
                classification_source,
                created_source,
                classification,
                created_classification,
            ) = self.create_classification_for_target(target, classification_info)

            if created_source:
                sources.append(classification_source)
            if created_classification:
                classifications_new.append(classification)
            else:
                classifications_updated.append(classification)
        return sources, classifications_new, classifications_updated
