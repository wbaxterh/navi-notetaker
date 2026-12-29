# Contributing to Navi

Start with the [roadmap](website/docs/roadmap.md) and find or open an issue. Comment with the part you want to work on. For a new feature, describe the user workflow, platform differences, data flow and acceptance criteria before implementation. Wes Huber (@wbaxterh) maintains the project and records scope and release decisions in the issue.

## Make a change

1. Branch from `main`. Follow [setup](website/docs/start.md). Use a temporary library and synthetic meetings.
2. Add a regression test for a fix. Keep compatibility with existing meeting folders. Never silently change the AI provider, recording scope or account.
3. Run the [verification commands](website/docs/verification.md). For a UI change, inspect screenshots at standard and high DPI. For capture changes, report the devices, permissions and sources tested.
4. Update `README.md` with something a reader needs to know in **every PR**. Maintenance changes can update prerequisites or verification details. The gate compares the proposed merge against its first parent and ignores whitespace-only edits.
5. Update relevant PokeDocs pages, platform evidence and the roadmap in the same change. Run `npm ci`, `npm run build` and `npm run check` inside `website/`.
6. Link the issue with `Refs #N`. Use `Closes #N` only when its acceptance criteria have been met. Include commands, results and untested platforms. Resolve review threads and wait for checks. Use squash or rebase for a linear history.

Submissions are under the [Apache License 2.0](LICENSE). Follow the [code of conduct](CODE_OF_CONDUCT.md) and [private reporting process](SECURITY.md).
