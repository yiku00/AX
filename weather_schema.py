from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator


class InterpretRequest(BaseModel):
    message: Annotated[str, StringConstraints(
        strip_whitespace=True, min_length=1, max_length=200)]


class WeatherResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["set_weather", "unsupported"]
    weather: Literal["clear", "rain", "snow"] | None
    intensity: Literal["light", "normal", "heavy"] | None

    @model_validator(mode="after")
    def check_fields(self):
        if self.action == "unsupported":
            valid = self.weather is None and self.intensity is None
        elif self.weather == "clear":
            valid = self.intensity is None
        else:
            valid = self.weather is not None and self.intensity is not None
        if not valid:
            raise ValueError("날씨 필드 조합 오류")
        return self
