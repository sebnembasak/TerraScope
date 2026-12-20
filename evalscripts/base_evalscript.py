"""Base class for evalscripts implemented as Python classes."""


class BaseEvalScript:
    def get_script(self):
        """Return the evalscript source."""
        raise NotImplementedError("Invalid mode specified")
