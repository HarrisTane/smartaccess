#!/usr/bin/env python3

import json
import uuid
from pathlib import Path
from lxml import etree

APP = Path(__file__).resolve().parents[1]

C = "http://midpoint.evolveum.com/xml/ns/public/common/common-3"
ORG = "http://midpoint.evolveum.com/xml/ns/public/common/org-3"

NS = {"c": C}
NAMESPACE = uuid.UUID("3b3b65cf-3318-4fc5-a735-f84058f34f5d")

def oid(name):
    return str(uuid.uuid5(NAMESPACE, name))

def add(parent, name, value=None):
    child = etree.SubElement(parent, f"{{{C}}}{name}")
    if value is not None:
        child.text = str(value)
    return child

def save(root, path):
    etree.indent(root, space="  ")
    etree.ElementTree(root).write(
        str(path),
        encoding="UTF-8",
        xml_declaration=True,
        pretty_print=True
    )

def assign(obj, target, relation="default"):
    existing = obj.xpath(
        "./c:assignment/c:targetRef[@oid=$oid]",
        namespaces=NS,
        oid=target
    )

    if existing:
        assert len(existing) == 1
        assert existing[0].get("relation") == f"org:{relation}"
        return

    assignment = etree.Element(f"{{{C}}}assignment")

    ids = [
        int(x) for x in obj.xpath(
            "./*/@id", namespaces=NS
        )
    ]

    assignment.set("id", str(max(ids, default=0) + 1))

    ref = add(assignment, "targetRef")
    ref.set("oid", target)
    ref.set("type", "c:OrgType")
    ref.set("relation", f"org:{relation}")

    current = obj.findall(f"{{{C}}}assignment")

    if current:
        current[-1].addnext(assignment)
    else:
        obj.find(f"{{{C}}}name").addnext(assignment)

config = json.loads(
    (APP / "midpoint/organization/organization.json").read_text()
)

root = etree.Element(
    f"{{{C}}}objects",
    nsmap={None: C, "c": C, "org": ORG}
)

def create_org(identifier, label):
    obj = add(root, "org")
    obj.set("oid", oid(identifier))
    add(obj, "name", identifier)
    add(obj, "description", label)
    add(obj, "displayName", label)
    add(obj, "requestable", "false")
    return obj

company = create_org(
    "SMARTACCESS_ORG",
    "SmartAccess Organization"
)

users_path = APP / "midpoint/test-data/smartaccess-test-users.xml"
users_root = etree.parse(str(users_path)).getroot()

users = {
    u.findtext(f"{{{C}}}name"): u
    for u in users_root
}

for area, team in config["teams"].items():
    org_id = f"SMARTACCESS_TEAM_{area}"

    obj = create_org(org_id, f"SmartAccess Team {area}")

    assign(obj, company.get("oid"))

    assign(
        users[team["manager"]],
        obj.get("oid"),
        "manager"
    )

    for member in team["members"]:
        assign(users[member], obj.get("oid"))

    print("PASS:", area, "| Manager:", team["manager"])

assert len(root) == 4

save(
    root,
    APP / "midpoint/organization/smartaccess-orgs.xml"
)

save(users_root, users_path)

print("PASS: Vier native Organisationsobjekte generiert")
print("PASS: Teamleiter- und Mitgliederzuweisungen generiert")
