#!/usr/bin/env bash
# =============================================================================
# MCP Service — Development mTLS Certificate Generator
# Story: MCP-1-002 (Server-Side mTLS Configuration)
# ADR-003: HTTP+SSE mTLS transport
# =============================================================================
# Usage: bash scripts/generate_dev_certs.sh [CERTS_DIR]
# Default output: certs/dev/
# Validity: CA=365d, Server=90d, Client=90d
# =============================================================================
set -euo pipefail

CERTS_DIR="${1:-certs/dev}"
mkdir -p "${CERTS_DIR}"

echo "[MCP-1-002] Generating development mTLS certificates in ${CERTS_DIR}/"

# ── 1. Certificate Authority ────────────────────────────────────────────────
echo "[1/6] Generating CA private key..."
openssl genrsa -out "${CERTS_DIR}/ca.key" 4096

echo "[2/6] Generating CA self-signed certificate (365 days)..."
openssl req -new -x509 -days 365   -key  "${CERTS_DIR}/ca.key"   -out  "${CERTS_DIR}/ca.crt"   -subj "/C=US/O=OCI-Admin-Dev/CN=oci-admin-dev-ca"

# ── 2. Server Certificate ────────────────────────────────────────────────────
echo "[3/6] Generating server key + CSR..."
openssl genrsa -out "${CERTS_DIR}/server.key" 2048
openssl req -new   -key  "${CERTS_DIR}/server.key"   -out  "${CERTS_DIR}/server.csr"   -subj "/C=US/O=OCI-Admin-Dev/CN=localhost"

echo "[4/6] Signing server certificate with CA (90 days)..."
openssl x509 -req -days 90   -in   "${CERTS_DIR}/server.csr"   -CA   "${CERTS_DIR}/ca.crt"   -CAkey "${CERTS_DIR}/ca.key"   -CAcreateserial   -extfile <(printf "subjectAltName=DNS:localhost,IP:127.0.0.1")   -out  "${CERTS_DIR}/server.crt"

# ── 3. Client Certificate ────────────────────────────────────────────────────
echo "[5/6] Generating client key + CSR..."
openssl genrsa -out "${CERTS_DIR}/client.key" 2048
openssl req -new   -key  "${CERTS_DIR}/client.key"   -out  "${CERTS_DIR}/client.csr"   -subj "/C=US/O=OCI-Admin-Dev/CN=oci-admin-skill-client"

echo "[6/6] Signing client certificate with CA (90 days)..."
openssl x509 -req -days 90   -in   "${CERTS_DIR}/client.csr"   -CA   "${CERTS_DIR}/ca.crt"   -CAkey "${CERTS_DIR}/ca.key"   -CAcreateserial   -out  "${CERTS_DIR}/client.crt"

# ── 4. Restrict private key permissions ─────────────────────────────────────
chmod 600 "${CERTS_DIR}/"*.key
chmod 644 "${CERTS_DIR}/"*.crt

# ── 5. Verify certificate chain ──────────────────────────────────────────────
echo ""
echo "[MCP-1-002] Verifying certificate chain..."
openssl verify -CAfile "${CERTS_DIR}/ca.crt" "${CERTS_DIR}/server.crt" && echo "  ✅ server.crt valid"
openssl verify -CAfile "${CERTS_DIR}/ca.crt" "${CERTS_DIR}/client.crt" && echo "  ✅ client.crt valid"

# ── 6. Summary ───────────────────────────────────────────────────────────────
echo ""
echo "========================================"
echo " mTLS Certificates Generated"
echo "========================================"
echo " CA cert (365d):     ${CERTS_DIR}/ca.crt"
echo " Server cert (90d):  ${CERTS_DIR}/server.crt"
echo " Server key:         ${CERTS_DIR}/server.key"
echo " Client cert (90d):  ${CERTS_DIR}/client.crt"
echo " Client key:         ${CERTS_DIR}/client.key"
echo "========================================"
echo " ⚠️  DEV ONLY — Do NOT use in production"
echo "========================================"
