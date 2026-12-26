# Agent instructions

Home Assistant custom integration for the Panasonic IAQ portal, the web UI embedded in a
whole-house HVAC controller. ECHONET Lite already covers basic climate control in another
integration, so only add what the portal alone offers.

## Do not over-engineer

- Write the least code that fully solves the request. No speculative options, abstractions,
  base classes or helpers with a single use.
- Prefer, in order: deleting code, existing code here, Home Assistant helpers, the standard
  library, a new dependency.
- Do not add features, entities or settings nobody asked for. Suggest them instead.
- Keep the change limited to the request. No drive-by refactors.
- Keep input validation, error handling and security. Those are not over-engineering.
- Test behaviour that can break (parsing, commands, login), not trivial code.

## Safety

- The portal controls the HVAC of an occupied house. Never send a command to a real portal
  without the owner's explicit approval. Reading is fine.
- Never commit real passwords, hosts, session tokens or raw portal captures. Tests use made-up
  values.
- Repeated failed logins lock the portal for about 10 minutes. Never retry a rejected login.

## Workflow

- Commits follow Conventional Commits. Use the `conventional-commit` skill.
- Use the `ha-integration-knowledge` skill for Home Assistant conventions. This is a custom
  integration, so code is in `custom_components/panasonic_iaq` and the portal client stays in
  `api.py` instead of a PyPI library.
- Check with `uv run ruff check`, `uv run ruff format --check` and `uv run pytest`.
- Portal protocol notes are in `docs/portal.md`. Update them when you learn something new.
