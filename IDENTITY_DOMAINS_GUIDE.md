# Identity Domains & Enhanced IAM Tools Guide

**Sprint:** 6  
**Status:** Complete ✅  
**Date:** 2026-04-10  
**Coverage:** 97% (identity_domains.py), 98% (identity_providers.py)

---

## Overview

This guide covers comprehensive Identity and Access Management (IAM) support for OCI Primary and Secondary Identity Domains. All tools are registered with the FastMCP server and accessible via MCP protocol.

---

## Tool Catalog

### MCP-6-001: Identity Domain Detection

| Tool | Description | Parameters |
|------|-------------|------------|
| `oci_list_identity_domains` | List all identity domains in tenancy | `lifecycle_state`, `limit` |
| `oci_get_identity_domain` | Get identity domain details by OCID | `domain_id` |
| `oci_detect_primary_domain` | Detect and return primary identity domain OCID | None |
| `oci_list_secondary_domains` | List all secondary (non-primary) identity domains | None |
| `oci_get_domain_type` | Get domain type (OCI_NATIVE or FEDERATED) | `domain_id` |

**Example:**
```python
# List all active identity domains
domains = oci_list_identity_domains(lifecycle_state="ACTIVE", limit=100)

# Detect primary domain
primary_id = oci_detect_primary_domain()
```

---

### MCP-6-002: Identity Domain User Management

| Tool | Description | Parameters |
|------|-------------|------------|
| `oci_list_users_by_domain` | List users filtered by identity domain | `domain_id`, `lifecycle_state`, `limit` |
| `oci_get_user` | Get user details by OCID with optional domain context | `user_id`, `domain_id` |
| `oci_create_user` | Create user in specific identity domain | `email`, `display_name`, `domain_id` |
| `oci_update_user` | Update user attributes | `user_id`, `attributes` |
| `oci_delete_user` | Delete user (requires confirm_deletion=True) | `user_id`, `confirm_deletion` |

**Example:**
```python
# List users in domain
users = oci_list_users_by_domain(domain_id="ocid1.identitydomain.oc1..aaa")

# Create user
new_user = oci_create_user(
    email="user@example.com",
    display_name="Example User",
    domain_id="ocid1.identitydomain.oc1..aaa"
)

# Delete user (requires confirmation)
oci_delete_user(user_id="ocid1.user.oc1..aaa", confirm_deletion=True)
```

---

### MCP-6-003: Identity Domain Group Management

| Tool | Description | Parameters |
|------|-------------|------------|
| `oci_list_groups_by_domain` | List groups filtered by identity domain | `domain_id`, `lifecycle_state`, `limit` |
| `oci_get_group` | Get group details by OCID with optional domain context | `group_id`, `domain_id` |
| `oci_create_group` | Create group in specific identity domain | `name`, `description`, `domain_id` |
| `oci_add_user_to_group` | Add user to group | `user_id`, `group_id` |
| `oci_remove_user_from_group` | Remove user from group | `user_id`, `group_id` |
| `oci_list_group_members` | List all members of a group | `group_id` |

**Example:**
```python
# Create group
group = oci_create_group(
    name="Developers",
    description="Development team",
    domain_id="ocid1.identitydomain.oc1..aaa"
)

# Add user to group
oci_add_user_to_group(user_id="ocid1.user.oc1..aaa", group_id="ocid1.group.oc1..aaa")

# List group members
members = oci_list_group_members(group_id="ocid1.group.oc1..aaa")
```

---

### MCP-6-004: Identity Provider Integration

| Tool | Description | Parameters |
|------|-------------|------------|
| `oci_list_identity_providers` | List all identity providers (SAML 2.0, OIDC) | `lifecycle_state`, `limit` |
| `oci_get_identity_provider` | Get identity provider details by OCID | `idp_id` |
| `oci_list_idp_mappings` | List identity provider group mappings | `idp_id` |
| `oci_create_idp_mapping` | Create identity provider group mapping | `idp_id`, `idp_group_name`, `oci_group_id`, `description` |

**Example:**
```python
# List identity providers
idps = oci_list_identity_providers()

# Create IdP mapping
mapping = oci_create_idp_mapping(
    idp_id="ocid1.idp.oc1..aaa",
    idp_group_name="AD-Developers",
    oci_group_id="ocid1.group.oc1..aaa",
    description="Map AD Developers to OCI Developers"
)
```

---

### MCP-6-005: Policy Management Enhanced

| Tool | Description | Parameters |
|------|-------------|------------|
| `oci_list_policies_by_domain` | List policies scoped to identity domain | `domain_id`, `compartment_id`, `lifecycle_state`, `limit` |
| `oci_validate_policy_syntax` | Validate policy statement syntax before creation | `policy_text`, `domain_id` |
| `oci_policy_simulate` | Simulate policy effect without applying | `policy_text`, `user_id`, `resource`, `action`, `domain_id` |

**Example:**
```python
# Validate policy syntax
validation = oci_validate_policy_syntax(
    policy_text="Allow group Developers to manage instances in compartment Dev"
)

# Simulate policy effect
simulation = oci_policy_simulate(
    policy_text="Allow group Developers to manage instances",
    user_id="ocid1.user.oc1..aaa",
    resource="ocid1.instance.oc1..aaa",
    action="INSTANCE_UPDATE"
)
```

---

### MCP-6-006: MFA & Security Settings

| Tool | Description | Parameters |
|------|-------------|------------|
| `oci_get_user_mfa_status` | Check MFA enrollment status for a user | `user_id` |
| `oci_enable_user_mfa` | Enable MFA for a user | `user_id` |
| `oci_disable_user_mfa` | Disable MFA for a user (requires confirm=True) | `user_id`, `confirm` |
| `oci_get_identity_domain_security_settings` | Get security policies for an identity domain | `domain_id` |
| `oci_update_identity_domain_security_settings` | Update security settings (requires confirm=True) | `domain_id`, `settings`, `confirm` |

**Example:**
```python
# Check MFA status
mfa_status = oci_get_user_mfa_status(user_id="ocid1.user.oc1..aaa")

# Enable MFA
oci_enable_user_mfa(user_id="ocid1.user.oc1..aaa")

# Disable MFA (requires confirmation)
oci_disable_user_mfa(user_id="ocid1.user.oc1..aaa", confirm=True)

# Get security settings
settings = oci_get_identity_domain_security_settings(
    domain_id="ocid1.identitydomain.oc1..aaa"
)

# Update security settings (requires confirmation)
oci_update_identity_domain_security_settings(
    domain_id="ocid1.identitydomain.oc1..aaa",
    settings={
        "password_policy": {"min_length": 14, "require_uppercase": True},
        "mfa_policy": {"required": True},
        "session_policy": {"timeout_minutes": 60}
    },
    confirm=True
)
```

---

## Security Considerations

### Confirmation Requirements

The following operations require explicit confirmation to prevent accidental changes:

| Operation | Confirmation Parameter | Default |
|-----------|----------------------|----------|
| Delete user | `confirm_deletion=True` | `False` |
| Disable MFA | `confirm=True` | `False` |
| Update security settings | `confirm=True` | `False` |

### Error Handling

All tools handle the following error scenarios:

- **404 Not Found:** Returns empty dict/list or specific error message
- **403 Forbidden:** Returns error dict with message
- **Rate Limits:** Implements retry logic with exponential backoff (client_factory)
- **Invalid Parameters:** Returns error dict with validation message

### Pagination

List operations support pagination via `limit` parameter (default: 100). For large result sets, iterate with offset or use client_factory pagination helpers.

---

## Testing

**Test Files:**
- `tests/test_identity_domains.py` (21 tests)
- `tests/test_identity_users.py` (26 tests)
- `tests/test_identity_groups.py` (28 tests)
- `tests/test_identity_providers.py` (21 tests)
- `tests/test_identity_mfa.py` (19 tests)
- `tests/test_iam_enhanced.py` (25 tests)

**Coverage:**
- `identity_domains.py`: 97%
- `identity_providers.py`: 98%
- `iam.py` (enhanced): 50% (new methods only)

**Run Tests:**
```bash
pytest tests/test_identity_*.py tests/test_iam_enhanced.py -v --cov=mcp_service/tools/identity_domains.py --cov=mcp_service/tools/identity_providers.py
```

---

## AC Traceability

| Story | AC | Implementation | Tests |
|-------|----|----------------|-------|
| MCP-6-001 | AC-01 to AC-05 | `identity_domains.py:31-104` | `test_identity_domains.py` |
| MCP-6-002 | AC-01 to AC-05 | `identity_domains.py:108-222` | `test_identity_users.py` |
| MCP-6-003 | AC-01 to AC-06 | `identity_domains.py:227-338` | `test_identity_groups.py` |
| MCP-6-004 | AC-01 to AC-04 | `identity_providers.py:16-129` | `test_identity_providers.py` |
| MCP-6-005 | AC-01 to AC-03 | `iam.py:339-415` | `test_iam_enhanced.py` |
| MCP-6-006 | AC-01 to AC-05 | `identity_domains.py:342-507` | `test_identity_mfa.py` |

---

## Version History

| Version | Date | Changes |
|---------|------|--------|
| 1.0.0 | 2026-04-10 | Initial release (Sprint 6) |
