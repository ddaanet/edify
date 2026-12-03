# Brief: a dispatch prompt opens with recall, a skill scan and one batch load

From a gitlore session on 2026-11-19. Input, not consent: fix on my human
partner's go.

## Problem

`skills/dispatch/SKILL.md`, "Writing the prompt", says a directive is
self-contained and names paths, the working directory and the gate. It says
nothing about what the subagent loads before it starts.

In gitlore on 2026-11-19 the main thread dispatched four agents for backlog
work with briefs written to that section. My human partner rejected the first
Agent call and said: "instruct agents to start with a /recall and a skill scan
and load batch". The briefs carried the task and the tree rules but left the
agent to work from its own priors: no memory recall against the task, no match
of the task against the installed skill descriptions, so facts the store and
the skills hold about bats, git plumbing or session transcripts would reach
the agent only if the dispatcher had thought to paste them.

The standing rule "Recall reads two routing tables" covers a recall checkpoint
on the main thread. Nothing extends it to a dispatched agent.

## Proposal

Add to "Writing the prompt": a dispatch prompt opens with a load step, before
the task.

1. Invoke the repo's recall skill (`gitlore:recall` where gitlore is
   installed) against the task. `gitlore:recall` §4 has a subagent end its
   turn asking for the store line when its prompt lacks it, so the dispatcher
   pastes `gitlore: the memory store is at <abs path>` into the prompt.
2. Scan the installed skill descriptions as the second routing table and pick
   the skills naming the moments the task contains; the dispatcher may name
   the moments, not the skills.
3. Load the selected memory bodies and skills in one message, every Read and
   Skill call in a single batch, then start.

The reply format asks which bodies and skills were loaded, so an empty or
bloated selection is visible to the dispatcher.

Open for the edify session: whether the main thread, having already recalled,
should paste the matching index lines instead of having each agent re-decide;
that trades the agent's own judgment for one saved round trip per agent.
