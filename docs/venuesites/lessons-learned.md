
## Batch: Wix sites and ticket widgets (2026-12-07)
- Wix "Events" pages often hold no event data at all: the calendar is an HtmlComponent iframe (filesusr.com/html/…)
  or a third-party Wix app (TPA) iframe. Find the iframe (DOM `iframe[title]`, viewer-model `appDefinitionName`)
  before looking for Wix warmup JSON. Barbès and Close Up both embed **Viewcy** (public `api/o/<org>/courses`).
- Close Up's VenuePilot embed (account 2765) sits on a deleted page (custom-code `pages` id not in the router) and
  has no events after 2025-06; check which page a Wix custom embed is scoped to.
- **Inffuse "Events Calendar"** (plugin.eventscalendar.co) on Groove, Cafe Wha? and Sour Mouse: the widget needs
  the visitor's Wix instance token, and inffuse.eventscalendar.co robots.txt disallows everything except
  `/js/*/*/data` (needs the project id behind that token). Not collectable; use a linked ticketing page if one
  exists (Cafe Wha? → Eventbrite organizer API; Groove → TicketWeb venue page, partial) — Sour Mouse failed
  (Dice venue page empty).
- **Zinc Bar**: www.zincbar.com answers 403 to the Actions bot (SiteGround); the zincbar.com discovery "robots
  blocked" was the same wall. Failed; bespoke parser kept with a fixture.
- VenuePilot GraphQL (`www.venuepilot.co/graphql`): robots has two `User-agent: *` groups (Allow / and Disallow /);
  merged per RFC 9309 allow wins. Fetcher has `post_json`; plat/_util.post_json wraps it with ctx stats.
- Viewcy times are UTC; a 00:00Z start (7 PM local) is read by `parse_start` as date-only — convert to local ISO
  with offset before building.
