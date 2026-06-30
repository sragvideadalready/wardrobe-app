"""
Manual service/repository wiring.

Per architecture Section 4: "manual service/repository wiring" — no
framework, no auto-discovery, just plain Python construction in dependency
order (Repositories before Services, per the layered architecture in
Section 3).

Milestone 1 scope: this container is intentionally empty. No repositories
or services exist yet — those begin at Milestone 5 (ClothingRepository).
This file exists now purely so the folder structure is final and later
milestones only ever add to it, never restructure it.
"""

from __future__ import annotations


class DIContainer:
    """
    Holds singleton instances of repositories and services, constructed
    once and wired together manually.

    Populated incrementally as later milestones introduce each
    repository/service. Nothing to wire yet at Milestone 1.
    """

    def __init__(self) -> None:
        pass
