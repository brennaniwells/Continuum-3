"""Validated configuration for the untrained Continuum-1 scaffold."""
from dataclasses import asdict, dataclass

@dataclass(frozen=True)
class Continuum1Config:
    hidden_size: int
    state_size: int
    recurrence_steps: int = 2
    schema_version: int = 1
    architecture: str = "continuum1_recurrent_residual"
    initialization: str = "zero_output_projection"
    base_weights: str = "frozen"
    preserve_multimodal: bool = True
    training_status: str = "not_trained"

    def __post_init__(self):
        for key in ("hidden_size", "state_size"):
            value = getattr(self, key)
            if type(value) is not int or not 1 <= value <= 65536:
                raise ValueError(f"{key} must be between 1 and 65536")
        if type(self.recurrence_steps) is not int or not 1 <= self.recurrence_steps <= 8:
            raise ValueError("recurrence_steps must be between 1 and 8")
        if self.initialization != "zero_output_projection" or self.base_weights != "frozen":
            raise ValueError("Architecture-first builds require zero output initialization and frozen base weights")

    def to_dict(self):
        return asdict(self)
