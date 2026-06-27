"""UI settings adapter."""

from backend.contracts.settings import UiSettingModel


class SettingsUiAdapter:
    def get_defaults(self) -> UiSettingModel:
        return UiSettingModel()
