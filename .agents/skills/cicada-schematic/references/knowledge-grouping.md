# Knowledge boundaries and granularity

Organize around a design question that can be reasoned about independently. Keep its local causal explanation intact; connect external dependencies with explicit interfaces, conditions and references. This is a judgement principle, not a predetermined index, fixed group count or mandatory questionnaire.

- Group by decision/question, not by every component, chapter or new term. Goals, essential relationships and constraints contributing to the same decision usually belong together.
- Preserve why something is needed, what it achieves, and under what conditions it works. If understanding requires repeatedly joining fragments across groups, the split is probably too fine. Shared identities/facts/conditions can be referenced rather than copied into every group.
- Use change independence: which contents must be reconsidered together when an option, enable state or condition changes? Strong coupling favours merging; stable interfaces permit splitting; reusable knowledge favours shared references. Circuit interdependence does not require one giant group.
- Grow from evidence. Split when independent decisions emerge; merge redundant content commonly used together. Stop splitting when it adds handoff cost without improving discovery, explanation, reuse or decisions. Do not cut by word count.

Knowledge researchers organize task-specific `blocks` / `design_rules`. Datasheet researchers organize reusable source-backed `groups`. Names, counts and structure need not match. `research_needs` expresses questions; main selects relevant groups and checks individual entries. Source reading creates actual groups, not a preassigned task taxonomy.

If an ordinary question requires many fragments, inspect overfragmentation or poor navigation. If every read brings much unrelated content, inspect overly broad groups. Truly cross-topic questions may need many groups; there is no hard limit and no permission to omit real dependencies to reduce counts.

Research blocks are not drawing regions, physical component sets or observed nets. Shared references, peripheral constraints and operating limits may remain themes within a group or become independent groups when they support independent decisions. Do not hard-code a circuit-specific taxonomy.

Gaps constrain specific decisions/implementations/guarantees, not automatically the entire task. State affected work and usable findings. Keep research permissions/delivery conventions in task instructions, not circuit `requirements`.
