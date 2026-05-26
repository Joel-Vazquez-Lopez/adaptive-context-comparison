# Adaptive Memory Agent
#
# This is our main method.
# It retrieves the memory turns that are most relevant to the current question.

from agents.shared import run_agent
from memory import adaptive_memory


def answer(args):
    selected_memory = adaptive_memory(args.adaptive_count)
    return run_agent("Adaptive Memory Agent", selected_memory, args)
