compare() ignores pre-release tags

`compare("1.0.0-rc.1", "1.0.0")` returns 0, so `newest()` can pick a release
candidate over the final release depending on list order.

Pre-release precedence should follow the semver.org rules: a version with a
pre-release tag is lower than the same version without one; identifiers are compared
left to right; numeric identifiers compare as numbers and are lower than
alphanumeric ones; if all shared identifiers are equal, the longer tag is higher.
