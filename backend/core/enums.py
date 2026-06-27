"""Shared enums used across module boundaries."""

from enum import StrEnum


class AppMode(StrEnum):
    BACKTEST = "BACKTEST"
    PAPER = "PAPER"
    DRY_RUN = "DRY_RUN"
    REAL = "REAL"


class ModuleStatus(StrEnum):
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
    LOCKED = "LOCKED"
    DISABLED = "DISABLED"
    READY = "READY"
    DEGRADED = "DEGRADED"
    ERROR = "ERROR"


class TradeSide(StrEnum):
    CE = "CE"
    PE = "PE"
    NONE = "NONE"


class TradePermission(StrEnum):
    WAIT = "WAIT"
    WATCH_CE = "WATCH_CE"
    WATCH_PE = "WATCH_PE"
    READY_CE = "READY_CE"
    READY_PE = "READY_PE"
    NO_TRADE = "NO_TRADE"


class Readiness(StrEnum):
    NOT_READY = "NOT_READY"
    WATCH = "WATCH"
    READY = "READY"


class Urgency(StrEnum):
    WAIT = "WAIT"
    PATIENT = "PATIENT"
    NORMAL = "NORMAL"
    FAST = "FAST"
    IMMEDIATE = "IMMEDIATE"


class DataQualityStatus(StrEnum):
    GOOD = "GOOD"
    USABLE_WITH_CAUTION = "USABLE_WITH_CAUTION"
    WEAK = "WEAK"
    UNSAFE = "UNSAFE"
    UNAVAILABLE = "UNAVAILABLE"


class SafetyLevel(StrEnum):
    INFO = "INFO"
    SUCCESS = "SUCCESS"
    WARNING = "WARNING"
    DANGER = "DANGER"
    CRITICAL = "CRITICAL"


class DangerLevel(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    DANGEROUS = "DANGEROUS"
    CRITICAL = "CRITICAL"


class SettingLevel(StrEnum):
    ESSENTIAL = "ESSENTIAL"
    IMPORTANT = "IMPORTANT"
    ADVANCED = "ADVANCED"
    DANGEROUS = "DANGEROUS"


class SettingValueType(StrEnum):
    STRING = "STRING"
    INTEGER = "INTEGER"
    FLOAT = "FLOAT"
    BOOLEAN = "BOOLEAN"
    ENUM = "ENUM"
    PATH = "PATH"
    TIME = "TIME"
    DATE = "DATE"
    LIST = "LIST"
    DICT = "DICT"
    SECRET = "SECRET"  # nosec
    JSON = "JSON"


class ModuleOwner(StrEnum):
    CORE_APP = "CORE_APP"
    MODULE_1_MARKET_BEHAVIOUR = "MODULE_1_MARKET_BEHAVIOUR"
    MODULE_2_TRADE_STRATEGY = "MODULE_2_TRADE_STRATEGY"
    MODULE_3_BROKER_EXECUTION = "MODULE_3_BROKER_EXECUTION"
    MODULE_4_MARKET_DATA = "MODULE_4_MARKET_DATA"
    MODULE_5_PAPER_BROKER = "MODULE_5_PAPER_BROKER"
    MODULE_6_BACKTESTING = "MODULE_6_BACKTESTING"
    MODULE_7_CONNECTION = "MODULE_7_CONNECTION"
    MODULE_8_UI_CONTROL_ROOM = "MODULE_8_UI_CONTROL_ROOM"
    MODULE_9_SETTINGS = "MODULE_9_SETTINGS"
    SECURITY = "SECURITY"
    REPORTS = "REPORTS"
    DEVELOPMENT = "DEVELOPMENT"


class SettingCategory(StrEnum):
    APP = "App"
    SERVER = "Server"
    SECURITY = "Security"
    CONNECTION = "Connection"
    CONTRACTS = "Contracts"
    MARKET_DATA = "Market Data"
    MARKET_BEHAVIOUR = "Market Behaviour"
    TRADE_STRATEGY = "Trade Strategy"
    BROKER_EXECUTION = "Broker Execution"
    PAPER_TRADING = "Paper Trading"
    BACKTESTING = "Backtesting"
    SCHEMA = "Schema"
    RISK = "Risk"
    REPORTS = "Reports"
    UI = "UI"
    LOGS = "Logs"
    REAL_MODE = "Real Mode"
    DEVELOPMENT = "Development"
