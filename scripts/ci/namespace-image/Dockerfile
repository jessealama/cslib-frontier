# Namespace runner image with the Lean toolchain and built dependencies for one cslib revision.
# Experiment: see README.md in this directory.
#
# The only input is CSLIB_REV. cslib's `lean-toolchain` and `lake-manifest.json` at that revision
# determine the toolchain, Mathlib and every other dependency. A stub project that requires cslib
# at CSLIB_REV is built in /opt/cslib-deps, which leaves:
#   /opt/cslib-deps/lean-toolchain      the toolchain the packages were built with
#   /opt/cslib-deps/lake-manifest.json  the resolved revision of every package
#   /opt/cslib-deps/.lake/packages      sources and build outputs, in the layout a project that
#                                       requires cslib expects under its own `.lake/packages`
# elan and the toolchain are in the runner's `~/.elan`.
ARG NAMESPACE_BASE_IMAGE_REF=""
FROM ${NAMESPACE_BASE_IMAGE_REF} AS base

ARG CSLIB_REV=63e8565ceb0f89a64f8323371b8d014c39eadd7a

USER root
RUN mkdir -p /opt/cslib-deps && chown runner /opt/cslib-deps

USER runner
WORKDIR /opt/cslib-deps
# Mathlib's download archives (`~/.cache/mathlib`) are removed after unpacking: they would double
# the size of the image and nothing reads them again.
RUN set -eux; \
    curl --proto =https --tlsv1.2 -sSfL \
      https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh -o /tmp/elan-init.sh; \
    sh /tmp/elan-init.sh -y --default-toolchain none --no-modify-path; \
    rm /tmp/elan-init.sh; \
    export PATH="$HOME/.elan/bin:$PATH"; \
    curl --proto =https --tlsv1.2 -sSfL \
      "https://raw.githubusercontent.com/leanprover/cslib/${CSLIB_REV}/lean-toolchain" \
      -o lean-toolchain; \
    printf '%s\n' \
      'name = "cslib-deps"' \
      '' \
      '[[require]]' \
      'name = "cslib"' \
      'git = "https://github.com/leanprover/cslib"' \
      "rev = \"${CSLIB_REV}\"" > lakefile.toml; \
    lake update; \
    lake exe cache get; \
    lake build Cslib; \
    rm -rf "$HOME/.cache/mathlib"; \
    du -sh "$HOME/.elan" .lake/packages; du -sh "$HOME"/.elan/toolchains/*/* | sort -h | tail -n 4
