# Worker execution

Use this procedure for each role or panel seat the workflow names. The workflow owns the brief, authority, isolation requirements, and acceptance criteria. The model determines the worker runtime. The caller session determines how to launch it. Use the [harness operations](harness.md) through the selected adapter.

## Resolve a role

1. Read [model profiles](model-profiles.md) and the caller's runtime adapter for [Codex](codex.md) or [Claude Code](claude-code.md). Read the caller's profile. A worker's own profile applies only if it delegates another task.
2. Confirm the native tool and its supported overrides against the active session schema and the model-specific checks in [available settings](available-settings.md). For the resolver, provide a JSON file with the confirmed native choices as rows containing `model`, `canonical`, `family`, `provider`, and an `efforts` array. An empty array confirms that native delegation is available but no model overrides are confirmed. Omit the file if the active native tool is unavailable or unconfirmed.
3. Resolve the role through [role-execution.py](../scripts/role-execution.py), passing the active runtime as `--parent codex` or `--parent claude` and the evidence file as `--native-evidence FILE` when applicable. Obtain caller context using [session discovery](harness.md#identify-the-caller). Pass an explicit target only when that context establishes it. Add `--require isolate` when the worker needs a separate checkout, along with any other requirements of the workflow. Pass `--native-isolation` only after confirming the native worker can run in or access its own checkout. Use one resolution per role, preserving the returned seat order and duplicate seats.

   ```sh
   python3 /path/to/mstack/scripts/role-execution.py --parent codex \
     --native-evidence /path/to/native-choices.json --native-isolation resolve pr-verifier \
     --require isolate --require start --require await --require read
   ```

Resolve the seats from one caller context. A selected route is a plan until the worker starts. Recheck its capability and target immediately before starting. Keep the reasons from skipped routes. If no allowed route is ready, report the blocked seat and the reason. Only use a fallback the operator selected for that seat. The profile's unset defaults and explicit native inheritance follow their own rules in [model profiles](model-profiles.md). Installation, a model picker, and another seat's successful launch do not grant access to a route.

## Start and collect evidence

1. Use the [worktree procedure](harness.md#before-choosing-a-worktree-procedure) when isolation is required. Scope the brief and its paths to the chosen workspace and execution target. A verifier must be able to read the pinned baseline and head checkouts without touching the author's checkout. Confirm which commit each checkout holds before running the user path.
2. Start a fresh worker through the selected adapter. Open the selected route's `adapter_reference` relative to this file. Use the default coordinator recorded under `execution` or the adapter's explicit target under `targets`. Follow that adapter's installed skill and its Isolate, Start, Await, and Read operations. Match each selected adapter to its seats and keep one workflow. Use each adapter's own worker IDs and receipts to collect results. Pass the resolved runtime, model and effort without changing them. Omit model and effort when the selected route inherits the native session. The [worker kickoff](model-profiles.md#worker-kickoff) and [external action stages](external-actions.md) apply to every path.
3. Record the role and seat, the original request, any fallback and its reason, the started worker ID, checkout and revision, and the observed runtime, model and effort. Use runtime metadata from that session. A launch command, a start receipt repeating the request, or the worker's prose cannot confirm the actual model or effort. Mark unexposed fields as unverified. Report observed mismatches. If a workflow requires a model constraint that cannot be confirmed, the result does not meet that constraint.
4. Collect the result by its worker ID through Await and Read. If a launch fails, recover its receipt or check the target before trying a later ready attempt for the same seat. Recheck that attempt before starting it. Resolve uncertain launches or partial starts first so two workers do not run the same brief. Retain blocked worker IDs for recovery.

## Choose a cross-judge

Resolve `arena-cross-judge-pool` from the same caller profile, passing `--parent-model CANONICAL FAMILY PROVIDER` before `resolve`. Scan its seats in order, using the eligibility results from the resolver. Skip explicit inheritance, unavailable routes, and candidates whose actual eligibility cannot be checked. Compare the candidate's canonical provider, model, and family to the parent's resolved metadata. A different provider is eligible. For the same provider, the canonical model and family must differ. Report when the judge uses the same provider under this rule. Apply any stricter condition the workflow names.

Start the first eligible judge with a read-only brief. Check its actual model and provider from runtime metadata before accepting its verdict. When the actual values fail the predicate or remain unverified, discard that verdict and continue through the remaining allowed routes. Keep each skipped reason. If no judge qualifies, report the skip and continue with the workflow's other checks.
