#!/usr/bin/env python3

from pathlib import Path
from lxml import etree
import json
import uuid

APP = Path(__file__).resolve().parents[1]
C = "http://midpoint.evolveum.com/xml/ns/public/common/common-3"

NS = {"c": C}

realm_file = APP / "keycloak/realm/smartaccess-realm.json"
users_file = APP / "keycloak/test-data/smartaccess-test-users.json"

realm = json.loads(realm_file.read_text())
users = json.loads(users_file.read_text())

assert realm["realm"] == "smartaccess"
assert realm["browserFlow"] == "smartaccess-browser-mfa"
assert realm["otpPolicyType"] == "totp"

flows = realm["authenticationFlows"]

assert any(
    execution.get("authenticator") == "auth-otp-form"
    and execution.get("requirement") == "REQUIRED"
    for flow in flows
    if flow["alias"].startswith("smartaccess-browser-mfa")
    for execution in flow.get("authenticationExecutions", [])
)

print("OK: Realm und MFA-Konfiguration")

roles = {
    role["name"]
    for role in realm["roles"]["realm"]
}

assert {"USER", "APPROVER", "ADMIN"} <= roles

print("OK: Keycloak-Anwendungsrollen")

clients = {
    client["clientId"]: client
    for client in realm["clients"]
}

assert {"midpoint", "midpoint-provisioning"} <= clients.keys()
assert clients["midpoint"]["standardFlowEnabled"]
assert clients["midpoint-provisioning"]["serviceAccountsEnabled"]

print("OK: OIDC- und Provisionierungsclient")

assert len(users) == 13

identities = {}

for user in users:
    identity = user["attributes"]["identityId"][0]

    assert str(uuid.UUID(identity, version=4)) == identity
    assert user["username"] not in identities

    identities[user["username"]] = identity

assert len(set(identities.values())) == 13

print("OK: 13 eindeutige Keycloak-Testidentitaeten")

roles_xml = etree.parse(str(
    APP / "midpoint/roles/smartaccess-application-roles.xml"
))

expected_roles = {
    "SMARTACCESS_USER",
    "SMARTACCESS_APPROVER",
    "SMARTACCESS_ADMIN",
    "SMARTACCESS_SELF_SERVICE"
}

actual_roles = set(roles_xml.xpath(
    "//c:role/c:name/text()", namespaces=NS
))

assert expected_roles == actual_roles

base = roles_xml.xpath(
    "//c:role[c:name='SMARTACCESS_SELF_SERVICE']",
    namespaces=NS
)[0]

base_oid = base.get("oid")

assert base_oid == "60a5ee90-b974-46ab-8c26-d53b774faa18"

assert base.findtext(f"{{{C}}}requestable") == "false"

forbidden_actions = {
    "changeCredentials", "selfAll",
    "assign", "modify", "add", "delete"
}

assert not any(
    action.split("#")[-1] in forbidden_actions
    for action in base.xpath(
        "./c:authorization/c:action/text()",
        namespaces=NS
    )
)

for role in roles_xml.xpath("//c:role", namespaces=NS):
    name = role.findtext(f"{{{C}}}name")

    if name == "SMARTACCESS_SELF_SERVICE":
        continue

    targets = role.xpath(
        "./c:inducement/c:targetRef/@oid",
        namespaces=NS
    )

    assert base_oid in targets
    assert "00000000-0000-0000-0000-000000000008" not in targets

print("OK: Self-Service-Basisrolle und Rollenvererbung")


admin = roles_xml.xpath(
    "//c:role[c:name='SMARTACCESS_ADMIN']",
    namespaces=NS
)[0]

assert admin.xpath(
    "./c:authorization[c:name='smartaccess-admin-modify-user-profile']/c:object/c:filter",
    namespaces=NS
)

print("OK: midPoint-Anwendungsrollen und RBAC-Filter")

business = etree.parse(str(
    APP / "midpoint/roles/smartaccess-business-roles.xml"
))

assert set(business.xpath(
    "//c:role/c:name/text()", namespaces=NS
)) == {"ACCESS_IT", "ACCESS_FINANCE", "ACCESS_HR"}

print("OK: Drei Fachrollen")

mp_users = etree.parse(str(
    APP / "midpoint/test-data/smartaccess-test-users.xml"
))

mp_identities = {}

for user in mp_users.xpath("//c:user", namespaces=NS):
    name = user.findtext(f"{{{C}}}name")

    identity = user.xpath(
        "./c:extension/*[local-name()='identityId']/text()",
        namespaces=NS
    )

    assert len(identity) == 1
    mp_identities[name] = identity[0]

assert identities == mp_identities

print("OK: 13/13 systemuebergreifende Identity IDs")

for path in sorted((APP / "midpoint").rglob("*")):
    if path.is_file() and path.name.endswith(
        (".xml", ".xml.template")
    ):
        tree = etree.parse(str(path))

        forbidden = tree.xpath(
            "//*[local-name()='encryptedData' "
            "or local-name()='cipherData' "
            "or local-name()='clearValue' "
            "or local-name()='privateKey' "
            "or local-name()='clientSecret']"
        )

        assert not forbidden, f"Sensibles Feld: {path.name}"

        print("OK: XML:", path.name)

def inspect_json(value, path, location=()):
    forbidden = {
        "secret",
        "clientsecret",
        "password",
        "privatekey",
        "credentials",
        "registrationaccesstoken"
    }

    if isinstance(value, dict):
        for key, child in value.items():
            credential_config = (
                key == "credentials"
                and len(location) == 3
                and location[0] == "authenticatorConfig"
                and isinstance(location[1], int)
                and location[2] == "config"
                and isinstance(child, str)
                and set(child.replace(",", " ").split())
                    <= {"otp", "webauthn", "webauthn-passwordless",
                        "password", "recovery-authn-codes"}
            )

            assert credential_config or key.lower() not in forbidden or not child, (
                f"Sensibles JSON-Feld: {path.name}: {key}"
            )
            inspect_json(child, path, location + (key,))

    elif isinstance(value, list):
        for index, child in enumerate(value):
            inspect_json(child, path, location + (index,))

for path in sorted((APP / "keycloak").rglob("*.json")):
    inspect_json(json.loads(path.read_text()), path)

print("OK: JSON-Secret-Vorpruefung")
print("=== IAM VALIDATION SUCCESS ===")
