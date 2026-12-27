# Implementation quality review

The review covers verification, dependencies, scope control, secrets and test quality. Research did not become an instruction to install arbitrary packages or modify unrelated applications.

| Risk | Concrete project work | Verification |
|---|---|---|
| Plausible code with broken behavior | Replaced the previous combined view with Library, Find and Review; kept real retrieval backends | Browser flow includes source upload, indexing, real inference, playback and actual downloads |
| Tests passing against an obsolete UI | Replaced the two UI test modules to exercise the new workspace instead of retaining unused frontend code | Same behavioral assertions now check the new screens; backend tests retained |
| Lost state on navigation | Persisted selected sources, model, language, mode and index settings independently of disposable widget keys | Navigate Review → Find and retain the query, English selection and scope |
| Duplicate-name source confusion | Unique display labels for different sources sharing a filename | Regression test indexes and retrieves both sources |
| Library removal undoing itself | A removed upload is excluded until a new upload token is received | Remove and rerun without the source being silently re-added |
| Unsafe rendered text or file types | Escape filenames, model text and query excerpts; restrict reference images by actual decoded PNG/JPEG format, byte limit and pixel limit | Markup escaping and disguised-format tests |
| Dependency/API drift | Audit installed dependency closures; upgrade affected packages in a project environment; adapt structured X-CLIP feature outputs | Real-model smoke test plus old/new feature-shape regressions |
| Fresh setup differing from the developer machine | Create a clean speech environment and pin the tested decoder version after detecting an incompatible newer decoder | Fresh speech inference and `pip check`; main clean dependency resolution checked |
| Private files entering a public repo | Build a source-only allowlisted repository; exclude uploads, caches, feedback databases, transcripts, credentials and models | Explicit manifest and staged-file inspection |

Sources: [OWASP Secure Coding with AI](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html), [Anthropic verification-loop guidance](https://claude.com/resources/articles/building-verification-loops-in-claude-code-with-skills), [GitHub repository guidance](https://docs.github.com/en/repositories/creating-and-managing-repositories/best-practices-for-repositories).

The guidance supports independent checks, dependency review and inspection of changes. It does not establish this application's correctness or security. Executed tests and remaining findings are reported separately. Mocked UI tests verify application state handling; model smoke tests verify execution; small recorded-speech tests do not establish broad recognition accuracy.

## Sharing and hosting

GitHub is suitable for source, documentation, screenshots, issues and version history. Uploads and downloaded models stay local. A public interactive demo requires a backend and a separate deployment review: GitHub Pages hosts static HTML/CSS/JavaScript and cannot run this Python inference process. [GitHub Pages documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages).
