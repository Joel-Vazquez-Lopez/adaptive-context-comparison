# Recent History Agent
#
# This is the cheap baseline.
# It only gives the model the latest conversation turns.

from agents.shared import run_agent
from memory import recent_history


def answer(args):
    selected_memory = recent_history(args.recent_count)
    return run_agent("Recent History Agent", selected_memory, args)
