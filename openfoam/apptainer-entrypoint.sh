#!/bin/bash
# apptainer-entrypoint.sh
#
# Entry point for the Apptainer/Singularity image (openfoam/apptainer.def).
# Mirrors openfoam/docker-entrypoint.sh so the Apptainer image behaves
# exactly like the Docker one:
#
#   - sources the OpenFOAM v2112 environment,
#   - sanity-checks that OF utilities + heleShawFoam are on PATH,
#   - then exec's the given command, defaulting to ./Allrun.
#
# The `%runscript` in apptainer.def invokes this via:
#     exec /bin/bash /usr/local/bin/apptainer-entrypoint.sh "$@"
# (Wrapping through /bin/bash avoids Apptainer's default /bin/sh runscript
# shell, which cannot parse the positional-parameter juggling below.)
#
# Note: we deliberately do NOT use `set -e`. OF's bashrc has a few commands
# that return non-zero exit codes for legitimate reasons (e.g.
# _foamAddLibAuto returns 1 when a library dir is missing). Treating those
# as fatal would abort the entrypoint before we get to OF.

OF_BASHRC="/usr/lib/openfoam/openfoam2112/etc/bashrc"
HELESH_BINARY="/opt/heleShawFoam"

if [ ! -f "$OF_BASHRC" ]; then
    echo "apptainer-entrypoint: ERROR: cannot find $OF_BASHRC" >&2
    echo "The base image may not be opencfd/openfoam-default:2112." >&2
    exit 1
fi

# Save and clear $@ before sourcing, so that OF's bashrc (which forwards "$@"
# to config.sh/setup) doesn't try to interpret our CMD arguments as OF
# setup args.
ENTRYPOINT_ARGS=("$@")
set --
# shellcheck disable=SC1090
. "$OF_BASHRC"
# shellcheck disable=SC2206
set -- "${ENTRYPOINT_ARGS[@]}"

# Belt-and-braces: OF utilities like foamSystemCheck inspect $SHELL, which
# can be empty in a non-interactive session.
export SHELL="${SHELL:-/bin/bash}"

# Sanity checks: the OF utilities and our compiled solver must exist.
missing=0
for cmd in blockMesh setFields; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "apptainer-entrypoint: ERROR: '$cmd' not on PATH after sourcing OF" >&2
        missing=1
    fi
done
if [ ! -x "$HELESH_BINARY" ]; then
    echo "apptainer-entrypoint: ERROR: $HELESH_BINARY not found" >&2
    missing=1
fi
if [ "$missing" -ne 0 ]; then
    exit 1
fi

# Ensure /opt (which holds heleShawFoam at /opt/heleShawFoam) is on PATH so a
# case's Allrun can find the solver. In rootless Apptainer runs the container
# root filesystem is mounted read-only, so we cannot symlink into the OF user
# bin dir under /root/OpenFOAM/... — exporting /opt on PATH avoids the need
# for that symlink altogether.
case ":$PATH:" in
    *":/opt:"*) ;;                 # already present
    *) export PATH="/opt:$PATH" ;;
esac

# Best-effort: still expose heleShawFoam via the OF user bin dir, which the
# OF bashrc already puts on PATH. This works when HOME is writable (e.g.
# running as root, or with a writable home); it is silently skipped when the
# container filesystem is read-only (rootless mode).
USER_BIN_DIR="/root/OpenFOAM/user-$WM_PROJECT_VERSION/platforms/linux64GccDPInt32Opt/bin"
if [ -d "$(dirname "$USER_BIN_DIR")" ] && [ -w "$(dirname "$(dirname "$USER_BIN_DIR")")" ]; then
    mkdir -p "$USER_BIN_DIR"
    ln -sf "$HELESH_BINARY" "$USER_BIN_DIR/heleShawFoam" 2>/dev/null || true
fi

# If no command was given, default to ./Allrun (like the Dockerfile CMD).
if [ "$#" -eq 0 ]; then
    set -- ./Allrun
fi

cd "${WORKDIR:-/case}" 2>/dev/null || cd /
exec "$@"
