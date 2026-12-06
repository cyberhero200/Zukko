#!/bin/bash
# Run ONCE (on any computer with openssl + GitHub CLI logged in as the repo owner):
#   bash packaging/macos/make_signing_cert.sh
# Creates a fixed "Zukko Code Signing" certificate and stores it as GitHub Actions secrets.
# Then every Mac build is signed with the same identity, so macOS keeps Zukko's
# Accessibility / App Management permissions across updates (no more re-granting).
# The private key never goes into the repository — only into encrypted repo secrets.
set -euo pipefail
REPO="${1:-cyberhero200/zukko}"
DIR="$(mktemp -d)"
trap 'rm -rf "$DIR"' EXIT
cat > "$DIR/cert.cnf" <<'CNF'
[req]
distinguished_name=dn
x509_extensions=ext
prompt=no
[dn]
CN=Zukko Code Signing
O=Zukko
[ext]
basicConstraints=critical,CA:false
keyUsage=critical,digitalSignature
extendedKeyUsage=critical,codeSigning
CNF
openssl req -x509 -newkey rsa:2048 -nodes -keyout "$DIR/key.pem" -out "$DIR/cert.pem" -days 7300 -config "$DIR/cert.cnf"
PW="$(openssl rand -hex 16)"
openssl pkcs12 -export -legacy -inkey "$DIR/key.pem" -in "$DIR/cert.pem" -name "Zukko Code Signing" \
  -passout "pass:$PW" -out "$DIR/zukko.p12" 2>/dev/null \
  || openssl pkcs12 -export -keypbe PBE-SHA1-3DES -certpbe PBE-SHA1-3DES -macalg sha1 -inkey "$DIR/key.pem" \
     -in "$DIR/cert.pem" -name "Zukko Code Signing" -passout "pass:$PW" -out "$DIR/zukko.p12"
FP="$(openssl x509 -in "$DIR/cert.pem" -noout -fingerprint -sha1 | cut -d= -f2 | tr -d :)"
base64 < "$DIR/zukko.p12" | tr -d '\n' | gh secret set MACOS_CERT_P12_BASE64 -R "$REPO"
printf %s "$PW" | gh secret set MACOS_CERT_PASSWORD -R "$REPO"
printf %s "$FP" | gh secret set MACOS_SIGN_IDENTITY -R "$REPO"
echo "Done. Next Mac builds are signed as 'Zukko Code Signing' ($FP)."
