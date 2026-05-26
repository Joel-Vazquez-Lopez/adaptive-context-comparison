# Full History Agent
#
# This is the expensive baseline.
# It gives the model the whole conversation.

from agents.shared import run_agent
from memory import full_history


def answer(args):
    selected_memory = full_history()
    return run_agent("Full History Agent", selected_memory, args)
