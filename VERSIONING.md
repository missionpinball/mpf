# MPF Versioning and Branching

For maintainers.

## SEMVER

MPF uses semver, `major.minor.patch`, though in practice we've only used the minor and patch, releasing nonbreaking upgrades as patches instead of reserving that for bugfixes.

## Branches

`dev` is the development branch. All new-code or bugfix pull requests should be targeted at it.

`0.57.x` and `0.80.x` are the release branches for the older released versions 57 and 80. At this point they will only receive critical bugfix changes,
likely cherry-picked from `dev`, rather than merging `dev` changes in.

`0.80` is the Godot jumping-off point, and it is important for upgrading game developers that `57 -> 80` represents a Legacy MC to GMC transition smoothly,
with minimal other configuration changes required (mostly event names for the built-in mode features).

`0.81.x` is the branch for the current release of MPF, including breaking changes to FAST light config requirements as well as general randomizer behaviors.

`0.58.x` is the branch for the current release of legacy-era MPF, where some features (like the FAST lights) were ported, while other features are too different between `57` and `80+` to continue supporting in a backwards-compatible way.

`0.82.x` is the active development release branch for the next release of MPF. `0.59.x` is the branch for the legacy equivalent for bugs and features handled in both.

*(Note: Features intended strictly for a future major milestone, such as `1.0`, remain as open PRs against `dev`—or in a dedicated staging branch—until `dev` rolls over to that version.)*

## Releasing

### Bugfixing a released minor version (e.g. `0.57.x`, `0.58.x`, `0.80.x`, `0.81.x`)

To release a bugfix version of a minor version that is already live, first locally check out the release branch (e.g. `0.81.x` or `0.58.x`) from `missionpinball`.

Then cherry-pick the relevant commit onto your local copy, and commit a separate version bump commit that increments the current dev version,
or if moving to a new patch, add `.dev1` on the patch number (e.g. `0.81.5` -> `0.81.6.dev1`).
Push that to your fork, and then make a PR from your fork onto the `missionpinball` `.x` branch target.

After the change is accepted and merged, a maintainer will need to tag the bump commit (which should be the head of the `.x` branch) with a matching
version string, such as `v0.81.6.dev1`, and push the tag to GitHub.

### Releasing `dev` work to the active tracking branches (e.g. `0.82.x` and `0.59.x`)

To release net-new work to the active development versions, first get your work merged onto `dev`. If `dev` is too different from
the legacy version, target the legacy `.x` branch instead.

In general, both the `5x` and `8x` equivalents should be released together to keep differences limited to only the intentionally breaking changes.

To release:
1. Check out the latest `.x` branch from `missionpinball`, then merge (with a merge commit) `dev` into it.
2. Make a version bump commit (revving patch or minor as appropriate).
3. Push the merge + bump to your fork and make a PR from your `.x` branch to the origin `.x` branch.
4. After that PR is merged, a maintainer must create a matching version bump tag and push it to GitHub.

#### Note for incompatible `5x`/`8x` changes

If a `dev` change only makes sense for `8x` to take, still always make the PR on `dev`.
After the change is merged into `dev`, merge the incompatible `dev` code into the active legacy branch (e.g. `0.59.x`)
with a merge strategy like `-s ours` so that the modern changes are not brought into legacy.

## What version string on `dev`?

The latest working version of Modern MPF (so `0.82.#.dev#`) should be used, to reduce the effort of release-bumping `82` while iterating,
and to ensure `dev` is considered compatible with the dev version of GMC, as both tools require minimum versions of the other.
