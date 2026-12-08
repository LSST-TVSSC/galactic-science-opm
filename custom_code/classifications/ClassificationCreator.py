from custom_code.target_models import (
    ClassificationGeneralized,
    ClassificationSource,
    GalacticTarget,
)
from custom_code.targets.target_types import TargetCandidate


class ClassificationCreator:
    def create_classifications_from_candidates(self, candidates: list[TargetCandidate]):
        sources, classifications_new, classifications_updated = [], [], []
        for candidate in candidates:
            target = GalacticTarget.objects.get(name=candidate["name"])
            classification = candidate["classification"]
            if classification is None:
                continue

            classification_source, created_source = (
                ClassificationSource.objects.get_or_create(
                    classification_origin=classification["classification_origin"],
                    classifier_name=classification["classifier_name"],
                    class_name=classification["class_name"],
                    classifier_version=classification["classifier_version"],
                )
            )
            try:
                classification = ClassificationGeneralized.objects.get(
                    target=target,
                    source=classification_source,
                    name=classification["class_name"],
                )
                classification.probability = classification["probability"]
                classification.save()
                created_classification = False
            except ClassificationGeneralized.DoesNotExist:
                classification = ClassificationGeneralized.objects.create(
                    target=target,
                    source=classification_source,
                    name=classification["class_name"],
                    probability=classification["probability"],
                )
                created_classification = True

            if created_source:
                sources.append(classification_source)
            if created_classification:
                classifications_new.append(classification)
            else:
                classifications_updated.append(classification)
        return sources, classifications_new, classifications_updated
