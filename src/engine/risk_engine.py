
from dataclasses import dataclass

from src.models.schemas import Violation


@dataclass(frozen=True)
class RiskAssessment:
    score: int
    level: str


class RiskEngine:
    """
    Converts policy violations into a bounded risk score
    and a severity-aware risk classification.
    """

    DEFAULT_THRESHOLDS = {
        "medium": 20,
        "high": 40,
        "critical": 70,
    }

    SEVERITY_RANK = {
        "low": 0,
        "medium": 1,
        "high": 2,
        "critical": 3,
    }

    def __init__(
        self,
        severity_weights: dict[str, int] | None = None,
        thresholds: dict[str, int] | None = None,
    ):
        self.severity_weights = severity_weights or {
            "low": 5,
            "medium": 10,
            "high": 25,
            "critical": 40,
        }

        self.thresholds = (
            thresholds.copy()
            if thresholds is not None
            else self.DEFAULT_THRESHOLDS.copy()
        )

        required_severities = {
            "low", "medium", "high", "critical"
        }

        if not required_severities.issubset(
            self.severity_weights
        ):
            raise ValueError("Missing severity weights.")

        if any(
            not isinstance(weight, int)
            or isinstance(weight, bool)
            or weight < 0
            for weight in self.severity_weights.values()
        ):
            raise ValueError(
                "Severity weights must be non-negative integers."
            )

        required_thresholds = {
            "medium", "high", "critical"
        }

        if not required_thresholds.issubset(self.thresholds):
            raise ValueError("Missing risk thresholds.")

        if any(
            not isinstance(value, int)
            or isinstance(value, bool)
            or value < 0
            or value > 100
            for value in self.thresholds.values()
        ):
            raise ValueError(
                "Risk thresholds must be integers between 0 and 100."
            )

        if not (
            self.thresholds["medium"]
            <= self.thresholds["high"]
            <= self.thresholds["critical"]
        ):
            raise ValueError(
                "Thresholds must be ordered: medium <= high <= critical."
            )

    def assess(
        self,
        violations: list[Violation],
    ) -> RiskAssessment:
        """
        Calculate a score from 0 to 100 and determine
        the final risk level using both score and severity.
        """

        # 1. Calculate bounded aggregate risk score.
        score = min(
            100,
            sum(
                self.severity_weights[violation.severity]
                for violation in violations
            ),
        )

        # 2. Determine score-based risk classification.
        if score >= self.thresholds["critical"]:
            level = "critical"

        elif score >= self.thresholds["high"]:
            level = "high"

        elif score >= self.thresholds["medium"]:
            level = "medium"

        else:
            level = "low"

        # 3. Apply severity floor.
        # A high or critical violation must never be downgraded
        # because of a low aggregate score.
        highest_severity = max(
            (
                violation.severity
                for violation in violations
            ),
            key=lambda severity: self.SEVERITY_RANK[severity],
            default="low",
        )

        if (
            self.SEVERITY_RANK[highest_severity]
            > self.SEVERITY_RANK[level]
        ):
            level = highest_severity

        return RiskAssessment(
            score=score,
            level=level,
        )
