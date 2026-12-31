# FIXTURE-only policy and parent service

This is a disposable Python standard-library model and loopback-only HTTP service.
All channel IDs start with `FIXTURE_`. The parent page, credentials, sessions,
TV acknowledgements, identity lookup, notification recorder and player are
synthetic. The simulated TV acknowledgement records a revision; it is **not**
evidence of an audio stop. This is not YouTube integration, real notification
delivery, a physical TV, deployed authentication or device protection. All
original policy, player, transport, device, notification and release gates remain
open. No TTS, external assets or network services are used.

## Bounded local notification delivery

A newly created canonical fixture request and its delivery record commit together.
The creation call attempts the local recorder once. A later caller may explicitly
invoke `Authority.retry_notification(channel)` once per call; restart, repeated
selection, replay and page loads do not automatically retry. There is no timer,
background worker or retry endpoint. Each attempt is reserved in SQLite before
calling the stub, with at most three total reservations per pending request,
including crashes and concurrently held calls. Failure leaves the request pending;
exhaustion leaves it pending without further attempts. An explicit parent decision
removes the request and its delivery record. A previously reserved call can still
finish after a decision; it can emit only the generic text and cannot decide.

A crash after reservation but before the stub effect consumes an attempt without
an alert. A crash after the effect but before its receipt can cause a duplicate
alert on explicit retry. Concurrent retries can likewise overlap and produce
multiple generic alerts, but total calls are bounded by three. Exactly-once effects
are not guaranteed. Existing pending rows from the older schema migrate exhausted,
because whether an alert was previously sent is unknowable. The stub emits exactly
`new request`, with no link or action. Fixture recovery is not proof of real push.
The privacy choice for real notifications remains outside this fixture.

## Isolation and tests

Before running, complete the approved host-only isolation preflight in
`_bmad-output/specs/spec-glowdial/adoption.md`: establish a separate no-network
canary, positive probe with a shared canary network namespace, negative probe
from a separate no-network environment, postpositive, logs and liveness. Check
the run's interfaces, routes, mounts, devices, sockets, new empty OFF database
and synthetic inputs. Browser and emulator checks are not exercised by this
host-only suite. Do not change host networking. Abort on a boundary failure.

With the already present, inspected image, from the repository root:

```sh
docker run --rm --pull never --network none --cap-drop ALL \
  --security-opt no-new-privileges --read-only \
  --mount type=bind,src="$(pwd)/fixtures",dst=/src/fixtures,readonly \
  --tmpfs /run/fixture:rw,noexec,nosuid,nodev,size=64m \
  --env TMPDIR=/run/fixture --env PYTHONDONTWRITEBYTECODE=1 \
  --workdir /src sha256:613c5454f914638dc2bfcab71c8630de0089f7ebff0a7239b54f34866c4b6051 \
  python -B -m fixtures.run_checks
```

The runner tests the existing policy model and launches an actual fixture HTTP
service process with new isolated SQLite databases and runtime-generated
credentials. It checks the state before and after the tests, including sockets;
closed loopback TIME_WAIT entries are expected after HTTP tests. The suite does
not itself replace the independent canary preflight or constitute full E2/E5
experiment evidence. The simulated shell's event lists are process-local; its
caller drives `tick`. No real transport encryption, power loss, player, screen,
audio, physical device or measured latency is tested.

## Parent page capture inside an approved isolated environment

The service is `python -B -m fixtures.service /run/fixture/new.sqlite` with
`TMPDIR=/run/fixture`. It prints an ephemeral port and synthetic per-run
credentials to its private stdout; never put these credentials in a URL or
commit them. It binds only the environment's `127.0.0.1`. A restart invalidates
sessions and confirmation from the previous service epoch, although the
simulated acknowledgement revision remains in SQLite.

For a visual capture, run a separately available headless browser **inside the
same approved no-network environment**, using a new throwaway profile and phone
viewport, with no host display/audio/socket mounts. Open only
`http://127.0.0.1:<printed-port>/`, enter the generated parent credential and
save the screenshot to that run's private tmpfs. The supplied Python image does
not include a browser; this repository does not install or fetch one. A capture
is untested unless the browser and its isolation preflight actually run. Do not
publish the private run database, session or credentials.

Before a simulated player is created and again before media is prepared, the
in-process shell asks the authority whether its permit still stands. A change
committing after that answer but before the shell acts can still be followed by
that one step. The next check, or start confirmation, then refuses. Holding a
service transaction open across a remote player call would hide this gap, not
remove it.
