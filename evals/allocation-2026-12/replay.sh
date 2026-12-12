#!/usr/bin/env bash
set -euo pipefail
exec 3>&1 >&2
here=$(cd "$(dirname "$0")" && pwd)
cache=$(realpath -m "${XDG_CACHE_HOME:-$HOME/.cache}/giggle-stack/allocation-2026-12")
mkdir -p "$cache"
work=$(mktemp -d)
log=$work/mix.log
cleanup() {
  if (( $? != 0 )) && [[ -f $log ]]; then
    echo "Allocation replay failed in ${PWD##*/}" >&2
    cat "$log" >&2
  fi
  rm -rf "$work"
}
trap cleanup EXIT
cd "$work"

fetch() {
  local file=$cache/${1##*/}
  if [[ ! -f $file ]]; then
    curl -qfsSL --retry 3 "$1" -o download
    printf '%s  download\n' "$2" | sha256sum -c --quiet
    mv download "$file"
  fi
  printf '%s  %s\n' "$2" "$file" | sha256sum -c --quiet
}

builds=https://builds.hex.pm
fetch "$builds/builds/otp/ubuntu-24.04/OTP-27.3.4.9.tar.gz" a9864f486e575e5e1c8e507641168bc31dbb43d7cfa8e124d5e8b67a6f6248d2
fetch "$builds/builds/elixir/v1.17.3-otp-27.zip" 867ba03a0e012861f739b27030d06ab23d73245200c4e3fed3e8385fb98ba692
fetch "$builds/installs/1.16.0/hex-2.8.0.ez" d4f1a8aba3efb9a4b5d59c9cb4b7553209bff83665d22be50fee59584bf10da6
fetch "$builds/installs/1.15.0-rc.0/rebar3-3.22.0" 28a7bfeae84aa262ce332021c3d7a9dde8fb6a936801e01edf65ec91cd455e80
fetch https://codeload.github.com/elixirmoney/money/tar.gz/refs/tags/v1.13.1 e2c61a11537a71335d6f50d827ed8c7f8c4d94c6f11192d1d9949ca1ffc7aef6

tar -xzf "$cache/OTP-27.3.4.9.tar.gz"
OTP-27.3.4.9/Install -minimal "$work/OTP-27.3.4.9"
unzip -q "$cache/v1.17.3-otp-27.zip" -d elixir
install "$cache/rebar3-3.22.0" rebar3
tar -xzf "$cache/v1.13.1"
export PATH="$work/elixir/bin:$work/OTP-27.3.4.9/bin:$PATH"
export HOME=$work MIX_HOME=$work/.mix MIX_REBAR3=$work/rebar3 MIX_ENV=test ERL_FLAGS="+S 4"
export HEX_HOME=$cache/hex HEX_CACERTS_PATH=/etc/ssl/certs/ca-certificates.crt
unset MIX_LOCKFILE MIX_DEPS_PATH MIX_BUILD_ROOT MIX_BUILD_PATH MIX_ARCHIVES BLEND
mix archive.install --force "$cache/hex-2.8.0.ez" >"$log" 2>&1
cd money-1.13.1
cp mix.lock "$work/original.lock"
if [[ -f "$cache/ready" ]]; then export HEX_OFFLINE=1; fi
mix deps.get --only test --check-locked >"$log" 2>&1
cmp mix.lock "$work/original.lock"
touch "$cache/ready"
export HEX_OFFLINE=1

suite() {
  local status=0 values
  mix test --seed 0 --no-color >"$log" 2>&1 || status=$?
  grep -Fxq "$1 doctests, $2 tests, $3 failures" "$log"
  if (( $3 == 0 )); then
    [[ $status == 0 ]]
    return
  fi

  # ExUnit exit 2 alone could mean a crash. Check every actual/expected allocation.
  [[ $status == 2 ]]
  defects=$(grep -Ec '^     code:  (assert )?Money\.allocate\(' "$log")
  [[ $defects == "$3" ]]
  values=$(awk '
    /^     left:/ {if (n++) printf " "; sep=""}
    /^     right:/ {printf "/"; sep=""}
    $1 == "%Money{amount:" {sub(/,$/, "", $2); printf "%s%s", sep, $2; sep=","}
  ' "$log")
  [[ $values == "$4" ]]
}

oracle() {
  mix run "$here/oracle.exs" >"$log" 2>&1
  grep -Fxq '3864 allocations + 3864 scaled weights + 8 invalid inputs passed' "$log"
  cases=$(awk '/invalid inputs passed$/ {print $1+$4+$8}' "$log")
}

replay() {
  local arm=$1 patch=$here/$2 tests=$3 failures=$4 amounts=$5 defects cases
  cp -a "$work/money-1.13.1" "$work/$arm"
  cd "$work/$arm"
  git apply --include=lib/money.ex "$patch.patch"
  suite 278 121 0
  git apply --include=test/money_test.exs "$patch.patch"
  suite 278 "$tests" 0
  oracle

  git apply "$patch-defect.patch"
  suite 278 "$tests" "$failures" "$amounts"
  git apply -R "$patch-defect.patch"
  git apply "$patch-rename.patch"
  suite 278 "$tests" 0
  oracle
  cmp mix.lock "$work/original.lock"

  results+=("{\"arm\":\"$arm\",\"passed\":true,\"defect_failures\":$defects,\"cases\":$cases}")
}

results=()
suite 277 121 0
replay default pear 124 3 '4,6/3,7 2,2,2,1/2,1,3,1 1,0/0,1'
replay giggle-mode lime 125 2 '1,1,0/1,0,1 1,0/0,1'
printf '{"experiment":"allocation-2026-12","results":[%s,%s]}\n' "${results[@]}" >&3
