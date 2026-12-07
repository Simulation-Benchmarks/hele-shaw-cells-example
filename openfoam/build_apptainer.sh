#!/bin/sh
# build_apptainer.sh
#
# Build the Apptainer/Singularity SIF image from openfoam/apptainer.def.
#
# This produces a self-contained image (hele-shaw.sif) that contains
# OpenFOAM-v2112 and the custom heleShawFoam solver, so the simulation can
# be run on a machine that has *no* Docker — only Apptainer (or Singularity).
#
# Usage:
#   apptainer/build_apptainer.sh                     # default: whole-shaw.sif
#   apptainer/build_apptainer.sh /path/to/image.sif  # custom output path
#
# Requirements:
#   - Apptainer >= 1.0 (or Singularity >= 3.x) installed
#   - Network access to docker.io / Docker Hub (the base OCI image is pulled
#     natively by Apptainer; a local Docker daemon is NOT required).
#   - A writable /tmp and enough free disk (the base image is ~1.8 GB
#     unpacked; the SIF is typically ~1 GB).
#
# Note: building a SIF requires the `--fakeroot`/root build flow. On systems
# where the current user is not root, Apptainer must be run in fakeroot mode
# (supported on most distros with the fakeroot package), otherwise the build
# will need `sudo apptainer build ...`.

set -e

# Resolve the output relative to the caller before changing directory.
IMAGE="${1:-openfoam/hele-shaw.sif}"
case "$IMAGE" in
    /*) ;;
    *) IMAGE="$PWD/$IMAGE" ;;
esac
cd "$(dirname "$0")" || exit 1   # openfoam/

if command -v apptainer >/dev/null 2>&1; then
    RUNTIME=apptainer
elif command -v singularity >/dev/null 2>&1; then
    RUNTIME=singularity
else
    echo "build_apptainer.sh: ERROR: neither 'apptainer' nor 'singularity' was found on PATH." >&2
    echo "  Install Apptainer first, e.g. on Debian/Ubuntu:" >&2
    echo "      sudo apt-get install -y apptainer" >&2
    echo "  or use the official installer: https://apptainer.org/docs/admin/latest/installation.html" >&2
    exit 1
fi


echo "build_apptainer.sh: building '$IMAGE' with $RUNTIME from apptainer.def ..."

# Build a SIF. Use --force to allow overwriting an existing image. We invoke
# the build as the current user; if fakeroot is available and required,
# Apptainer will complain and we surface a helpful message.
"$RUNTIME" build --force "$IMAGE" apptainer.def

echo "build_apptainer.sh: done. Image written to '$IMAGE'."
echo
echo "  Run the simulation on a case dir (mirrors docker):"
echo "      $RUNTIME run --bind \"\$PWD/../results/1:/case\" --pwd /case ./$IMAGE"
echo
echo "  Or drive it through the workflow with --runtime $RUNTIME:"
echo "      python create_mesh.py 1 --runtime $RUNTIME --docker-image ./$IMAGE"
