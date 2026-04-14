# Changelog

All notable changes to the OCI MCP Service project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [0.6.0] - 2026-04-10

### Added — Identity Domains & Enhanced IAM (Sprint 6)

#### 28 New MCP Tools
- **Identity Domain Discovery** (5 tools)
  - `oci_list_identity_domains` — List all identity domains (primary + secondary)
  - `oci_get_identity_domain` — Get identity domain details by OCID
  - `oci_detect_primary_domain` — Detect and return primary identity domain
  - `oci_list_secondary_domains` — List all secondary identity domains
  - `oci_get_domain_type` — Get domain type (PRIMARY/SECONDARY)

- **Identity Domain Users** (5 tools)
  - `oci_list_users_by_domain` — List users scoped to identity domain
  - `oci_get_user` — Get user details with optional domain context
  - `oci_create_user` — Create user in specific domain (confirmation required)
  - `oci_update_user` — Update user attributes (confirmation required)
  - `oci_delete_user` — Delete user (confirmation required)

- **Identity Domain Groups** (6 tools)
  - `oci_list_groups_by_domain` — List groups scoped to identity domain
  - `oci_get_group` — Get group details with optional domain context
  - `oci_create_group` — Create group in specific domain (confirmation required)
  - `oci_add_user_to_group` — Add user to group (confirmation required)
  - `oci_remove_user_from_group` — Remove user from group
  - `oci_list_group_members` — List all members of a group

- **Identity Providers** (4 tools)
  - `oci_list_identity_providers` — List all identity providers (SAML 2.0, OIDC)
  - `oci_get_identity_provider` — Get identity provider details
  - `oci_list_idp_mappings` — List IdP group mappings
  - `oci_create_idp_mapping` — Map IdP group to OCI group (confirmation required)

- **Enhanced IAM Policies** (3 tools)
  - `oci_list_policies_by_domain` — List IAM policies scoped to identity domain
  - `oci_validate_policy_syntax` — Validate policy syntax before creation
  - `oci_policy_simulate` — Simulate policy effect without applying

- **MFA & Security Settings** (5 tools)
  - `oci_get_user_mfa_status` — Check MFA enrollment status for user
  - `oci_enable_user_mfa` — Enable MFA for user
  - `oci_disable_user_mfa` — Disable MFA (confirmation required)
  - `oci_get_identity_domain_security_settings` — Get domain security policies
  - `oci_update_identity_domain_security_settings` — Update domain security settings (confirmation required)

#### New Files
- `mcp_service/tools/identity_domains.py` — Identity domain service implementation (507 lines)
- `mcp_service/tools/identity_providers.py` — Identity provider service (129 lines)
- `IDENTITY_DOMAINS_GUIDE.md` — Comprehensive identity domains documentation (253 lines)
- `tests/test_identity_domains.py` — Domain discovery tests (430 lines)
- `tests/test_identity_users.py` — User CRUD tests (310 lines)
- `tests/test_identity_groups.py` — Group membership tests (356 lines)
- `tests/test_identity_providers.py` — IdP and mapping tests (357 lines)
- `tests/test_identity_mfa.py` — MFA and security tests (341 lines)
- `tests/test_iam_enhanced.py` — Policy validation tests (307 lines)

### Changed
- Updated README.md with identity domain examples and tool catalog
- Updated SKILL.md with full identity domains tool catalog
- License changed from MIT to Apache 2.0
- GitHub organization changed to `pakgrou-porg`

### Fixed
- iam.py legacy methods compatibility with new domain-aware operations

### Testing
- 141 new tests added (549 total)
- Overall coverage: 82% (up from 81.5%)
- Zero regressions (all 549 tests passing)
- Coverage per module:
  - `identity_domains.py`: 97%
  - `identity_providers.py`: 98%
  - `iam.py` (new methods): 50%

### Documentation
- Sprint 6 Completion Summary (484 lines)
- IDENTITY_DOMAINS_GUIDE.md (253 lines)
- README.md updated with v0.6.0 features

---

## [0.5.0] - 2026-04-09

### Added — Multi-Region Support & Operations (Sprint 5)

#### 28 New MCP Tools
- **Multi-Region Operations** — Query and operate across all subscribed OCI regions
- **Dependency Analysis** — Cross-resource and cross-compartment dependency detection
- **Cost Tracking** — Cost reports, budget tracking, resource optimization
- **Monitoring & Alarms** — Alarm CRUD, metric queries, dashboard integration
- **Audit Tools** — Audit log queries, event tracking, compliance reporting
- **Observability** — Prometheus metrics, structured JSON logging, request tracing

#### New Features
- Multi-region resource scanning and operations
- Dependency analysis for safe resource deletion
- Cost tracking and optimization recommendations
- Prometheus metrics endpoint
- Structured JSON logging with request tracing
- Audit hash chain for tamper-evident logging

#### New Files
- `OCI_ADMIN_MCP_SERVICE_SPECS.md` — Comprehensive specifications
- `MULTI_REGION_CAPABILITIES.md` — Multi-region operations guide
- `OPERATIONAL_RUNBOOKS.md` — 7 operational runbooks
- `PRODUCTION_DEPLOYMENT_RUNBOOK.md` — Production deployment guide
- `sbom.json` — Software Bill of Materials (CycloneDX 1.4)
- `charts/oci-mcp-service/` — Helm chart for OKE deployment
- `.github/workflows/ci-cd.yml` — GitHub Actions CI/CD pipeline

### Changed
- Version bumped from 0.4.0 to 0.5.0
- MCP tools count: 77 operational tools
- Tests: 408 passing at 81.5% coverage
- MVP Gate validation: 95.8% pass rate

### Fixed
- Health check endpoint integration with MCP tool calls
- Minor import issues in client_factory.py

### Documentation
- Sprint 5 Completion Summary
- MVP Gate Validation Report
- Stakeholder Presentation
- Production Deployment Runbook

---

## [0.4.0] - 2026-04-08

### Added — Security Tools (Sprint 4)

#### Security & Compliance Tools
- Cloud Guard integration (findings, targets, detectors)
- Security Zones enforcement
- Zero-Trust Packet Routing (ZTPR)
- IAM policy evaluation

### Changed
- MCP tools count: 68
- Tests: 349 passing

---

## [0.3.0] - 2026-04-07

### Added — IAM & OKE Tools (Sprint 3)

#### IAM Tools
- User, group, policy management
- Dynamic groups
- Policy evaluation

#### OKE Tools
- Cluster management
- Node pool operations
- Kubernetes upgrades

### Changed
- MCP tools count: 57
- Tests: 436 passing

---

## [0.2.0] - 2026-04-06

### Added — Core Operations (Sprint 2)

#### Compute Tools
- Instance CRUD operations
- Instance health checks
- Shape catalog

#### Network Tools
- VCN and subnet management
- Gateway operations
- Security list inspection

#### Storage Tools
- Object Storage bucket operations
- Block Volume management

### Changed
- MCP tools count: 45
- Tests: 315 passing

---

## [0.1.0] - 2026-04-05

### Added — Foundation (Sprint 1)

#### Core Infrastructure
- MCP server skeleton with FastMCP
- mTLS transport layer
- Compartment management
- Health and readiness endpoints
- Vault integration
- OPA policy enforcement

#### Authentication
- API key authentication
- Instance principal support
- Resource principal support
- Token refresh engine

### Changed
- Initial release
- MCP tools count: 14
- Tests: 136 passing

---

## Version History Summary

| Version | Date | Sprint | Features | Tests | Tools | Coverage |
|---------|------|--------|----------|-------|-------|----------|
| 0.6.0 | 2026-04-10 | Sprint 6 | Identity Domains | 549 | 105 | 82% |
| 0.5.0 | 2026-04-09 | Sprint 5 | Multi-Region & Operations | 408 | 77 | 81.5% |
| 0.4.0 | 2026-04-08 | Sprint 4 | Security Tools | 349 | 68 | 80% |
| 0.3.0 | 2026-04-07 | Sprint 3 | IAM & OKE | 436 | 57 | 79% |
| 0.2.0 | 2026-04-06 | Sprint 2 | Core Operations | 315 | 45 | 78% |
| 0.1.0 | 2026-04-05 | Sprint 1 | Foundation | 136 | 14 | 75% |

---

## Upcoming

### [0.7.0] — Planned
- Bulk user import/export
- IdP protocol configuration
- User lifecycle workflows
- Domain migration tools
- Advanced policy analytics

### [0.8.0] — Planned
- Advanced cost optimization recommendations
- Automated resource cleanup
- Enhanced security posture management
- Multi-cloud support (AWS, Azure)

---

**Latest Release:** v0.6.0 (2026-04-10)  
**Next Release:** v0.7.0 (TBD)
