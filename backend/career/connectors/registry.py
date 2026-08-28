"""Connector registry (section 17). Adding a platform = register here; the core
matching/application engine never changes."""
from .base import JobPlatformConnector, Capability
from .demo_connectors import (
    LinkedInConnector, NaukriConnector, IndeedConnector,
    GreenhouseConnector, LeverConnector, MockConnector,
)

_REGISTRY: dict[str, JobPlatformConnector] = {
    "linkedin": LinkedInConnector(),
    "naukri": NaukriConnector(),
    "indeed": IndeedConnector(),
    "greenhouse": GreenhouseConnector(),
    "lever": LeverConnector(),
    "mock": MockConnector(),
}


def get_connector(platform: str) -> JobPlatformConnector | None:
    return _REGISTRY.get(platform)


def all_connectors() -> list[JobPlatformConnector]:
    return [c for name, c in _REGISTRY.items() if name != "mock"]


def connector_info() -> list[dict]:
    out = []
    for name, c in _REGISTRY.items():
        out.append({
            "platform": name,
            "is_demo": c.is_demo,
            "capabilities": sorted([cap.value for cap in c.capabilities]),
            "supports_submission": c.supports(Capability.APPLICATION_SUBMISSION),
            "rate_limit": {
                "requests_per_minute": c.rate_limit.requests_per_minute,
                "requests_per_hour": c.rate_limit.requests_per_hour,
                "applications_per_day": c.rate_limit.applications_per_day,
            },
        })
    return out
