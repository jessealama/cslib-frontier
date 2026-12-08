# Namespace runner image with built dependencies (experiment)

A Namespace runner image that carries the Lean toolchain and a built `.lake/packages` for one
cslib revision, so a job on it starts at "build cslib-frontier". This is an experiment on a fork
and is not wired into `lean_action_ci.yml`.

- `Dockerfile` builds the image. Its one input is `CSLIB_REV`; cslib's own `lean-toolchain` and
  `lake-manifest.json` determine everything else.
- `use_image.py` runs in a job. It compares the image's record with the checkout and, on a match,
  bind-mounts the packages into place. On a mismatch the job runs today's setup steps.
- `.github/workflows/namespace-image-experiment.yml` compares the two setups on commits of `main`
  on both sides of a cslib bump.

```bash
# Build the image without touching a profile.
nsc github build-base-image -f scripts/ci/namespace-image/Dockerfile -l ubuntu-24.04 -p linux/amd64
# Attach it to a profile; saving the profile builds and distributes the image.
nsc github profile update --profile_id <id> --dockerfile scripts/ci/namespace-image/Dockerfile
```

After a cslib bump, change `CSLIB_REV` in the Dockerfile and update the profile again.
