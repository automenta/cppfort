#!/usr/bin/env bash
set -euo pipefail

mkdir -p build

# Minimal set of .cpp2 files for bounty_test: layers + reactor + test
FILES=(
  "tests/bounty_criteria_test.cpp2"
  "src/main/cpp2/l2/ticket.cpp2"
  "src/main/cpp2/l2/noise_xk.cpp2"
  "src/main/cpp2/l3/libp2p.cpp2"
  "src/main/cpp2/l4/mixnet.cpp2"
  "src/main/cpp2/l5/naming.cpp2"
  "src/main/cpp2/l6/payments.cpp2"
  "src/main/cpp2/l7/governance.cpp2"
  "src/main/cpp2/stage3_couchdb_reactor.cpp2"
  "src/main/cpp2/orbit_scanner.cpp2"  # For reactor support
)

echo "Transpiling minimal .cpp2 files for bounty_test..."
for f in "${FILES[@]}"; do
  if [ ! -f "$f" ]; then
    echo "Warning: $f not found, skipping"
    continue
  fi
  out="build/$(basename "$f" .cpp2).cpp"
  echo "  $f -> $out"
  ./bootstrap_real "$f" "$out" || {
    echo "Transpile failed for $f" >&2
    exit 2
  }
done

echo "Normalizing generated files in build/..."
# Apply a set of fixes to remove cpp2/cppfront artifacts that break compilation
for f in build/*.cpp; do
  [ -f "$f" ] || continue
  # remove Markdown fences accidentally included by generator
  perl -0777 -pe 's/```[a-zA-Z0-9\+\-]*\n.*?```\n//gs' -i.bak "$f" 2>/dev/null || true
  # remove 'module' and top-level 'import' lines from generated files
  perl -pi -e 's/^module\s+\S+\s*;$//g; s/^import\s+\S+\s*;$//g' "$f" 2>/dev/null || true
  # fix <std::string> include and duplicated std namespace
  perl -pi -e 's/<std::string>/<string>/g; s/using\s+std::std::string/using std::string/g; s/std::std::/std::/g' "$f" 2>/dev/null || true
  # drop accidental '#include "... .cpp2"' lines
  perl -pi -e 's/^#include\s+"([^"]+\.cpp2)"\s*$//g' "$f" 2>/dev/null || true
  # fix HTML-escaped includes (&lt; &gt;)
  perl -pi -e 's/&lt;([^&]*)&gt;/<$1>/g' "$f" 2>/dev/null || true
  # convert simple Cpp2 '@struct' and '@enum' markers to minimal C++ placeholders
  # e.g., "IndexPage: @struct type = {" -> "struct IndexPage {" and matching closing '}' retained
  perl -0777 -pe 's/^(\w+):\s*@struct\s+type\s*=\s*\{\s*/struct $1 { /mgs' -i.bak "$f" 2>/dev/null || true
  perl -0777 -pe 's/^(\w+):\s*@enum\s+type\s*=\s*\{\s*/enum class $1 { /mgs' -i.bak "$f" 2>/dev/null || true
  # remove stray backtick fences or markdown fragments
  perl -pi -e 's/^```[\s\S]*?```\s*$//gm' "$f" 2>/dev/null || true
  # replace incorrect local header paths (common cases)
  perl -pi -e 's|"gates/governance_l7.h"|"src/gates/governance_l7.h"|g; s|"trikeshed.h2"|"../stubs/trikeshed.h2"|g; s|"OrbitOps.h"|"../stubs/OrbitOps.h"|g' "$f" 2>/dev/null || true
  # Fix namespace pollution in bounty_criteria_test: replace 'using namespace lX;' with explicit includes or comment out
  if [[ "$f" == *"bounty_criteria_test.cpp" ]]; then
    perl -pi -e 's/using namespace l[0-7]; *//g; s/using namespace reactor; *//g' "$f"  # Remove problematic usings
    # Add explicit stubs if needed (use printf for macOS compatibility)
    if ! grep -q '#include.*json_stub.h' "$f"; then
      printf '\n#include "../stubs/json_stub.h"\n' | cat - "$f" > temp && mv temp "$f"
    fi
    if ! grep -q '#include.*ccek_stub.h' "$f"; then
      printf '\n#include "../stubs/ccek_stub.h"\n' | cat - "$f" > temp && mv temp "$f"
    fi
  fi
  # Add include for types.h if u8/u32 used but not defined (use printf for macOS sed compatibility)
  if grep -q 'u8\|u32\|u16\|u64' "$f" && ! grep -q '#include.*types.h' "$f"; then
    printf '\n#include "../stubs/types.h"\n' | cat - "$f" > temp && mv temp "$f"
  fi
  # Add JSON stub include if nlohmann used
  if grep -q 'nlohmann' "$f" && ! grep -q '#include.*json_stub.h' "$f"; then
    printf '\n#include "../stubs/json_stub.h"\n' | cat - "$f" > temp && mv temp "$f"
  fi
  # Add CCEK stub include if CCEKGraph or similar used
  if grep -qi 'ccek\|attestevent' "$f" && ! grep -q '#include.*ccek_stub.h' "$f"; then
    printf '\n#include "../stubs/ccek_stub.h"\n' | cat - "$f" > temp && mv temp "$f"
  fi
done

echo "Applying extra fixes to known problematic files..."
if [ -f build/stage3_couchdb_reactor.cpp ]; then
  perl -pi -e 's/\bstd::std::string\b/std::string/g' build/stage3_couchdb_reactor.cpp || true
  # Stub local unique_ptr block removal with perl (range delete)
  perl -0777 -i -pe 's/template<typename T> struct unique_ptr \{ .*? \}//gs' build/stage3_couchdb_reactor.cpp || true
  # Add #include <openssl/evp.h> for EVP types (use printf for macOS)
  if ! grep -q '#include <openssl/evp.h>' build/stage3_couchdb_reactor.cpp; then
    printf '#include <openssl/evp.h>\n' | cat - build/stage3_couchdb_reactor.cpp > temp && mv temp build/stage3_couchdb_reactor.cpp
  fi
  # Stub missing functions like midOrbitProcessor, qualityScanner, pendingMidOrbits
  cat >> build/stage3_couchdb_reactor.cpp << 'EOF'

void midOrbitProcessor(const OrbitEvent& event) {
    // Stub: log or ignore
    std::cout << "Stub: midOrbitProcessor called" << std::endl;
}

std::vector<OrbitEvent> pendingMidOrbits;
void qualityScanner() {
    // Stub: clear pending
    pendingMidOrbits.clear();
    std::cout << "Stub: qualityScanner called" << std::endl;
}
EOF
fi

echo "Compiling minimal bounty_test..."
g++ -std=c++20 -include src/std_string_compat.h -include iomanip -include memory -include src/stubs/types.h -I src -I src/stubs -I tests build/*.cpp -o bounty_test -lsodium -lcrypto -pthread -O0 -g

echo "Build finished (exit 0)"
exit 0
