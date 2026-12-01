"""Built-in glossary of standard legal, licence, and policy rule identifiers."""

from __future__ import annotations

LEGAL_DISCLAIMER = (
    "DISCLAIMER: This document is a structured draft generated automatically from a "
    "DPL (Daniel Publishing Language) specification. It does not constitute legal "
    "advice and should be reviewed by qualified legal counsel before adoption or publication."
)

# Maps canonical rule identifier -> (display label, permit text, require text, forbid text)
RULE_GLOSSARY: dict[str, tuple[str, str, str, str]] = {
    "use": (
        "Use",
        "Recipients may run, execute, and use the covered work for any lawful purpose.",
        "Recipients must actively use the covered work in accordance with its stated scope.",
        "Use of the covered work is prohibited without separate written authorization.",
    ),
    "modify": (
        "Modify",
        "Recipients may alter, adapt, translate, and create derivative works.",
        "Recipients must modify or adapt the work as specified by the governing terms.",
        "Modifying the covered work or creating derivative works is prohibited.",
    ),
    "distribute": (
        "Distribute",
        "Recipients may copy, publish, and redistribute the work in original or modified form.",
        "Recipients must distribute the work under the terms of this document.",
        "Redistributing or sharing copies of the covered work is prohibited.",
    ),
    "commercial_use": (
        "Commercial Use",
        "The work may be used for commercial purposes, including paid products and services.",
        "Commercial deployment is required under the terms of this agreement.",
        "Commercial use or monetization of the covered work is strictly prohibited.",
    ),
    "private_use": (
        "Private Use",
        "The work may be used and modified privately without any obligation to publish changes.",
        "Use of the work is restricted to private, internal environments.",
        "Private or undisclosed use of the covered work is prohibited.",
    ),
    "sublicense": (
        "Sublicense",
        "Recipients may grant sublicenses to third parties under compatible terms.",
        "Recipients must sublicense the work to downstream users.",
        "Granting sublicenses to third parties is prohibited.",
    ),
    "patent_grant": (
        "Patent Grant",
        "Contributors grant an express patent license covering their contributions to the work.",
        "Contributors must provide an express patent grant alongside contributions.",
        "No patent license is granted under this document.",
    ),
    "attribution": (
        "Attribution",
        "Attribution to the original authors is permitted.",
        "Recipients must preserve copyright notices and give clear credit to the original author(s).",
        "Using the author's name for attribution or endorsement is prohibited.",
    ),
    "source_disclosure": (
        "Source Disclosure",
        "Recipients may disclose the corresponding source code.",
        "When distributing the work or derivatives, the complete corresponding source code must be made available.",
        "Disclosing or publishing the source code is strictly prohibited.",
    ),
    "same_license": (
        "Same License (Copyleft)",
        "Derivative works may be distributed under this same license.",
        "Derivative works must be licensed and distributed under the exact same license terms.",
        "Re-licensing derivative works under the same license is prohibited.",
    ),
    "state_changes": (
        "State Changes",
        "Recipients may document modifications made to the work.",
        "Significant modifications to the work must be clearly documented with dates and descriptions.",
        "Annotating or recording change histories in distributed files is prohibited.",
    ),
    "include_copyright": (
        "Include Copyright Notice",
        "Original copyright notices may be retained.",
        "All copies or substantial portions must retain the original copyright notice.",
        "Including original copyright notices is prohibited.",
    ),
    "include_license": (
        "Include License Text",
        "A copy of this license may be bundled with distributions.",
        "A complete copy of this license text must accompany all distributions.",
        "Bundling this license text is prohibited.",
    ),
    "proprietary_derivatives": (
        "Proprietary Derivatives",
        "Derivative works may be distributed as closed-source or proprietary software.",
        "Derivative works must be distributed under proprietary terms.",
        "Creating or distributing closed-source or proprietary derivative works is prohibited.",
    ),
    "trademark_use": (
        "Trademark Use",
        "Associated trademarks and brand names may be used.",
        "Official trademarks must be displayed with the work.",
        "This document grants no right to use the author's or organization's trademarks, logos, or brand names.",
    ),
    "liability": (
        "Liability",
        "Authors accept liability as specified in accompanying clauses.",
        "Authors must maintain liability coverage for the work.",
        "The authors and contributors are not liable for any damages arising from use of the work.",
    ),
    "warranty": (
        "Warranty",
        "The work is provided with an express warranty.",
        "A warranty must be provided to downstream recipients.",
        "The work is provided 'AS IS' without warranty of any kind, express or implied.",
    ),
    "encryption_at_rest": (
        "Encryption at Rest",
        "Storing data with encryption at rest is permitted.",
        "All covered data must be encrypted at rest using approved cryptographic standards.",
        "Storing unencrypted data at rest is prohibited.",
    ),
    "access_control": (
        "Access Control",
        "Role-based access controls may be applied.",
        "Access to covered systems and data must follow least-privilege access controls.",
        "Unrestricted access without authentication is prohibited.",
    ),
    "incident_reporting": (
        "Incident Reporting",
        "Security incidents may be reported through internal channels.",
        "Suspected security or policy incidents must be reported promptly through the designated channel.",
        "Suppressing or delaying security incident reports is prohibited.",
    ),
    "audit_logging": (
        "Audit Logging",
        "Access and system events may be logged for auditing.",
        "All privileged actions and data access must be recorded in immutable audit logs.",
        "Disabling or tampering with audit logs is prohibited.",
    ),
    "unauthorized_sharing": (
        "Unauthorized Sharing",
        "Sharing with external parties is permitted.",
        "Sharing with external parties is required.",
        "Sharing covered information or assets with unauthorized parties is strictly prohibited.",
    ),
    "data_resale": (
        "Data Resale",
        "Covered data may be resold to third parties.",
        "Covered data must be made available for resale.",
        "Selling, renting, or brokering covered data to third parties is strictly prohibited.",
    ),
    "remote_access": (
        "Remote Access",
        "Authorized personnel may access covered systems remotely over approved secure channels.",
        "Personnel must use remote access channels.",
        "Remote access to covered systems is prohibited.",
    ),
    "approved_devices": (
        "Approved Devices",
        "Personnel may use company-approved and managed devices to access covered resources.",
        "Only company-approved and managed devices may be used.",
        "Using approved devices is prohibited.",
    ),
    "unmanaged_devices": (
        "Unmanaged Devices",
        "Unmanaged personal devices may be used.",
        "Unmanaged devices must be used.",
        "Accessing covered resources from unmanaged or unverified personal devices is prohibited.",
    ),
}


def humanize_identifier(name: str) -> str:
    """Convert a snake_case or kebab-case identifier into Title Case."""
    return name.replace("_", " ").replace("-", " ").strip().title()


def label_for_rule(name: str) -> str:
    """Return a clean human-readable display label for a rule identifier."""
    entry = RULE_GLOSSARY.get(name.lower())
    if entry:
        return entry[0]
    return humanize_identifier(name)


def describe_rule(category: str, name: str, custom_note: str | None = None) -> str:
    """Return a plain-English explanation for a rule in `permit`, `require`, or `forbid`."""
    if custom_note:
        return custom_note
    entry = RULE_GLOSSARY.get(name.lower())
    if entry:
        idx = {"permit": 1, "require": 2, "forbid": 3}[category]
        return entry[idx]

    pretty = humanize_identifier(name).lower()
    if category == "permit":
        return f"Grants permission for {pretty}."
    if category == "require":
        return f"Requires compliance with {pretty}."
    return f"Prohibits {pretty}."
