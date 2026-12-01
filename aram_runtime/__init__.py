"""Local, operator-controlled Aram data layer. No model execution or network access."""
from .store import Store, ContractError
from .context import build_context, ScriptedAdapter

__all__ = ["Store", "ContractError", "build_context", "ScriptedAdapter"]
