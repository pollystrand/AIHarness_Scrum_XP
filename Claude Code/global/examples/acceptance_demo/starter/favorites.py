"""Isolated exercise; no DB, network or external state."""

class Favorites:
    """Implement the requested user-scoped favorites behavior."""
    def __init__(self):
        pass

    def add(self, user_id, job_id):
        raise NotImplementedError

    def remove(self, user_id, job_id):
        raise NotImplementedError

    def list_for(self, user_id):
        raise NotImplementedError
