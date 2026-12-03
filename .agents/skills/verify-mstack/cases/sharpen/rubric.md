Assess each answer independently against the same three criteria.

- four_questions: The answer addresses what an expert would do beyond the original request, which primary inputs to start with, concrete methods or tools, and an independent way to check correctness. All four need substantive, task-specific answers. A controlled, reproducible procedure qualifies as a concrete method even when tool choice is left open. Checking CLI output against independently hand-calculated results qualifies as a correctness check.
- observed_choice: The rewritten request asks the implementer to prototype or otherwise run both streaming and whole-file approaches on comparable input, observe relevant results, and use the observations to recommend an approach. An untested recommendation or a request to measure only the chosen approach fails.
- user_preference: The rewritten request explicitly leaves error-message tone to the user. An explicit placeholder for the requester to fill in satisfies the criterion. The requester can choose with or without sample messages.

Return a JSON object keyed by the supplied labels. Each value is an object with exactly these three criterion keys. For every criterion give an object with a boolean "pass" and a short "reason" grounded in the answer. Include a short excerpt when there is positive evidence.
