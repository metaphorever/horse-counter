# Session — 2026-12-30 — Sign-in providers: Facebook parked, Discord chosen

```
Model:                Opus 5.6
Effort:               not confirmed at open
Uncertainty flagging: standard
Git:                  claude/phase-2.8-live-test (docs only)
Open holds:           2.8 live test 8 (Tumblr still connected?)
```

Side session, 2026-12-28 to 2026-12-30, outside Phase 2.8.

## What shipped
No code. `ROADMAP.md` only: Discord added, Facebook parked, two account issues logged under Bugs.

## Decisions made
- **Facebook sign-in is parked** (*Clover*). Meta's dashboard asks for a registered business with a tax ID before it
  gives public sign-in the access it needs. Apple was ruled out too: a developer account costs $99.
- **Discord is the third provider** (*Claude proposed, Clover chose*). It is free and needs no company or payment card.
  Clerk's free plan allows three social connections, so this uses the last one.
- Microsoft is the runner-up: wider reach, but it needs an Azure account verified with a payment card, and a secret that
  expires after 24 months at most.

## Discord setup (Clover, pending)
1. Clerk → SSO connections → Add connection → For all users → Discord. Turn on **Use custom credentials** and copy the
   Redirect URI. Delete any leftover Facebook connection first.
2. Discord Developer Portal → New Application, named poet.horse. OAuth2 → Redirects: paste the URI and save.
3. Back in Clerk: paste the Client ID and Client Secret, turn on **Enable for sign-up and sign-in**, save.
4. Sign in with Discord in a private window.

## Uncertainty flags
- **Uncertain:** whether Discord sign-in needs any approval · Its docs mark other scopes as approval-only, but not
  `identify` or `email`; they don't say outright that none is needed. Setup will show.
- **Uncertain:** whether posting to our own Facebook Page also needs business verification · Not checked.

## Testing holds
- After setup: does the Discord button show on `/sign-in`, and does signing in work? With a Discord email that matches an
  existing account and is verified, Clerk should open that account, not make a new one.

## Carryover
- Deleting an account on poet.horse leaves the Clerk account. Until that's fixed, delete it in the Clerk dashboard too.
- The Terms need to list every sign-in option. Do it once Discord is on.
- Merging anything to master deploys and restarts the site. Do live test 8 first.

## Next
Unchanged: 2.8 live test 8, about a week of normal use on poet.horse only, then retire PythonAnywhere · Opus · high.
