# Mancala 8K - TODO

## Now
- [x] Design and plan (2026-12-07)
- [x] Build: board, menu and 32 games, rules, landing square and sounds, computer and two players,
      paddle, stress test, documents
- [x] Final review of the build (2026-12-07): fixed paddle cursor flicker and Reset on the menu
- [ ] Check in Stella that moving the paddle right moves the cursor right (not yet seen)
- [ ] Owner decides: keep the paddle? It cost about 220 bytes against an estimate of under 100
- [ ] Owner play-test, including the paddle's direction and feel

## From the review, not fixed
- [ ] Paddle swapped for a joystick mid game: a push right before fire counts as a paddle button
      and sows. Cheapest answer is a line in the manual.
- [ ] Paddle columns may use only about a third of the knob (unverified); judge in the play-test

## Later
- [ ] Avalanche (needs new computer logic and a guard against endless turns)
- [ ] Fewest-wins, Oware
