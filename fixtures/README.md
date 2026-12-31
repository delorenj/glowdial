# FIXTURE-only policy model

This is a disposable, in-process Python standard-library model of one household's
SQLite authority and simulated shell. Synthetic channel IDs use `FIXTURE_`.
It has adapters for identity lookup, local notification recording and a player
whose video/audio states are booleans, not media. It is not a product, server,
real authentication system, YouTube integration, device control or notification
service. Nothing here proves player, TV, push, isolation on another setup, or
power-loss behavior.

Run tests only inside a disposable, no-network environment. For example, after
independently checking that the local image is available and safe, from the
repository root:

```sh
docker run --rm --pull never --network none --cap-drop ALL \
  --security-opt no-new-privileges --read-only \
  --mount type=bind,src="$(pwd)",dst=/src,readonly \
  --tmpfs /run/fixture:rw,noexec,nosuid,nodev,size=64m \
  --env TMPDIR=/run/fixture --env PYTHONDONTWRITEBYTECODE=1 \
  --workdir /src python:3.12-slim python -B -m fixtures.run_checks
```

The check runner uses new SQLite files under the container's temporary directory,
records interface, route and socket counts before and after tests, and verifies an
empty OFF database through a separate read-only connection. Its synthetic test
credentials are constants, not reusable credentials. The unit suite tests state,
concurrency, process-kill recovery, simulated permits, confirmations and leases.
It does not substitute for the approved plan's independent preflight, canary,
or emulator-based evidence. Its event lists are process-local; an actual
transport, persistent event delivery, real-time scheduling and remote observations
are outside this model. In particular the caller must drive `tick`; there is no
background scheduler or measured device stop latency. Never treat a test result
as a completed E4–E7 device experiment.

Before creating a player and again before preparing media, the simulated shell asks
the authority whether its permit still stands. A change that commits after that
answer is given but before the shell acts can still be followed by that one step.
The next check, or the start confirmation, then refuses. Holding a service
transaction open across a remote player call would hide this gap, not remove it,
because a real TV and service are separate machines.
