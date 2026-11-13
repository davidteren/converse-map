# Ideas

Unplanned ideas. These are not on the roadmap and have no feature id. Do not build or plan them unless David asks.

---

## Project context hub (cross-tool, cross-machine working memory)

**Idea.** A small private, logged-in Rails app that holds the context for each of David's projects: current status, decisions, rules and the way forward. Every coding session, machine and tool (Claude, Cursor, Grok Bot agents, David on different Macs and branches) syncs with it through a CLI, an MCP server or a plain API. It would also give dashboards across all his projects.

**Problem.** Context lives in each tool's own memory and chats, and repo docs depend on which branch a machine has checked out, so switching tools (for example to the Claude API) or machines loses the working memory. Miela uses a `docs/STATUS.md` on its trunk branch as a stopgap.

**Status.** Idea only, not planned, and outside Map's current scope (Map is not a Rails app). Added 2026-11-13 at David's request.
