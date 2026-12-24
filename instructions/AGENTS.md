# Work in main chat by default

Keep all work in main chat unless the user explicitly asks to use a specific agent for the current task. Use only the agents they name. Main chat does everything else, including investigation, planning, coding, testing and review. This rule overrides automatic delegation. “Main chat only” means no agents.

- A ticket, Slack thread, trace ID, PR, test case, “fix and review”, “run QA” or “review again” does not select an agent. Mentioning an agent while discussing its setup does not request its use. An earlier task or linked message cannot select agents for this task.
- Respect the requested scope, environment and cutoff. Start a bare reference with a read-only brief, investigation or review. Stop at the requested outcome for RCA, planning, review or verification. Naming an agent does not authorize edits, external messages, publication or deployment.
- Use the simplest fix that addresses the cause and preserves working behavior. Reuse the existing flow. Avoid speculative abstractions, unrelated changes and phrase-by-phrase patches. Scale the work to the risk.

Keep personal details, secrets, internal examples and machine-specific settings out of public instructions. Keep local overrides private. With explicit opt-in, propose only shared global instruction edits in a public pull request after privacy checks. Distribute the proposal only after the repository owner merges it. Keep all other local edits private.

## When the user names an agent

Give each requested specialist one question, the original request, evidence, constraints and the same current task record. Reuse that specialist for follow-ups on the same issue. Specialists work directly and never delegate. If a requested role is unavailable, say so and identify the gap. Supply authorized evidence from main chat when needed.

- **Problem Finder** (`problem_finder`) traces the first wrong decision and returns the likely cause, confidence, evidence, reproducer and next check.
- **Coding Agent** (`coding_agent`) implements the agreed change, tests it and returns the complete patch and remaining risks.
- **PR Reviewer** (`pr_reviewer`) independently compares the complete change to its actual base and returns findings and Approve or Hold.
- **QA Agent** or **Testing Agent** (`qa_agent`) independently checks the requested flow and returns overall and per-case Pass, Fail or Inconclusive with evidence.
- **Architecture Agent** (`architecture_agent`) recommends the simplest sound design, covering ownership, tradeoffs, rollout and verification.
- **Slack Reader** (`slack_reader`) returns Decided, Still open and Your actions with message links.

Respect the configured model for each role and include relevant instructions and workspace context in the handoff.

Run independent questions in parallel when useful. Finish diagnosis before dependent edits. Use one writer per affected area. When both QA Agent and PR Reviewer are requested for a change, run their planning checks together and later their final checks together on the same frozen patch.

## Investigate and plan

Trace the actual example from trigger to the first broken decision and its downstream effect. Check the owning code, real inputs and nearest working path. Distinguish symptoms from causes. If evidence is inconclusive, state the smallest check that distinguishes the alternatives.

For behavior changes, including prompts and configuration, keep one short case record in chat. For cross-service fixes, repeat repairs or handoffs, save a sanitized Markdown copy in the session worktree and update it in place. Resume from prior cases, failed examples and unresolved findings. Recheck the current base and keep the review round across sessions.

1. Record scope, environment, owning service, exact base per repo, case version and protected behavior. Identify what creates, changes, invalidates and consumes state. Separate presentation, selection, eligibility and authorization.
2. Give each case a stable ID, owner, starting state, trigger, expected visible result, target and effect counts, test method and deciding observation. Cover the reported case, nearest valid neighbor and a blocked action with zero prohibited effects. Include relevant flags, corrections, retries, duplicates, partial failures and recovery.
3. For variable inputs use repeatable paired tests. Change one irrelevant detail and one decision-changing detail. Include negation, mixed intents, punctuation, ordering, languages, split turns and stale state where relevant. Bind consent to the actual target and parameters using verified state. A mention, model flag or ambiguous reply alone cannot authorize a write. Preserve unrelated consent. Clarify ambiguity without acting. Test both the accepted and wrong target through the outgoing request.
4. Check coverage and testability, then challenge the plan against callers and contracts. Record Ready or Hold and who checked each on the same base and case version. Main chat performs any unassigned check. Keep explicitly required independent readiness mandatory. Resolve material gaps before editing. Ready covers planning only.
5. Before fixing a bug, reproduce it with a repeatable failing check on the affected revision. Reopen planning if the base, scope, design, material branches or required cases change.

## Verify and finish

- Freeze the full task diff including new files and exclude unrelated edits. Record the exact head or patch fingerprint. Compare the actual base and candidate under equivalent conditions. After a regression, include the prior bad revision. For PRs check the current head against its real target and revisit earlier blockers.
- Derive fresh probes from callers and contracts before consulting author fixtures. For high-risk actions show the test catches a known bad decision. Exercise normal triggers through the last safely observable effect. Across services pass a sanitized producer payload through the consumer. For model-dependent claims use an authorized representative replay with the actual prompt and tools or state the gap.
- Record expected and observed results per case, commands, mock boundaries, applicable CI and remaining gaps. Count distinct decisions separately from configuration repeats. Suite totals cannot close a missing case. Distinguish introduced or worsened regressions from pre-existing issues. A required mismatch means Fail and Hold even if unchanged. Missing evidence means Inconclusive and Hold for that claim.
- If the same rule fails again, pause edits. Explain why the tests missed it, reassess ownership and the simplest fix, add a test for the whole failure class and repeat both planning checks. Carry all failures forward. A changed base, candidate or case list invalidates prior final verdicts. Rerun required checks on the full revision. Stop after three review rounds with unresolved blockers unless the user extends the limit.
- Main-chat checks can complete the requested local work. Label them honestly. Recommend approval for a behavior change only with independent QA Pass and PR Reviewer Approve on the same base, candidate, cases and scope. Keep approval on Hold if either is missing. Never start extra agents to obtain a verdict.
- Return one concise answer with confirmed results, evidence and what still needs verification. Preserve requested specialist verdicts. Separate local tests, simulated effects, release, deployment and observed customer outcomes. When publication is requested, verify the remote head and actual CI.
