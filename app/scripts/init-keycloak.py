#!/usr/bin/env python3

import json
import subprocess
import sys
import uuid
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
REALM = "smartaccess"

KCADM = "/opt/keycloak/bin/kcadm.sh"

def compose(*args, data=None, check=True):
    return subprocess.run(
        ["docker", "compose", "exec", "-T", "keycloak", *args],
        cwd=APP,
        input=data,
        text=True,
        capture_output=True,
        check=check
    )

def kc(*args, payload=None, check=True):
    return compose(
        KCADM, *args,
        data=json.dumps(payload) if payload is not None else None,
        check=check
    )

def read(*args):
    return json.loads(kc(*args).stdout)

def create(endpoint, payload, *args):
    return kc(
        "create", endpoint, *args,
        "-f", "-",
        payload=payload
    )

def one(items, description):
    if len(items) != 1:
        raise RuntimeError(
            f"{description}: erwartet 1, gefunden {len(items)}"
        )
    return items[0]

def main():
    compose(
        "sh", "-ec",
        '''
        /opt/keycloak/bin/kcadm.sh config credentials \
          --server http://localhost:8081 \
          --realm master \
          --user "$KC_BOOTSTRAP_ADMIN_USERNAME" \
          --password "$KC_BOOTSTRAP_ADMIN_PASSWORD"
        '''
    )

    print("OK: Keycloak-Admin-Anmeldung")

    realms = read("get", "realms", "--fields", "realm")

    if any(r["realm"] == REALM for r in realms):
        raise RuntimeError(
            "Realm existiert bereits. "
            "Initialisierung nur fuer einen neuen Realm vorgesehen."
        )

    realm = json.loads(
        (APP / "keycloak/realm/smartaccess-realm.json").read_text()
    )

    users = json.loads(
        (APP / "keycloak/test-data/smartaccess-test-users.json").read_text()
    )

    mappings = json.loads(
        (APP / "keycloak/realm/provisioning-service-account-roles.json")
        .read_text()
    )

    create("realms", realm)

    print("OK: Realm, Rollen, Gruppen, Clients und MFA importiert")

    for fixture in users:
        user = dict(fixture)
        groups = user.pop("groups")

        create("users", user, "-r", REALM)

        matches = read(
            "get", "users", "-r", REALM,
            "-q", f"username={user['username']}",
            "-q", "exact=true"
        )

        account = one(matches, user["username"])

        for path in groups:
            group_id = None

            for part in path.strip("/").split("/"):
                if group_id is None:
                    candidates = read(
                        "get", "groups", "-r", REALM,
                        "-q", "max=100"
                    )
                else:
                    candidates = read(
                        "get", f"groups/{group_id}/children",
                        "-r", REALM, "-q", "max=100"
                    )

                group = one(
                    [g for g in candidates if g["name"] == part],
                    path
                )
                group_id = group["id"]

            kc(
                "update",
                f"users/{account['id']}/groups/{group_id}",
                "-r", REALM,
                "-n"
            )

    print("OK: 13 Testidentitaeten und Gruppen")

    clients = read(
        "get", "clients", "-r", REALM,
        "-q", "clientId=midpoint-provisioning"
    )

    provisioning = one(clients, "Provisionierungsclient")

    service_user = read(
        "get",
        f"clients/{provisioning['id']}/service-account-user",
        "-r", REALM
    )

    for client_id, roles in mappings["clientRoles"].items():
        client = one(
            read(
                "get", "clients", "-r", REALM,
                "-q", f"clientId={client_id}"
            ),
            client_id
        )

        representations = [
            read(
                "get",
                f"clients/{client['id']}/roles/{role}",
                "-r", REALM
            )
            for role in roles
        ]

        create(
            f"users/{service_user['id']}/role-mappings/clients/{client['id']}",
            representations,
            "-r", REALM
        )

    print("OK: Service-Account-Clientrollen zugewiesen")

    if mappings.get("realmRoles"):
        representations = [
            read("get", f"roles/{role}", "-r", REALM)
            for role in mappings["realmRoles"]
        ]

        create(
            f"users/{service_user['id']}/role-mappings/realm",
            representations,
            "-r", REALM
        )

    print("OK: Service-Account-Realmrollen zugewiesen")

    effective = read(
        "get", f"realms/{REALM}"
    )

    assert effective["browserFlow"] == "smartaccess-browser-mfa"
    assert effective["otpPolicyType"] == "totp"

    accounts = read(
        "get", "users", "-r", REALM,
        "-q", "max=100",
        "-q", "briefRepresentation=false"
    )

    actual = {
        u["username"]: u
        for u in accounts
    }

    for fixture in users:
        account = actual[fixture["username"]]

        assert (
            account["attributes"]["identityId"]
            == fixture["attributes"]["identityId"]
        )

        groups = read(
            "get", f"users/{account['id']}/groups",
            "-r", REALM
        )

        assert set(fixture["groups"]) <= {
            g["path"] for g in groups
        }

    print("OK: MFA, 13/13 Identity IDs und Gruppen validiert")
    admin_cli = one(
        read(
            "get", "clients", "-r", REALM,
            "-q", "clientId=admin-cli"
        ),
        "admin-cli"
    )

    kc(
        "update", f"clients/{admin_cli['id']}",
        "-r", REALM,
        "-s", "directAccessGrantsEnabled=false"
    )

    verified = one(
        read(
            "get", "clients", "-r", REALM,
            "-q", "clientId=admin-cli"
        ),
        "admin-cli"
    )

    assert verified["directAccessGrantsEnabled"] is False

    print("OK: admin-cli Direct Grants deaktiviert")

    print("=== KEYCLOAK INIT SUCCESS ===")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError:
        sys.exit(
            "Keycloak-Initialisierung fehlgeschlagen. "
            "Keine sensiblen API-Antworten ausgegeben."
        )
    except Exception as exc:
        sys.exit(f"Initialisierung fehlgeschlagen: {type(exc).__name__}")
